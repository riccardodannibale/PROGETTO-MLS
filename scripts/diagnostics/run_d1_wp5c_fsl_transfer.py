#!/usr/bin/env python3
"""WP5C: transfer a few-shot X-LSB value-changing detector to permutation-only.

The source detector is trained with three clean and three X-LSB-modified
support checkpoints per class using the pinned Model X-Ray OSL Siamese API and
a synthetic inert payload. At target inference the model sees only the
grayscale image representation of the raw permuted checkpoint. Ranks,
payloads, host/pair IDs and generation metadata are used only by the benchmark
builder/evaluator and never enter the neural detector.
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import torch
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    ROOT,
    permute_state_dict,
)
from audit_d1_canonicalizer_equivariance import (
    LAYERS,
    load_hosts,
    state_dict_sha256,
)
from build_d1_paired_permutation_manifest import (
    GROUP_ORDER,
    canonicalize_host,
    group_unrank,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_DIR = Path.home() / "upstream" / "ModelXRay-a880e33"
WEIGHTS_CACHE = ROOT / "stl10" / "weights.npy"
PAIR_DIR = Path.home() / "mlsec-local" / "runs" / "wp4b_pair_manifest_20261219"
WP4C_DIR = Path.home() / "mlsec-local" / "runs" / "wp4c_materialized_validation_20261219"
PAYLOAD_A = (
    Path.home() / "mlsec-local" / "runs" / "e1" /
    "paper_distinct_full_20261209" / "payload_A.bin"
)
DEFAULT_OUT_DIR = (
    Path.home() / "mlsec-local" / "runs" /
    "wp5c_fsl_to_permutation_transfer_20261219"
)

UPSTREAM_COMMIT = "a880e332f556fc71faf8d3753931005d5d019339"
EXPECTED_WEIGHTS_SHA256 = (
    "21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b"
)
EXPECTED_PAYLOAD_SHA256 = (
    "247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a"
)
EXPECTED_HOST_CSV_SHA256 = (
    "545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c"
)
EXPECTED_PAIR_CSV_SHA256 = (
    "8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf"
)
EXPECTED_HOSTS = {"trainset": 3286, "valset": 704, "testset": 703}
EXPECTED_TOTAL_HOSTS = 4693
EXPECTED_PAIRS = 187720
PAYLOAD_BITS = (16, 32, 64, 90)
SOURCE_X_LEVELS = (1, 8, 23)
TARGET_REPLICATES = (0, 4, 9)
FEATURE_KEYS = (
    "module_list.0.weight",
    "module_list.0.bias",
    "module_list.3.weight",
    "module_list.3.bias",
    "module_list.6.weight",
    "module_list.6.bias",
    "module_list.9.weight",
    "module_list.9.bias",
    "module_list.11.weight",
    "module_list.11.bias",
)
FEATURE_DIM = 2864
DEFAULT_SEED = 20261225
DEFAULT_BATCH_PAIRS = 16
DEFAULT_EMBED_BATCH = 32
DEFAULT_BOOTSTRAP = 500


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_vector(vector: np.ndarray) -> str:
    arr = np.ascontiguousarray(vector, dtype="<f4")
    return hashlib.sha256(arr.tobytes()).hexdigest()


def project_head() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def git_head(path: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise TypeError("Expected JSON object in " + str(path))
    return value


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise RuntimeError("Refusing to write an empty CSV: " + str(path))
    # Some diagnostic CSVs combine heterogeneous row types. Preserve the union
    # of keys in first-seen order rather than rejecting later-only fields.
    fieldnames = list(dict.fromkeys(key for row in rows for key in row.keys()))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def flatten_state(state: dict[str, torch.Tensor]) -> np.ndarray:
    pieces = []
    for key in FEATURE_KEYS:
        tensor = state[key]
        if tensor.dtype != torch.float32:
            raise TypeError("Expected float32 tensor at " + key)
        pieces.append(
            tensor.detach().cpu().contiguous().reshape(-1).numpy()
        )
    vector = np.concatenate(pieces).astype(np.float32, copy=False)
    if vector.shape != (FEATURE_DIM,) or not np.isfinite(vector).all():
        raise RuntimeError("Unexpected or non-finite checkpoint vector")
    return np.ascontiguousarray(vector)


def materialize_vector(
    canonical: dict[str, torch.Tensor], group_rank_value: int
) -> np.ndarray:
    """Rank is used only to reconstruct a checkpoint variant, never as a feature."""
    if not 0 <= group_rank_value < GROUP_ORDER:
        raise ValueError("Group rank outside [0,N)")
    decoded = group_unrank(group_rank_value)
    permutations = {
        name: torch.tensor(decoded[name], dtype=torch.long)
        for name in LAYERS
    }
    transformed = permute_state_dict(canonical, permutations)
    return flatten_state(transformed)


def prepare_inputs() -> dict[str, Any]:
    candidate = CANDIDATE.expanduser().resolve()
    weights_path = WEIGHTS_CACHE.expanduser().resolve()
    pair_dir = PAIR_DIR.expanduser().resolve()
    wp4c_dir = WP4C_DIR.expanduser().resolve()
    payload_path = PAYLOAD_A.expanduser().resolve()
    hosts_csv = pair_dir / "wp4b_hosts.csv"
    pairs_csv = pair_dir / "wp4b_matched_pairs.csv"
    wp4b_manifest_path = pair_dir / "manifest.json"
    wp4c_manifest_path = wp4c_dir / "manifest.json"

    required = (
        candidate, weights_path, hosts_csv, pairs_csv,
        wp4b_manifest_path, wp4c_manifest_path, payload_path,
    )
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing WP5C input(s): " + ", ".join(missing))

    if git_head(UPSTREAM_DIR) != UPSTREAM_COMMIT:
        raise RuntimeError("Model X-Ray checkout is not at the pinned commit")

    candidate_hash = sha256_file(candidate)
    weights_hash = sha256_file(weights_path)
    hosts_hash = sha256_file(hosts_csv)
    pairs_hash = sha256_file(pairs_csv)
    payload_hash = sha256_file(payload_path)

    if weights_hash != EXPECTED_WEIGHTS_SHA256:
        raise RuntimeError("D1 weights.npy SHA256 mismatch: " + weights_hash)
    if hosts_hash != EXPECTED_HOST_CSV_SHA256:
        raise RuntimeError("WP4B host CSV SHA256 mismatch: " + hosts_hash)
    if pairs_hash != EXPECTED_PAIR_CSV_SHA256:
        raise RuntimeError("WP4B pair CSV SHA256 mismatch: " + pairs_hash)
    if payload_hash != EXPECTED_PAYLOAD_SHA256 or payload_path.stat().st_size != 358:
        raise RuntimeError("E1 inert payload A identity/size mismatch")

    wp4b = read_json(wp4b_manifest_path)
    wp4c = read_json(wp4c_manifest_path)
    if wp4b.get("status") != "MANIFEST_READY":
        raise RuntimeError("WP4B manifest is not MANIFEST_READY")
    if wp4c.get("status") != "PASS":
        raise RuntimeError("WP4C manifest is not PASS")
    candidate_hashes = (
        wp4b.get("candidate_dataset_sha256"),
        wp4c.get("candidate_dataset_sha256"),
    )
    if (
        any(not isinstance(value, str) or len(value) != 64 for value in candidate_hashes)
        or candidate_hashes[0] != candidate_hashes[1]
        or candidate_hash != candidate_hashes[0]
    ):
        raise RuntimeError(
            "D1 candidate digest does not match both WP4B/WP4C manifests"
        )
    if (
        wp4b.get("outputs", {}).get("hosts_csv_sha256") != hosts_hash
        or wp4b.get("outputs", {}).get("pairs_csv_sha256") != pairs_hash
        or wp4c.get("host_csv_sha256") != hosts_hash
        or wp4c.get("pair_csv_sha256") != pairs_hash
    ):
        raise RuntimeError("WP4B/WP4C CSV digest cross-check failed")
    if (
        wp4b.get("counts", {}).get("hosts") != EXPECTED_TOTAL_HOSTS
        or wp4b.get("counts", {}).get("pairs") != EXPECTED_PAIRS
        or wp4c.get("sample", {}).get("hosts") != 12
        or wp4c.get("sample", {}).get("matched_pairs") != 144
        or wp4c.get("sample", {}).get("variants") != 288
        or wp4c.get("checks", {}).get("failures") != 0
    ):
        raise RuntimeError("WP4B/WP4C manifest counts are unexpected")

    host_rows = read_csv(hosts_csv)
    pair_rows = read_csv(pairs_csv)
    host_manifest = {row["host_id"]: row for row in host_rows}
    if len(host_rows) != EXPECTED_TOTAL_HOSTS or len(host_manifest) != EXPECTED_TOTAL_HOSTS:
        raise RuntimeError("WP4B host manifest has duplicate/wrong row count")
    if len(pair_rows) != EXPECTED_PAIRS:
        raise RuntimeError("WP4B pair manifest has wrong row count")
    if len({row["pair_id"] for row in pair_rows}) != EXPECTED_PAIRS:
        raise RuntimeError("WP4B pair IDs are not unique")

    pairs_by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in pair_rows:
        host_id = row["host_id"]
        if host_id not in host_manifest:
            raise RuntimeError("WP4B pair refers to an unknown host")
        host_row = host_manifest[host_id]
        if (
            row["split"] != host_row["split"]
            or row["canonical_host_id"] != host_row["canonical_host_id"]
        ):
            raise RuntimeError("WP4B pair/host split or canonical identity mismatch")
        if int(row["payload_bits"]) not in PAYLOAD_BITS:
            raise RuntimeError("Unexpected target payload capacity")
        pairs_by_host[host_id].append(row)

    print("Loading D1 candidate and validating source/target vector identity...")
    hosts = load_hosts(candidate)
    if len(hosts) != EXPECTED_TOTAL_HOSTS:
        raise RuntimeError("Expected 4693 D1 host checkpoints")
    split_counts = Counter(host["split"] for host in hosts)
    if dict(split_counts) != EXPECTED_HOSTS:
        raise RuntimeError("Unexpected GHRP host split counts: " + repr(dict(split_counts)))

    vectors: dict[str, np.ndarray] = {}
    host_meta: dict[str, dict[str, str]] = {}
    canonical_by_host: dict[str, dict[str, torch.Tensor]] = {}
    host_vector_hashes: Counter[str] = Counter()

    for index, host in enumerate(hosts, start=1):
        path_text = str(host["path"])
        host_id = hashlib.sha256(path_text.encode("utf-8")).hexdigest()
        if host_id not in host_manifest:
            raise RuntimeError("D1 host path missing from WP4B host manifest")
        manifest_row = host_manifest[host_id]
        raw_hash = state_dict_sha256(host["state"])
        if (
            raw_hash != manifest_row["state_dict_sha256"]
            or host["split"] != manifest_row["split"]
        ):
            raise RuntimeError("D1 raw checkpoint identity/split differs from WP4B")
        vector = flatten_state(host["state"])
        vectors[host_id] = vector
        host_vector_hashes[sha256_vector(vector)] += 1
        host_meta[host_id] = {
            "split": host["split"],
            "root": host["root"],
            "dropout": host["dropout"],
            "nlin": host["nlin"],
            "canonical_host_id": manifest_row["canonical_host_id"],
        }
        if host["split"] == "testset":
            canonical, _, canonical_hash = canonicalize_host(host)
            if canonical_hash != manifest_row["canonical_state_sha256"]:
                raise RuntimeError("Test host canonical hash differs from WP4B")
            canonical_by_host[host_id] = canonical
        if index % 1000 == 0 or index == len(hosts):
            print("  inspected {}/{} candidate hosts".format(index, len(hosts)))

    del hosts
    if len(vectors) != EXPECTED_TOTAL_HOSTS or len(canonical_by_host) != 703:
        raise RuntimeError("D1 host/vector/canonical counts are unexpected")

    # The source vectors and WP4B target variants must share the exact same
    # 2,864-value ordering as Model X-Ray's compiled weights.npy.
    weights = np.load(weights_path, mmap_mode="r")
    if weights.shape != (EXPECTED_TOTAL_HOSTS, FEATURE_DIM) or weights.dtype != np.float32:
        raise RuntimeError("Unexpected D1 weights.npy schema")
    cache_hashes: Counter[str] = Counter(
        sha256_vector(weights[index]) for index in range(weights.shape[0])
    )
    if cache_hashes != host_vector_hashes:
        raise RuntimeError(
            "Flattened state_dict vectors do not match the weights.npy row multiset"
        )
    del weights

    target_pairs = [
        row for row in pair_rows
        if row["split"] == "testset"
        and int(row["replicate"]) in TARGET_REPLICATES
    ]
    expected_target_pairs = 703 * len(PAYLOAD_BITS) * len(TARGET_REPLICATES)
    if len(target_pairs) != expected_target_pairs:
        raise RuntimeError(
            "Target sample count mismatch: {} != {}".format(
                len(target_pairs), expected_target_pairs
            )
        )
    target_by_bits = Counter(int(row["payload_bits"]) for row in target_pairs)
    expected_by_bits = {
        bits: 703 * len(TARGET_REPLICATES) for bits in PAYLOAD_BITS
    }
    if dict(target_by_bits) != expected_by_bits:
        raise RuntimeError("Unexpected target pairs by capacity")

    target_host_counts = Counter(row["host_id"] for row in target_pairs)
    test_host_ids = {
        host_id for host_id, meta in host_meta.items()
        if meta["split"] == "testset"
    }
    if set(target_host_counts) != test_host_ids:
        raise RuntimeError("Target test pairs do not cover all 703 test hosts")
    for host_id in target_host_counts:
        if host_meta[host_id]["split"] != "testset":
            raise RuntimeError("Target pair host is not in testset")
        selected = [
            row for row in pairs_by_host[host_id]
            if int(row["replicate"]) in TARGET_REPLICATES
        ]
        counts = Counter(int(row["payload_bits"]) for row in selected)
        if dict(counts) != {bits: len(TARGET_REPLICATES) for bits in PAYLOAD_BITS}:
            raise RuntimeError("Target host lacks selected replicate/capacity coverage")
    for row in target_pairs:
        if row["host_id"] not in canonical_by_host:
            raise RuntimeError("Target test host has no canonical representative")
        if int(row["benign_group_rank"]) == int(row["stego_group_rank"]):
            raise RuntimeError("Unexpected benign/stego rank collision in target sample")

    train_ids = sorted(
        host_id for host_id, meta in host_meta.items()
        if meta["split"] == "trainset"
    )
    rng = np.random.default_rng(DEFAULT_SEED)
    support_ids = [str(value) for value in rng.choice(train_ids, size=6, replace=False)]
    if len(set(support_ids)) != 6 or set(support_ids) & test_host_ids:
        raise RuntimeError("Few-shot support selection leaked into target test hosts")

    # Import the exact pinned X-LSB image pipeline before any FSL training.
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTEROP_THREADS", "2")
    from model_xray.data.attack_pipeline import img_pp_xlsb_attack
    from model_xray.fsl.train import train_fsl

    probe_vectors = np.stack([vectors[support_ids[0]], vectors[support_ids[3]]])
    probe_clean = img_pp_xlsb_attack(
        probe_vectors, imsize=100, x=0, payload_filepath=str(payload_path), image_rep="gf"
    )
    for source_x in SOURCE_X_LEVELS:
        probe_changed = img_pp_xlsb_attack(
            probe_vectors, imsize=100, x=source_x,
            payload_filepath=str(payload_path), image_rep="gf"
        )
        if (
            probe_changed.shape != (2, 100, 100)
            or not np.isfinite(probe_changed).all()
        ):
            raise RuntimeError("Pinned X-LSB source transform failed at X={}".format(source_x))
    if probe_clean.shape != (2, 100, 100) or not np.isfinite(probe_clean).all():
        raise RuntimeError("Pinned benign GF image transform failed")

    return {
        "candidate": candidate,
        "candidate_sha256": candidate_hash,
        "weights_path": weights_path,
        "weights_sha256": weights_hash,
        "hosts_csv": hosts_csv,
        "hosts_sha256": hosts_hash,
        "pairs_csv": pairs_csv,
        "pairs_sha256": pairs_hash,
        "wp4b_manifest_path": wp4b_manifest_path,
        "wp4c_manifest_path": wp4c_manifest_path,
        "payload_path": payload_path,
        "payload_sha256": payload_hash,
        "host_manifest": host_manifest,
        "pair_rows": pair_rows,
        "target_pairs": sorted(
            target_pairs,
            key=lambda row: (
                int(row["payload_bits"]), row["host_id"], int(row["replicate"])
            ),
        ),
        "vectors": vectors,
        "host_meta": host_meta,
        "canonical_by_host": canonical_by_host,
        "support_ids": support_ids,
        "validation_ids": sorted(
            host_id for host_id, meta in host_meta.items()
            if meta["split"] == "valset"
        ),
        "test_ids": sorted(
            host_id for host_id, meta in host_meta.items()
            if meta["split"] == "testset"
        ),
        "img_pp_xlsb_attack": img_pp_xlsb_attack,
        "train_fsl": train_fsl,
    }


def chunks(items: list[Any], size: int):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def image_batches(
    vectors: np.ndarray,
    img_pp_xlsb_attack: Callable,
    payload_path: Path | None,
    x: int,
) -> np.ndarray:
    images = img_pp_xlsb_attack(
        vectors,
        imsize=100,
        x=x,
        payload_filepath=None if payload_path is None else str(payload_path),
        image_rep="gf",
    )
    images = np.asarray(images, dtype=np.float32)
    if images.shape != (len(vectors), 100, 100) or not np.isfinite(images).all():
        raise RuntimeError("X-LSB image representation has an unexpected shape/value")
    return images


def predict_embeddings(model, images: np.ndarray, batch_size: int) -> np.ndarray:
    outputs = []
    for start in range(0, len(images), batch_size):
        batch = images[start:start + batch_size]
        value = model.get_embeddings(batch)
        outputs.append(np.asarray(value, dtype=np.float32))
    result = np.concatenate(outputs, axis=0)
    if result.ndim != 2 or not np.isfinite(result).all():
        raise RuntimeError("FSL embedding output is invalid")
    return result


def support_score_functions(model) -> tuple[np.ndarray, np.ndarray, Callable]:
    support_embeddings = np.asarray(
        model.train_data["x_train_embeddings"], dtype=np.float32
    )
    support_labels = np.asarray(model.train_data["y"], dtype=np.int64)
    if support_embeddings.ndim != 2 or len(support_labels) != len(support_embeddings):
        raise RuntimeError("Few-shot support embeddings/labels have invalid shapes")
    if Counter(support_labels.tolist()) != Counter({0: 3, 1: 3}):
        raise RuntimeError("Few-shot support must contain exactly three samples per class")
    centroid0 = support_embeddings[support_labels == 0].mean(axis=0)
    centroid1 = support_embeddings[support_labels == 1].mean(axis=0)

    def score(embeddings: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        delta0 = embeddings - centroid0[None, :]
        delta1 = embeddings - centroid1[None, :]
        centroid_score = (
            np.linalg.norm(delta0, axis=1) - np.linalg.norm(delta1, axis=1)
        )
        distances = np.linalg.norm(
            embeddings[:, None, :] - support_embeddings[None, :, :], axis=2
        )
        nn0 = distances[:, support_labels == 0].min(axis=1)
        nn1 = distances[:, support_labels == 1].min(axis=1)
        nn_score = nn0 - nn1
        return centroid_score.astype(np.float64), nn_score.astype(np.float64)

    return support_embeddings, support_labels, score


def metric_values(y: np.ndarray, score: np.ndarray) -> dict[str, float]:
    if len(y) == 0 or len(np.unique(y)) != 2:
        raise ValueError("Metrics require examples from both classes")
    auc = float(roc_auc_score(y, score))
    ap = float(average_precision_score(y, score))
    fpr, tpr, _ = roc_curve(y, score, drop_intermediate=False)

    def at_fpr(alpha: float) -> float:
        eligible = np.flatnonzero(fpr <= alpha)
        return float(np.max(tpr[eligible])) if eligible.size else 0.0

    return {
        "auroc": auc,
        "auprc": ap,
        "tpr_at_fpr_1pct": at_fpr(0.01),
        "tpr_at_fpr_0_1pct": at_fpr(0.001),
        "accuracy_at_zero_score": float(np.mean((score > 0.0) == y)),
    }


def host_cluster_bootstrap(
    y: np.ndarray,
    score: np.ndarray,
    host_ids: list[str],
    repeats: int,
    seed: int,
) -> dict[str, tuple[float, float]]:
    host_array = np.asarray(host_ids, dtype=object)
    unique_hosts = sorted(set(host_ids))
    by_host = {
        host_id: np.flatnonzero(host_array == host_id)
        for host_id in unique_hosts
    }
    rng = np.random.default_rng(seed)
    values: dict[str, list[float]] = {
        "auroc": [],
        "auprc": [],
        "tpr_at_fpr_1pct": [],
        "tpr_at_fpr_0_1pct": [],
    }
    for _ in range(repeats):
        sampled = rng.choice(unique_hosts, size=len(unique_hosts), replace=True)
        indices = np.concatenate([by_host[str(host_id)] for host_id in sampled])
        current = metric_values(y[indices], score[indices])
        for name in values:
            values[name].append(current[name])
    return {
        name: (
            float(np.quantile(samples, 0.025)),
            float(np.quantile(samples, 0.975)),
        )
        for name, samples in values.items()
    }


def evaluate_source_split(
    model,
    score_fn: Callable,
    split: str,
    host_ids: list[str],
    context: dict[str, Any],
    source_x: int,
    batch_hosts: int,
    embed_batch: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    labels_all: list[int] = []
    centroid_all: list[float] = []
    nn_all: list[float] = []

    for host_chunk in chunks(host_ids, batch_hosts):
        vectors = np.stack([context["vectors"][host_id] for host_id in host_chunk])
        clean_images = image_batches(
            vectors, context["img_pp_xlsb_attack"],
            context["payload_path"], x=0,
        )
        changed_images = image_batches(
            vectors, context["img_pp_xlsb_attack"],
            context["payload_path"], x=source_x,
        )
        clean_embeddings = predict_embeddings(model, clean_images, embed_batch)
        changed_embeddings = predict_embeddings(model, changed_images, embed_batch)
        embeddings = np.concatenate([clean_embeddings, changed_embeddings], axis=0)
        labels = np.asarray(
            [0] * len(host_chunk) + [1] * len(host_chunk), dtype=np.int8
        )
        host_batch_ids = list(host_chunk) + list(host_chunk)
        centroid_score, nn_score = score_fn(embeddings)
        for index, host_id in enumerate(host_batch_ids):
            label = int(labels[index])
            rows.append({
                "source_x": source_x,
                "split": split,
                "host_id": host_id,
                "class": "value_changed" if label else "clean",
                "label": label,
                "centroid_score": float(centroid_score[index]),
                "one_nn_score": float(nn_score[index]),
            })
        labels_all.extend(map(int, labels))
        centroid_all.extend(map(float, centroid_score))
        nn_all.extend(map(float, nn_score))

    labels_array = np.asarray(labels_all, dtype=np.int8)
    metrics = {}
    for method, scores in (
        ("centroid", np.asarray(centroid_all, dtype=np.float64)),
        ("one_nn", np.asarray(nn_all, dtype=np.float64)),
    ):
        metrics[method] = metric_values(labels_array, scores)
    return rows, {
        "source_x": source_x,
        "split": split,
        "n_hosts": len(host_ids),
        "n_examples_per_class": len(host_ids),
        "centroid": metrics["centroid"],
        "one_nn": metrics["one_nn"],
    }


def evaluate_target_permutations(
    model,
    score_fn: Callable,
    context: dict[str, Any],
    source_x: int,
    batch_pairs: int,
    embed_batch: int,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    pair_rows = context["target_pairs"]
    total = len(pair_rows)

    for chunk_index, pair_chunk in enumerate(chunks(pair_rows, batch_pairs), start=1):
        vectors: list[np.ndarray] = []
        metadata: list[dict[str, Any]] = []

        for pair in pair_chunk:
            host_id = pair["host_id"]
            canonical = context["canonical_by_host"][host_id]
            bits = int(pair["payload_bits"])
            replicate = int(pair["replicate"])
            for label_name, label in (("benign", 0), ("stego", 1)):
                rank = int(pair[label_name + "_group_rank"])
                vector = materialize_vector(canonical, rank)
                vectors.append(vector)
                metadata.append({
                    "source_x": source_x,
                    "payload_bits": bits,
                    "pair_id": pair["pair_id"],
                    "host_id": host_id,
                    "replicate": replicate,
                    "class": label_name,
                    "label": label,
                })

        images = image_batches(
            np.stack(vectors),
            context["img_pp_xlsb_attack"],
            payload_path=None,
            x=0,
        )
        embeddings = predict_embeddings(model, images, embed_batch)
        centroid_scores, nn_scores = score_fn(embeddings)
        for index, item in enumerate(metadata):
            results.append({
                **item,
                "centroid_score": float(centroid_scores[index]),
                "one_nn_score": float(nn_scores[index]),
            })

        processed = min(chunk_index * batch_pairs, total)
        if processed == total or chunk_index % 100 == 0:
            print(
                "  X={} target pairs processed {}/{}".format(
                    source_x, processed, total
                ),
                flush=True,
            )
    if len(results) != 2 * total:
        raise RuntimeError("Target score row count mismatch")
    return results


def summarize_saved_x1_scores(
    source_rows: list[dict[str, str]],
    target_rows: list[dict[str, str]],
    context: dict[str, Any],
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Rebuild X=1 aggregates from score CSVs after an interrupted run."""
    source_x = 1
    expected_source_rows = 2 * (len(context["validation_ids"]) + len(context["test_ids"]))
    if len(source_rows) != expected_source_rows:
        raise RuntimeError(
            "Saved X=1 source-score CSV has {} rows; expected {}".format(
                len(source_rows), expected_source_rows
            )
        )
    if any(int(row["source_x"]) != source_x for row in source_rows):
        raise RuntimeError("Saved source-score CSV contains a different X level")

    source_metrics: list[dict[str, Any]] = []
    for split, expected_hosts in (
        ("validation", len(context["validation_ids"])),
        ("test", len(context["test_ids"])),
    ):
        subset = [row for row in source_rows if row["split"] == split]
        if len(subset) != 2 * expected_hosts:
            raise RuntimeError("Saved source-score row count mismatch for " + split)
        labels = np.asarray([int(row["label"]) for row in subset], dtype=np.int8)
        if Counter(labels.tolist()) != Counter({0: expected_hosts, 1: expected_hosts}):
            raise RuntimeError("Saved source-score class balance mismatch for " + split)
        for method, score_key in (
            ("centroid", "centroid_score"),
            ("one_nn", "one_nn_score"),
        ):
            scores = np.asarray(
                [float(row[score_key]) for row in subset], dtype=np.float64
            )
            metrics = metric_values(labels, scores)
            source_metrics.append({
                "source_x": source_x,
                "split": split,
                "method": method,
                "n_hosts": expected_hosts,
                "n_examples_per_class": expected_hosts,
                "auroc": metrics["auroc"],
                "auprc": metrics["auprc"],
                "tpr_at_fpr_1pct": metrics["tpr_at_fpr_1pct"],
                "tpr_at_fpr_0_1pct": metrics["tpr_at_fpr_0_1pct"],
                "accuracy_at_zero_score": metrics["accuracy_at_zero_score"],
            })
            print(
                "  recovered source {} X=1 {} AUROC={:.4f} AUPRC={:.4f}".format(
                    split, method, metrics["auroc"], metrics["auprc"]
                ),
                flush=True,
            )

    expected_target_rows = 2 * len(context["target_pairs"])
    if len(target_rows) != expected_target_rows:
        raise RuntimeError(
            "Saved X=1 target-score CSV has {} rows; expected {}".format(
                len(target_rows), expected_target_rows
            )
        )
    if any(int(row["source_x"]) != source_x for row in target_rows):
        raise RuntimeError("Saved target-score CSV contains a different X level")

    target_metrics: list[dict[str, Any]] = []
    for bits in PAYLOAD_BITS:
        subset = [row for row in target_rows if int(row["payload_bits"]) == bits]
        expected_pairs = len(context["test_ids"]) * len(TARGET_REPLICATES)
        if len(subset) != 2 * expected_pairs:
            raise RuntimeError(
                "Saved target-score row count mismatch at {} bits".format(bits)
            )
        pair_ids = {row["pair_id"] for row in subset}
        host_ids_unique = {row["host_id"] for row in subset}
        labels = np.asarray([int(row["label"]) for row in subset], dtype=np.int8)
        if (
            len(pair_ids) != expected_pairs
            or len(host_ids_unique) != len(context["test_ids"])
            or Counter(labels.tolist()) != Counter({0: expected_pairs, 1: expected_pairs})
        ):
            raise RuntimeError(
                "Saved target-score identity/class checks failed at {} bits".format(bits)
            )
        hosts = [row["host_id"] for row in subset]
        for method_index, (method, score_key) in enumerate((
            ("centroid", "centroid_score"),
            ("one_nn", "one_nn_score"),
        )):
            scores = np.asarray(
                [float(row[score_key]) for row in subset], dtype=np.float64
            )
            metrics = metric_values(labels, scores)
            ci = host_cluster_bootstrap(
                labels,
                scores,
                hosts,
                args.bootstrap_repeats,
                args.seed + source_x * 10000 + bits * 10 + method_index,
            )
            q = (2 ** bits) / GROUP_ORDER
            target_metrics.append({
                "source_x": source_x,
                "target_payload_bits": bits,
                "method": method,
                "n_test_hosts": len(context["test_ids"]),
                "n_pairs": expected_pairs,
                "n_examples_per_class": expected_pairs,
                "q_public_support": q,
                "test_auroc": metrics["auroc"],
                "test_auroc_ci95_low": ci["auroc"][0],
                "test_auroc_ci95_high": ci["auroc"][1],
                "test_auprc": metrics["auprc"],
                "test_auprc_ci95_low": ci["auprc"][0],
                "test_auprc_ci95_high": ci["auprc"][1],
                "test_tpr_at_fpr_1pct": metrics["tpr_at_fpr_1pct"],
                "test_tpr_1pct_ci95_low": ci["tpr_at_fpr_1pct"][0],
                "test_tpr_1pct_ci95_high": ci["tpr_at_fpr_1pct"][1],
                "test_tpr_at_fpr_0_1pct": metrics["tpr_at_fpr_0_1pct"],
                "test_tpr_0_1pct_ci95_low": ci["tpr_at_fpr_0_1pct"][0],
                "test_tpr_0_1pct_ci95_high": ci["tpr_at_fpr_0_1pct"][1],
                "invariant_baseline_auroc": 0.5,
                "invariant_baseline_auprc": 0.5,
                "public_oracle_tpr_at_fpr_1pct": min(1.0, 0.01 / q),
                "public_oracle_tpr_at_fpr_0_1pct": min(1.0, 0.001 / q),
                "accuracy_at_zero_score": metrics["accuracy_at_zero_score"],
            })
        centroid = target_metrics[-2]
        one_nn = target_metrics[-1]
        print(
            "  recovered transfer X=1 -> b={} centroid AUROC={:.4f} AUPRC={:.4f}; "
            "1NN AUROC={:.4f} AUPRC={:.4f}".format(
                bits, centroid["test_auroc"], centroid["test_auprc"],
                one_nn["test_auroc"], one_nn["test_auprc"],
            ),
            flush=True,
        )
    return source_metrics, target_metrics


def save_source_model(
    model,
    support_embeddings: np.ndarray,
    support_labels: np.ndarray,
    support_ids: list[str],
    out_dir: Path,
    source_x: int,
) -> dict[str, Any]:
    weights_path = out_dir / "models" / "wp5c_osl_embedding_x{}.weights.h5".format(source_x)
    normalizer_path = out_dir / "models" / "wp5c_normalization_x{}.npz".format(source_x)
    support_path = out_dir / "models" / "wp5c_support_x{}.npz".format(source_x)
    weights_path.parent.mkdir(parents=True, exist_ok=True)

    model.embedding.save_weights(str(weights_path))
    norm_values = model.normalization_layer.get_weights()
    norm_payload = {
        "weight_{}".format(index): np.asarray(value)
        for index, value in enumerate(norm_values)
    }
    np.savez_compressed(normalizer_path, **norm_payload)
    np.savez_compressed(
        support_path,
        support_embeddings=support_embeddings,
        support_labels=support_labels,
        support_host_ids=np.asarray(support_ids, dtype="U64"),
    )
    return {
        "embedding_weights": str(weights_path),
        "embedding_weights_sha256": sha256_file(weights_path),
        "normalization": str(normalizer_path),
        "normalization_sha256": sha256_file(normalizer_path),
        "support": str(support_path),
        "support_sha256": sha256_file(support_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--batch-pairs", type=int, default=DEFAULT_BATCH_PAIRS)
    parser.add_argument("--embed-batch", type=int, default=DEFAULT_EMBED_BATCH)
    parser.add_argument("--bootstrap-repeats", type=int, default=DEFAULT_BOOTSTRAP)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from the validated X=1 score CSVs in an existing failed run directory.",
    )
    args = parser.parse_args()
    if (
        args.batch_pairs < 1
        or args.embed_batch < 1
        or args.bootstrap_repeats < 100
    ):
        parser.error("Batch sizes must be positive and bootstrap must be >=100")
    if args.seed != DEFAULT_SEED:
        parser.error("This preregistered WP5C protocol fixes seed {}".format(DEFAULT_SEED))

    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTEROP_THREADS", "2")

    context = prepare_inputs()
    print("WP5C few-shot X-LSB to permutation-only transfer")
    print("Candidate: {}".format(context["candidate"]))
    print("Candidate SHA256: {}".format(context["candidate_sha256"]))
    print("Weights cache SHA256: {}".format(context["weights_sha256"]))
    print("WP4B/WP4C manifests: cross-checked PASS")
    print("Source X-LSB payload: synthetic inert E1-A (not paper payload)")
    print("Source severities: {}".format(list(SOURCE_X_LEVELS)))
    print("Source support: 3 clean + 3 value-changed; train hosts only")
    print("Target: all 703 test hosts x 4 capacities x 3 WP4C replicates")
    print("Target pairs: {}".format(len(context["target_pairs"])))
    print("Target detector inputs exclude rank, payload, host/pair IDs and metadata")
    print("Source architecture: pinned Model X-Ray OSL Siamese CNN, mode=ub")

    if args.preflight_only:
        print("WP5C_PREFLIGHT=PASS")
        return 0

    out_dir = args.out_dir.expanduser().resolve()
    resume_manifest: dict[str, Any] | None = None
    if out_dir.exists():
        if not args.resume:
            raise FileExistsError(
                "Refusing to overwrite WP5C output; use --resume only for a validated partial run: "
                + str(out_dir)
            )
        manifest_path = out_dir / "manifest.json"
        if not manifest_path.is_file():
            raise RuntimeError("--resume requires an existing manifest.json")
        resume_manifest = read_json(manifest_path)
        if resume_manifest.get("status") != "FAILED":
            raise RuntimeError(
                "--resume only accepts the specific FAILED partial run; found "
                + repr(resume_manifest.get("status"))
            )
        failure_text = str(resume_manifest.get("failure", ""))
        if "dict contains fields not in fieldnames" not in failure_text:
            raise RuntimeError(
                "--resume failure is not the known heterogeneous-CSV writer failure"
            )
        if args.bootstrap_repeats != DEFAULT_BOOTSTRAP:
            raise RuntimeError(
                "--resume requires the original preregistered bootstrap count ({})".format(
                    DEFAULT_BOOTSTRAP
                )
            )
        expected_resume_fields = {
            "experiment_id": "WP5C-FSL-XLSB-TO-PERMUTATION-TRANSFER-001",
            "candidate_dataset_sha256": context["candidate_sha256"],
            "weights_cache_sha256": context["weights_sha256"],
            "wp4b_hosts_csv_sha256": context["hosts_sha256"],
            "wp4b_pairs_csv_sha256": context["pairs_sha256"],
            "source_payload_sha256": context["payload_sha256"],
            "source_x_levels": list(SOURCE_X_LEVELS),
            "target_payload_bits": list(PAYLOAD_BITS),
            "target_replicates": list(TARGET_REPLICATES),
        }
        for field, expected in expected_resume_fields.items():
            if resume_manifest.get(field) != expected:
                raise RuntimeError(
                    "--resume provenance mismatch for {}: {!r}".format(
                        field, resume_manifest.get(field)
                    )
                )
        if resume_manifest.get("support", {}).get("source_host_ids") != context["support_ids"]:
            raise RuntimeError("--resume support-host identities differ from this protocol")
        source_models_saved = resume_manifest.get("source_models", {})
        if set(source_models_saved) != {"1"}:
            raise RuntimeError(
                "--resume requires exactly the completed X=1 model, with no later X level"
            )
        for path_key, hash_key in (
            ("embedding_weights", "embedding_weights_sha256"),
            ("normalization", "normalization_sha256"),
            ("support", "support_sha256"),
        ):
            artifact_path = Path(source_models_saved["1"][path_key])
            if not artifact_path.is_file() or sha256_file(artifact_path) != source_models_saved["1"][hash_key]:
                raise RuntimeError(
                    "--resume X=1 model artifact missing or hash mismatch: " + str(artifact_path)
                )
        source_csv = out_dir / "wp5c_source_scores_x1.csv"
        target_csv = out_dir / "wp5c_target_scores_x1.csv"
        if not source_csv.is_file() or not target_csv.is_file():
            raise RuntimeError("--resume requires both X=1 source and target score CSVs")
    else:
        if args.resume:
            raise FileNotFoundError("--resume requested but output directory does not exist: " + str(out_dir))
        out_dir.mkdir(parents=True)

    manifest: dict[str, Any] = resume_manifest if resume_manifest is not None else {
        "experiment_id": "WP5C-FSL-XLSB-TO-PERMUTATION-TRANSFER-001",
        "status": "RUNNING",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "upstream_commit": UPSTREAM_COMMIT,
        "candidate_dataset": str(context["candidate"]),
        "candidate_dataset_sha256": context["candidate_sha256"],
        "weights_cache": str(context["weights_path"]),
        "weights_cache_sha256": context["weights_sha256"],
        "wp4b_hosts_csv_sha256": context["hosts_sha256"],
        "wp4b_pairs_csv_sha256": context["pairs_sha256"],
        "wp4b_manifest_path": str(context["wp4b_manifest_path"]),
        "wp4c_manifest_path": str(context["wp4c_manifest_path"]),
        "source_payload": str(context["payload_path"]),
        "source_payload_sha256": context["payload_sha256"],
        "source_payload_semantics": "synthetic inert E1 payload A; not Model X-Ray malware payload",
        "source_x_levels": list(SOURCE_X_LEVELS),
        "target_payload_bits": list(PAYLOAD_BITS),
        "target_replicates": list(TARGET_REPLICATES),
        "seed": args.seed,
        "bootstrap_repeats": args.bootstrap_repeats,
        "target_host_count": len(context["test_ids"]),
        "target_pairs": len(context["target_pairs"]),
        "target_pairs_per_capacity": {
            str(bits): 703 * len(TARGET_REPLICATES) for bits in PAYLOAD_BITS
        },
        "support": {
            "n_per_class": 3,
            "n_total": 6,
            "source_host_ids": context["support_ids"],
            "source_split": "GHRP trainset only",
            "host_disjoint_from_target_test": True,
        },
        "source_detector": {
            "api": "model_xray.fsl.train.train_fsl",
            "architecture": "osl_siamese_cnn",
            "mode": "ub",
            "image_representation": "gf",
            "image_size": [100, 100],
            "few_shot_support": "3 clean + 3 X-LSB-modified source checkpoint vectors",
            "source_input": "source vectors with X-LSB values overwritten by pinned upstream pipeline",
            "target_input": "x=0 GF image representation of raw permutation variants",
            "target_side_information": "none: no canonicalizer/rank/payload/host/pair metadata enters the model",
        },
        "target_feature_leakage_controls": [
            "group rank is used only by the offline materializer",
            "payload integer/bytes are not passed to detector",
            "host ID and pair ID are output metadata only",
            "split/root/dropout/nonlinearity/replicate/seed are not model inputs",
        ],
        "metrics": {
            "primary": ["AUROC", "AUPRC"],
            "secondary": ["TPR@FPR1%", "TPR@FPR0.1%"],
            "bootstrap": "host-clustered",
            "bootstrap_repeats": args.bootstrap_repeats,
            "tpr_caveat": "test ROC operating points are descriptive, not validation-calibrated thresholds",
        },
        "software": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "torch": torch.__version__,
            "platform": platform.platform(),
        },
        "outputs": {},
    }
    write_json(out_dir / "manifest.json", manifest)

    source_rows_all: list[dict[str, Any]] = []
    target_rows_all: list[dict[str, Any]] = []
    source_metric_rows: list[dict[str, Any]] = []
    target_metric_rows: list[dict[str, Any]] = []
    model_artifacts: dict[str, Any] = {}
    per_x_outputs: dict[str, Any] = {}

    if resume_manifest is not None:
        source_rows_x1 = read_csv(out_dir / "wp5c_source_scores_x1.csv")
        target_rows_x1 = read_csv(out_dir / "wp5c_target_scores_x1.csv")
        source_metrics_x1, target_metrics_x1 = summarize_saved_x1_scores(
            source_rows_x1, target_rows_x1, context, args
        )
        metrics_x1_path = out_dir / "wp5c_metrics_x1.csv"
        write_csv(metrics_x1_path, source_metrics_x1 + target_metrics_x1)
        source_rows_all.extend(source_rows_x1)
        target_rows_all.extend(target_rows_x1)
        source_metric_rows.extend(source_metrics_x1)
        target_metric_rows.extend(target_metrics_x1)
        model_artifacts.update(resume_manifest.get("source_models", {}))
        per_x_outputs["1"] = {
            "source_scores_csv_sha256": sha256_file(out_dir / "wp5c_source_scores_x1.csv"),
            "target_scores_csv_sha256": sha256_file(out_dir / "wp5c_target_scores_x1.csv"),
            "metrics_csv_sha256": sha256_file(metrics_x1_path),
        }
        manifest["status"] = "RUNNING"
        manifest.pop("failure", None)
        manifest.pop("partial_counts", None)
        manifest["bootstrap_repeats"] = args.bootstrap_repeats
        manifest["seed"] = args.seed
        manifest["completed_source_x"] = [1]
        manifest["source_models"] = model_artifacts
        manifest["per_x_outputs"] = per_x_outputs
        manifest["resume_used"] = True
        manifest["resume_project_commit"] = project_head()
        manifest["resume_timestamp_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(out_dir / "manifest.json", manifest)
        print(
            "RESUME: recovered X=1 from existing score CSVs; no X=1 retraining/inference.",
            flush=True,
        )

    try:
        import tensorflow as tf

        try:
            tf.config.set_visible_devices([], "GPU")
        except RuntimeError:
            pass

        for source_x in SOURCE_X_LEVELS:
            if resume_manifest is not None and source_x == 1:
                continue
            print("\nTRAIN SOURCE DETECTOR X={}".format(source_x), flush=True)
            model_seed = args.seed + 100 * source_x
            random.seed(model_seed)
            np.random.seed(model_seed)
            tf.keras.utils.set_random_seed(model_seed)

            support_ids = context["support_ids"]
            support_vectors_clean = np.stack([
                context["vectors"][host_id] for host_id in support_ids[:3]
            ])
            support_vectors_changed = np.stack([
                context["vectors"][host_id] for host_id in support_ids[3:]
            ])

            train_clean = image_batches(
                support_vectors_clean,
                context["img_pp_xlsb_attack"],
                context["payload_path"],
                x=0,
            )
            train_changed = image_batches(
                support_vectors_changed,
                context["img_pp_xlsb_attack"],
                context["payload_path"],
                x=source_x,
            )
            x_train = np.concatenate([train_clean, train_changed], axis=0)
            y_train = np.asarray([0, 0, 0, 1, 1, 1], dtype=np.int64)

            model = context["train_fsl"](
                x_train,
                y_train,
                model_arch="osl_siamese_cnn",
                imsize=100,
                mode="ub",
                verbose=0,
            )
            support_embeddings, support_labels, score_fn = support_score_functions(model)
            model_artifacts[str(source_x)] = save_source_model(
                model, support_embeddings, support_labels, support_ids,
                out_dir, source_x,
            )

            source_rows_this_x: list[dict[str, Any]] = []
            source_metrics_this_x: list[dict[str, Any]] = []
            for split, ids in (
                ("validation", context["validation_ids"]),
                ("test", context["test_ids"]),
            ):
                rows, source_metrics = evaluate_source_split(
                    model=model,
                    score_fn=score_fn,
                    split=split,
                    host_ids=ids,
                    context=context,
                    source_x=source_x,
                    batch_hosts=32,
                    embed_batch=args.embed_batch,
                )
                source_rows_this_x.extend(rows)
                for method in ("centroid", "one_nn"):
                    metrics = source_metrics[method]
                    source_metrics_this_x.append({
                        "source_x": source_x,
                        "split": split,
                        "method": method,
                        "n_hosts": source_metrics["n_hosts"],
                        "n_examples_per_class": source_metrics["n_examples_per_class"],
                        "auroc": metrics["auroc"],
                        "auprc": metrics["auprc"],
                        "tpr_at_fpr_1pct": metrics["tpr_at_fpr_1pct"],
                        "tpr_at_fpr_0_1pct": metrics["tpr_at_fpr_0_1pct"],
                        "accuracy_at_zero_score": metrics["accuracy_at_zero_score"],
                    })
                    print(
                        "  source {} X={} {} AUROC={:.4f} AUPRC={:.4f}".format(
                            split, source_x, method,
                            metrics["auroc"], metrics["auprc"],
                        ),
                        flush=True,
                    )

            target_rows_this_x = evaluate_target_permutations(
                model=model,
                score_fn=score_fn,
                context=context,
                source_x=source_x,
                batch_pairs=args.batch_pairs,
                embed_batch=args.embed_batch,
            )
            target_metrics_this_x: list[dict[str, Any]] = []
            for bits in PAYLOAD_BITS:
                subset = [
                    row for row in target_rows_this_x
                    if int(row["payload_bits"]) == bits
                ]
                expected_rows = 2 * 703 * len(TARGET_REPLICATES)
                if len(subset) != expected_rows:
                    raise RuntimeError(
                        "Unexpected target score count at {} bits".format(bits)
                    )
                y = np.asarray([int(row["label"]) for row in subset], dtype=np.int8)
                hosts = [row["host_id"] for row in subset]
                for method in ("centroid", "one_nn"):
                    scores = np.asarray(
                        [float(row[method + "_score"]) for row in subset],
                        dtype=np.float64,
                    )
                    metrics = metric_values(y, scores)
                    ci = host_cluster_bootstrap(
                        y, scores, hosts,
                        args.bootstrap_repeats,
                        args.seed + source_x * 10000 + bits * 10 + (
                            0 if method == "centroid" else 1
                        ),
                    )
                    q = (2 ** bits) / GROUP_ORDER
                    target_metrics_this_x.append({
                        "source_x": source_x,
                        "target_payload_bits": bits,
                        "method": method,
                        "n_test_hosts": 703,
                        "n_pairs": 703 * len(TARGET_REPLICATES),
                        "n_examples_per_class": 703 * len(TARGET_REPLICATES),
                        "q_public_support": q,
                        "test_auroc": metrics["auroc"],
                        "test_auroc_ci95_low": ci["auroc"][0],
                        "test_auroc_ci95_high": ci["auroc"][1],
                        "test_auprc": metrics["auprc"],
                        "test_auprc_ci95_low": ci["auprc"][0],
                        "test_auprc_ci95_high": ci["auprc"][1],
                        "test_tpr_at_fpr_1pct": metrics["tpr_at_fpr_1pct"],
                        "test_tpr_1pct_ci95_low": ci["tpr_at_fpr_1pct"][0],
                        "test_tpr_1pct_ci95_high": ci["tpr_at_fpr_1pct"][1],
                        "test_tpr_at_fpr_0_1pct": metrics["tpr_at_fpr_0_1pct"],
                        "test_tpr_0_1pct_ci95_low": ci["tpr_at_fpr_0_1pct"][0],
                        "test_tpr_0_1pct_ci95_high": ci["tpr_at_fpr_0_1pct"][1],
                        "invariant_baseline_auroc": 0.5,
                        "invariant_baseline_auprc": 0.5,
                        "public_oracle_tpr_at_fpr_1pct": min(1.0, 0.01 / q),
                        "public_oracle_tpr_at_fpr_0_1pct": min(1.0, 0.001 / q),
                        "accuracy_at_zero_score": metrics["accuracy_at_zero_score"],
                    })
                print(
                    "  transfer X={} -> b={} centroid AUROC={:.4f} AUPRC={:.4f}; "
                    "1NN AUROC={:.4f} AUPRC={:.4f}".format(
                        source_x, bits,
                        target_metrics_this_x[-2]["test_auroc"],
                        target_metrics_this_x[-2]["test_auprc"],
                        target_metrics_this_x[-1]["test_auroc"],
                        target_metrics_this_x[-1]["test_auprc"],
                    ),
                    flush=True,
                )

            source_scores_path = out_dir / "wp5c_source_scores_x{}.csv".format(source_x)
            target_scores_path = out_dir / "wp5c_target_scores_x{}.csv".format(source_x)
            source_x_metrics_path = out_dir / "wp5c_metrics_x{}.csv".format(source_x)
            write_csv(source_scores_path, source_rows_this_x)
            write_csv(target_scores_path, target_rows_this_x)
            write_csv(
                source_x_metrics_path,
                source_metrics_this_x + target_metrics_this_x,
            )

            source_rows_all.extend(source_rows_this_x)
            target_rows_all.extend(target_rows_this_x)
            source_metric_rows.extend(source_metrics_this_x)
            target_metric_rows.extend(target_metrics_this_x)
            per_x_outputs[str(source_x)] = {
                "source_scores_csv_sha256": sha256_file(source_scores_path),
                "target_scores_csv_sha256": sha256_file(target_scores_path),
                "metrics_csv_sha256": sha256_file(source_x_metrics_path),
            }
            manifest["source_models"] = model_artifacts
            manifest["completed_source_x"] = [
                int(value) for value in model_artifacts.keys()
            ]
            manifest["per_x_outputs"] = per_x_outputs
            write_json(out_dir / "manifest.json", manifest)

            del model
            tf.keras.backend.clear_session()
            gc.collect()

        source_metrics_path = out_dir / "wp5c_source_domain_metrics.csv"
        target_metrics_path = out_dir / "wp5c_transfer_metrics.csv"
        source_scores_path = out_dir / "wp5c_source_domain_scores.csv"
        target_scores_path = out_dir / "wp5c_target_transfer_scores.csv"
        write_csv(source_metrics_path, source_metric_rows)
        write_csv(target_metrics_path, target_metric_rows)
        write_csv(source_scores_path, source_rows_all)
        write_csv(target_scores_path, target_rows_all)

        manifest["status"] = "COMPLETED"
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["counts"] = {
            "source_models_trained": len(model_artifacts),
            "source_metrics_rows": len(source_metric_rows),
            "target_metric_rows": len(target_metric_rows),
            "source_score_rows": len(source_rows_all),
            "target_score_rows": len(target_rows_all),
            "target_pairs_per_source_model": len(context["target_pairs"]),
            "target_variants_per_source_model": 2 * len(context["target_pairs"]),
        }
        manifest["source_models"] = model_artifacts
        manifest["per_x_outputs"] = per_x_outputs
        manifest["outputs"] = {
            "source_domain_metrics_csv": {
                "path": str(source_metrics_path),
                "sha256": sha256_file(source_metrics_path),
            },
            "target_transfer_metrics_csv": {
                "path": str(target_metrics_path),
                "sha256": sha256_file(target_metrics_path),
            },
            "source_domain_scores_csv": {
                "path": str(source_scores_path),
                "sha256": sha256_file(source_scores_path),
            },
            "target_transfer_scores_csv": {
                "path": str(target_scores_path),
                "sha256": sha256_file(target_scores_path),
            },
        }
        write_json(out_dir / "manifest.json", manifest)

        print("\nSUMMARY")
        print("source_models_trained={}".format(len(model_artifacts)))
        print("target_pairs_per_model={}".format(len(context["target_pairs"])))
        print("target_variants_per_model={}".format(2 * len(context["target_pairs"])))
        print("metrics CSV {}".format(target_metrics_path))
        print("metrics SHA256 {}".format(manifest["outputs"]["target_transfer_metrics_csv"]["sha256"]))
        print("manifest {}".format(out_dir / "manifest.json"))
        print("WP5C_TRANSFER=COMPLETED")
        return 0

    except Exception as error:
        manifest["status"] = "FAILED"
        manifest["failure"] = type(error).__name__ + ": " + str(error)
        manifest["source_models"] = model_artifacts
        manifest["per_x_outputs"] = per_x_outputs
        manifest["partial_counts"] = {
            "source_models_trained": len(model_artifacts),
            "source_metric_rows": len(source_metric_rows),
            "target_metric_rows": len(target_metric_rows),
            "source_score_rows": len(source_rows_all),
            "target_score_rows": len(target_rows_all),
        }
        write_json(out_dir / "manifest.json", manifest)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
