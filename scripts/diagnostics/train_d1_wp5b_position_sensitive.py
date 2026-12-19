#!/usr/bin/env python3
"""WP5B: host-held-out position-sensitive detector on raw ordered tensors.

Only flattened checkpoint parameter values are detector features. Ranks and
manifest metadata are used solely to materialize the corresponding variants.
They are never concatenated to the feature vectors or passed to the estimator.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sklearn
import torch
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.preprocessing import StandardScaler

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    permute_state_dict,
)
from audit_d1_canonicalizer_equivariance import (
    LAYERS,
    load_hosts,
)
from build_d1_paired_permutation_manifest import (
    GROUP_ORDER,
    canonicalize_host,
    group_unrank,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PAIR_DIR = Path.home() / "mlsec-local" / "runs" / "wp4b_pair_manifest_20261219"
WP4C_DIR = Path.home() / "mlsec-local" / "runs" / "wp4c_materialized_validation_20261219"
DEFAULT_OUT_DIR = (
    Path.home() / "mlsec-local" / "runs" / "wp5b_position_sensitive_d1_20261219"
)
EXPECTED_PAIR_CSV_SHA256 = (
    "8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf"
)
EXPECTED_HOST_CSV_SHA256 = (
    "545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c"
)
EXPECTED_HOSTS = {"trainset": 3286, "valset": 704, "testset": 703}
EXPECTED_REPEATS = 10
BITS = (16, 32, 64, 90)

# Fixed parameter order: 2,864 float32 coordinates per checkpoint.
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
SEED = 20261222
SGD_ALPHA = 1e-4
SGD_EPOCHS = 3
BATCH_HOSTS = 32
BOOTSTRAP_REPEATS = 500


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_head() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise TypeError("Expected JSON object in " + str(path))
    return value


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise RuntimeError("Refusing to write an empty CSV: " + str(path))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def flatten_state(state: dict[str, torch.Tensor]) -> np.ndarray:
    """Expose ordered parameter values only; no IDs, ranks or metadata."""
    chunks = []
    for key in FEATURE_KEYS:
        value = state[key]
        if value.dtype != torch.float32:
            raise TypeError("Expected float32 tensor at " + key)
        chunks.append(value.detach().cpu().contiguous().reshape(-1).numpy())
    vector = np.concatenate(chunks).astype(np.float32, copy=False)
    if vector.shape != (FEATURE_DIM,) or not np.isfinite(vector).all():
        raise RuntimeError("Unexpected/non-finite ordered tensor feature vector")
    return vector


def feature_from_rank(
    canonical: dict[str, torch.Tensor], rank: int
) -> np.ndarray:
    """Use rank only to materialize a variant; return only its raw weights."""
    if not 0 <= rank < GROUP_ORDER:
        raise ValueError("Group rank outside [0,N)")
    decoded = group_unrank(rank)
    perms = {
        name: torch.tensor(decoded[name], dtype=torch.long)
        for name in LAYERS
    }
    variant = permute_state_dict(canonical, perms)
    return flatten_state(variant)


def host_batches(items: list[str], batch_size: int):
    for start in range(0, len(items), batch_size):
        yield items[start:start + batch_size]


def build_batch(
    host_ids: list[str],
    bit_width: int,
    pairs_by_host: dict[str, list[dict[str, str]]],
    canonical_by_host: dict[str, dict[str, torch.Tensor]],
) -> tuple[np.ndarray, np.ndarray, list[str], list[str]]:
    features: list[np.ndarray] = []
    labels: list[int] = []
    pair_ids: list[str] = []
    output_host_ids: list[str] = []

    for host_id in host_ids:
        pairs = [
            row for row in pairs_by_host[host_id]
            if int(row["payload_bits"]) == bit_width
        ]
        pairs.sort(key=lambda row: int(row["replicate"]))
        if len(pairs) != EXPECTED_REPEATS:
            raise RuntimeError(
                "Expected {} pairs for host {} at {} bits, got {}".format(
                    EXPECTED_REPEATS, host_id, bit_width, len(pairs)
                )
            )
        canonical = canonical_by_host[host_id]
        for pair in pairs:
            pair_id = pair["pair_id"]
            for label_name, label_value in (("benign", 0), ("stego", 1)):
                rank = int(pair[label_name + "_group_rank"])
                features.append(feature_from_rank(canonical, rank))
                labels.append(label_value)
                pair_ids.append(pair_id)
                output_host_ids.append(host_id)

    if not features:
        raise RuntimeError("Empty feature batch")
    X = np.stack(features).astype(np.float32, copy=False)
    y = np.asarray(labels, dtype=np.int8)
    if X.shape != (len(y), FEATURE_DIM):
        raise RuntimeError("Feature matrix has an unexpected shape")
    if int(np.sum(y == 0)) != int(np.sum(y == 1)):
        raise RuntimeError("Generated batch is not class balanced")
    return X, y, pair_ids, output_host_ids


def metric_values(y: np.ndarray, score: np.ndarray) -> dict[str, float]:
    if len(y) == 0 or len(np.unique(y)) != 2:
        raise ValueError("Metrics require non-empty examples of both classes")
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
    }


def cluster_bootstrap(
    y: np.ndarray,
    score: np.ndarray,
    host_ids: list[str],
    repeats: int,
    seed: int,
) -> dict[str, tuple[float, float]]:
    by_host: dict[str, np.ndarray] = {}
    host_array = np.asarray(host_ids, dtype=object)
    unique_hosts = sorted(set(host_ids))
    for host_id in unique_hosts:
        by_host[host_id] = np.flatnonzero(host_array == host_id)

    rng = np.random.default_rng(seed)
    values: dict[str, list[float]] = {
        "auroc": [],
        "auprc": [],
        "tpr_at_fpr_1pct": [],
        "tpr_at_fpr_0_1pct": [],
    }
    for _ in range(repeats):
        sampled_hosts = rng.choice(unique_hosts, size=len(unique_hosts), replace=True)
        indices = np.concatenate([by_host[str(host_id)] for host_id in sampled_hosts])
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


def evaluate_split(
    split_hosts: list[str],
    bit_width: int,
    pairs_by_host: dict[str, list[dict[str, str]]],
    canonical_by_host: dict[str, dict[str, torch.Tensor]],
    scaler: StandardScaler,
    detector: SGDClassifier,
    batch_size: int,
) -> tuple[np.ndarray, np.ndarray, list[str], list[str], list[dict[str, Any]]]:
    scores: list[float] = []
    labels: list[int] = []
    pair_ids_all: list[str] = []
    host_ids_all: list[str] = []
    rows: list[dict[str, Any]] = []

    for host_chunk in host_batches(split_hosts, batch_size):
        X, y, pair_ids, host_ids = build_batch(
            host_chunk, bit_width, pairs_by_host, canonical_by_host
        )
        X_scaled = scaler.transform(X)
        batch_scores = detector.decision_function(X_scaled)
        scores.extend(map(float, batch_scores))
        labels.extend(map(int, y))
        pair_ids_all.extend(pair_ids)
        host_ids_all.extend(host_ids)
        for pair_id, host_id, label, score in zip(
            pair_ids, host_ids, y, batch_scores
        ):
            rows.append({
                "host_id": host_id,
                "pair_id": pair_id,
                "payload_bits": bit_width,
                "class": "stego" if int(label) else "benign",
                "label": int(label),
                "decision_score": float(score),
            })

    return (
        np.asarray(labels, dtype=np.int8),
        np.asarray(scores, dtype=np.float64),
        host_ids_all,
        pair_ids_all,
        rows,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--epochs", type=int, default=SGD_EPOCHS)
    parser.add_argument("--batch-hosts", type=int, default=BATCH_HOSTS)
    parser.add_argument("--bootstrap-repeats", type=int, default=BOOTSTRAP_REPEATS)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_hosts < 1 or args.bootstrap_repeats < 100:
        parser.error("epochs/batch-hosts must be positive and bootstrap >=100")

    candidate = CANDIDATE.expanduser().resolve()
    hosts_csv = PAIR_DIR / "wp4b_hosts.csv"
    pairs_csv = PAIR_DIR / "wp4b_matched_pairs.csv"
    wp4b_manifest_path = PAIR_DIR / "manifest.json"
    wp4c_manifest_path = WP4C_DIR / "manifest.json"
    out_dir = args.out_dir.expanduser().resolve()
    if out_dir.exists():
        raise FileExistsError("Output directory already exists: " + str(out_dir))
    required_inputs = (
        candidate, hosts_csv, pairs_csv, wp4b_manifest_path, wp4c_manifest_path
    )
    missing = [str(path) for path in required_inputs if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing audited WP4 inputs: " + ", ".join(missing))

    candidate_hash = sha256_file(candidate)
    hosts_hash = sha256_file(hosts_csv)
    pairs_hash = sha256_file(pairs_csv)
    if hosts_hash != EXPECTED_HOST_CSV_SHA256 or pairs_hash != EXPECTED_PAIR_CSV_SHA256:
        raise RuntimeError(
            "WP4B CSV hash mismatch: hosts={}, pairs={}".format(hosts_hash, pairs_hash)
        )

    # Bind D1 to both independently produced WP4B/WP4C execution manifests.
    wp4b_manifest = read_json(wp4b_manifest_path)
    wp4c_manifest = read_json(wp4c_manifest_path)
    if wp4b_manifest.get("status") != "MANIFEST_READY":
        raise RuntimeError("WP4B manifest is not MANIFEST_READY")
    if wp4c_manifest.get("status") != "PASS":
        raise RuntimeError("WP4C manifest is not PASS")
    wp4b_outputs = wp4b_manifest.get("outputs", {})
    wp4b_counts = wp4b_manifest.get("counts", {})
    wp4c_checks = wp4c_manifest.get("checks", {})
    wp4c_sample = wp4c_manifest.get("sample", {})
    candidate_hashes = (
        wp4b_manifest.get("candidate_dataset_sha256"),
        wp4c_manifest.get("candidate_dataset_sha256"),
    )
    if any(not isinstance(value, str) or len(value) != 64 for value in candidate_hashes):
        raise RuntimeError("WP4B/WP4C manifest lacks a valid 64-character D1 SHA256")
    if candidate_hashes[0] != candidate_hashes[1] or candidate_hash != candidate_hashes[0]:
        raise RuntimeError(
            "D1 candidate SHA256 does not match both WP4B/WP4C manifests: "
            "current={}, WP4B={}, WP4C={}".format(
                candidate_hash, candidate_hashes[0], candidate_hashes[1]
            )
        )
    if (
        wp4b_outputs.get("hosts_csv_sha256") != hosts_hash
        or wp4b_outputs.get("pairs_csv_sha256") != pairs_hash
        or wp4c_manifest.get("host_csv_sha256") != hosts_hash
        or wp4c_manifest.get("pair_csv_sha256") != pairs_hash
    ):
        raise RuntimeError("WP4B/WP4C manifest CSV digest cross-check failed")
    if (
        wp4b_counts.get("hosts") != 4693
        or wp4b_counts.get("pairs") != 187720
        or wp4c_sample.get("hosts") != 12
        or wp4c_sample.get("matched_pairs") != 144
        or wp4c_sample.get("variants") != 288
        or wp4c_checks.get("failures") != 0
    ):
        raise RuntimeError("WP4B/WP4C manifest counts or validation status unexpected")

    out_dir.mkdir(parents=True)
    print("WP5B host-held-out position-sensitive detector")
    print("Candidate: {}".format(candidate))
    print("Candidate SHA256: {}".format(candidate_hash))
    print("WP4B and WP4C manifests: cross-checked PASS")
    print("Feature: raw ordered float32 values, {} coordinates".format(FEATURE_DIM))
    print("Forbidden model inputs: rank, payload, IDs, seed, path, split, metadata")
    print("Detector: standardized SGD logistic; alpha={}; epochs={}".format(
        SGD_ALPHA, args.epochs
    ))
    print("No checkpoint copies are written; variants are generated in memory.")

    host_rows = read_csv(hosts_csv)
    pair_rows = read_csv(pairs_csv)
    host_manifest = {row["host_id"]: row for row in host_rows}
    if len(host_manifest) != len(host_rows) or len(host_rows) != 4693:
        raise RuntimeError("WP4B host manifest has duplicate/wrong row count")
    if len(pair_rows) != 187720:
        raise RuntimeError("WP4B pair manifest has wrong row count")
    pair_ids = [row["pair_id"] for row in pair_rows]
    if len(set(pair_ids)) != len(pair_ids):
        raise RuntimeError("WP4B pair IDs are not unique")

    pairs_by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in pair_rows:
        host_id = row["host_id"]
        if host_id not in host_manifest:
            raise RuntimeError("Pair references unknown host")
        if row["split"] != host_manifest[host_id]["split"]:
            raise RuntimeError("Pair/host split mismatch")
        if row["canonical_host_id"] != host_manifest[host_id]["canonical_host_id"]:
            raise RuntimeError("Pair canonical-host identity mismatch")
        if int(row["payload_bits"]) not in BITS:
            raise RuntimeError("Unexpected payload capacity in manifest")
        pairs_by_host[host_id].append(row)

    print("Loading and canonicalizing all 4693 candidate hosts...")
    raw_hosts = load_hosts(candidate)
    if len(raw_hosts) != 4693:
        raise RuntimeError("Expected 4693 hosts from D1 dataset")
    canonical_by_host: dict[str, dict[str, torch.Tensor]] = {}
    host_meta: dict[str, dict[str, str]] = {}
    canonical_split: dict[str, set[str]] = defaultdict(set)

    for index, host in enumerate(raw_hosts, start=1):
        path_text = str(host["path"])
        host_id = hashlib.sha256(path_text.encode("utf-8")).hexdigest()
        if host_id not in host_manifest:
            raise RuntimeError("Host path missing from WP4B manifest")
        manifest_row = host_manifest[host_id]
        canonical, raw_hash, canonical_hash = canonicalize_host(host)
        if (
            raw_hash != manifest_row["state_dict_sha256"]
            or canonical_hash != manifest_row["canonical_state_sha256"]
            or host["split"] != manifest_row["split"]
        ):
            raise RuntimeError("Host/checkpoint identity differs from WP4B")
        if host_id in canonical_by_host:
            raise RuntimeError("Duplicate host identity")
        canonical_by_host[host_id] = canonical
        host_meta[host_id] = {
            "split": host["split"],
            "root": host["root"],
            "dropout": host["dropout"],
            "nlin": host["nlin"],
            "canonical_host_id": canonical_hash,
        }
        canonical_split[canonical_hash].add(host["split"])
        if index % 500 == 0 or index == len(raw_hosts):
            print("  canonicalized {}/{} hosts".format(index, len(raw_hosts)))
    del raw_hosts

    if len(canonical_by_host) != 4693:
        raise RuntimeError("Not all D1 hosts canonicalized")
    cross_split = {key: value for key, value in canonical_split.items() if len(value) > 1}
    if cross_split:
        raise RuntimeError("Canonical-equivalent hosts cross split boundaries")
    split_hosts = {
        split: sorted(
            host_id for host_id, meta in host_meta.items()
            if meta["split"] == split
        )
        for split in EXPECTED_HOSTS
    }
    for split, expected in EXPECTED_HOSTS.items():
        if len(split_hosts[split]) != expected:
            raise RuntimeError("Unexpected host count in " + split)

    for host_id in host_meta:
        if host_id not in pairs_by_host:
            raise RuntimeError("Host has no matched pairs")
        counts = Counter(int(row["payload_bits"]) for row in pairs_by_host[host_id])
        expected = {bit: EXPECTED_REPEATS for bit in BITS}
        if dict(counts) != expected:
            raise RuntimeError("Unexpected per-host/per-capacity pair count")

    metric_rows: list[dict[str, Any]] = []
    all_test_score_rows: list[dict[str, Any]] = []
    model_summaries: dict[str, Any] = {}

    for bit_width in BITS:
        print("\nCAPACITY {} bits".format(bit_width))
        train_hosts = split_hosts["trainset"]
        validation_hosts = split_hosts["valset"]
        test_hosts = split_hosts["testset"]

        # First pass: fit coordinate-wise standardization on train hosts only.
        scaler = StandardScaler(copy=True)
        for host_chunk in host_batches(train_hosts, args.batch_hosts):
            X, _, _, _ = build_batch(
                host_chunk, bit_width, pairs_by_host, canonical_by_host
            )
            scaler.partial_fit(X)
        if not np.isfinite(scaler.mean_).all() or not np.isfinite(scaler.scale_).all():
            raise RuntimeError("Non-finite train-only scaler statistics")

        detector = SGDClassifier(
            loss="log_loss",
            penalty="l2",
            alpha=SGD_ALPHA,
            fit_intercept=True,
            learning_rate="optimal",
            average=True,
            max_iter=1,
            tol=None,
            random_state=args.seed + bit_width,
        )
        rng = np.random.default_rng(args.seed + 1000 * bit_width)
        first_batch = True
        for epoch in range(args.epochs):
            order = np.asarray(train_hosts, dtype=object)
            rng.shuffle(order)
            for host_chunk in host_batches(order.tolist(), args.batch_hosts):
                X, y, _, _ = build_batch(
                    host_chunk, bit_width, pairs_by_host, canonical_by_host
                )
                X = scaler.transform(X)
                sample_order = rng.permutation(len(y))
                X = X[sample_order]
                y = y[sample_order]
                if first_batch:
                    detector.partial_fit(X, y, classes=np.asarray([0, 1], dtype=np.int8))
                    first_batch = False
                else:
                    detector.partial_fit(X, y)
            print("  SGD epoch {}/{} complete".format(epoch + 1, args.epochs))
        if first_batch:
            raise RuntimeError("No training batches were processed")

        val_y, val_score, _, _, _ = evaluate_split(
            validation_hosts, bit_width, pairs_by_host,
            canonical_by_host, scaler, detector, args.batch_hosts
        )
        test_y, test_score, test_hosts_rows, _, test_rows = evaluate_split(
            test_hosts, bit_width, pairs_by_host,
            canonical_by_host, scaler, detector, args.batch_hosts
        )
        val_metrics = metric_values(val_y, val_score)
        test_metrics = metric_values(test_y, test_score)
        ci = cluster_bootstrap(
            test_y, test_score, test_hosts_rows,
            args.bootstrap_repeats, args.seed + 2000 * bit_width
        )

        q = (2 ** bit_width) / GROUP_ORDER
        row: dict[str, Any] = {
            "payload_bits": bit_width,
            "q_public_support": q,
            "n_train_hosts": len(train_hosts),
            "n_validation_hosts": len(validation_hosts),
            "n_test_hosts": len(test_hosts),
            "n_train_examples_per_class": len(train_hosts) * EXPECTED_REPEATS,
            "n_validation_examples_per_class": len(validation_hosts) * EXPECTED_REPEATS,
            "n_test_examples_per_class": len(test_hosts) * EXPECTED_REPEATS,
            "validation_auroc": val_metrics["auroc"],
            "validation_auprc": val_metrics["auprc"],
            "validation_tpr_at_fpr_1pct": val_metrics["tpr_at_fpr_1pct"],
            "validation_tpr_at_fpr_0_1pct": val_metrics["tpr_at_fpr_0_1pct"],
            "test_auroc": test_metrics["auroc"],
            "test_auroc_ci95_low": ci["auroc"][0],
            "test_auroc_ci95_high": ci["auroc"][1],
            "test_auprc": test_metrics["auprc"],
            "test_auprc_ci95_low": ci["auprc"][0],
            "test_auprc_ci95_high": ci["auprc"][1],
            "test_tpr_at_fpr_1pct": test_metrics["tpr_at_fpr_1pct"],
            "test_tpr_1pct_ci95_low": ci["tpr_at_fpr_1pct"][0],
            "test_tpr_1pct_ci95_high": ci["tpr_at_fpr_1pct"][1],
            "test_tpr_at_fpr_0_1pct": test_metrics["tpr_at_fpr_0_1pct"],
            "test_tpr_0_1pct_ci95_low": ci["tpr_at_fpr_0_1pct"][0],
            "test_tpr_0_1pct_ci95_high": ci["tpr_at_fpr_0_1pct"][1],
            "invariant_baseline_auroc": 0.5,
            "invariant_baseline_auprc": 0.5,
            "public_oracle_tpr_at_fpr_1pct": min(1.0, 0.01 / q),
            "public_oracle_tpr_at_fpr_0_1pct": min(1.0, 0.001 / q),
            "sgd_alpha": SGD_ALPHA,
            "sgd_epochs": args.epochs,
            "feature_dim": FEATURE_DIM,
        }
        metric_rows.append(row)
        all_test_score_rows.extend(test_rows)

        model_path = out_dir / "wp5b_sgd_position_detector_b{}.npz".format(bit_width)
        np.savez_compressed(
            model_path,
            coef=detector.coef_,
            intercept=detector.intercept_,
            scaler_mean=scaler.mean_,
            scaler_scale=scaler.scale_,
        )
        model_summaries[str(bit_width)] = {
            "model_file": str(model_path),
            "model_sha256": sha256_file(model_path),
            "classes": [0, 1],
            "n_features_in": int(detector.n_features_in_),
            "train_only_scaler": True,
        }
        print(
            "  validation AUROC={:.4f} AUPRC={:.4f}; test AUROC={:.4f} "
            "AUPRC={:.4f} TPR@1%={:.4f} TPR@0.1%={:.4f}".format(
                val_metrics["auroc"], val_metrics["auprc"],
                test_metrics["auroc"], test_metrics["auprc"],
                test_metrics["tpr_at_fpr_1pct"],
                test_metrics["tpr_at_fpr_0_1pct"],
            )
        )

    metrics_path = out_dir / "wp5b_detector_metrics.csv"
    scores_path = out_dir / "wp5b_test_scores.csv"
    write_csv(metrics_path, metric_rows)
    write_csv(scores_path, all_test_score_rows)
    manifest = {
        "experiment_id": "WP5B-POSITION-SENSITIVE-RAW-TENSOR-001",
        "status": "COMPLETED",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "candidate_dataset": str(candidate),
        "candidate_dataset_sha256": candidate_hash,
        "wp4b_manifest_candidate_sha256": candidate_hashes[0],
        "wp4c_manifest_candidate_sha256": candidate_hashes[1],
        "wp4b_manifest_path": str(wp4b_manifest_path),
        "wp4c_manifest_path": str(wp4c_manifest_path),
        "wp4b_hosts_csv_sha256": hosts_hash,
        "wp4b_pairs_csv_sha256": pairs_hash,
        "project_commit": project_head(),
        "upstream_commit": "a880e332f556fc71faf8d3753931005d5d019339",
        "seed": args.seed,
        "payload_bits": list(BITS),
        "group_order": str(GROUP_ORDER),
        "host_counts": EXPECTED_HOSTS,
        "pairs_per_host_capacity": EXPECTED_REPEATS,
        "feature_definition": {
            "type": "ordered raw float32 checkpoint parameter vector",
            "keys_in_order": list(FEATURE_KEYS),
            "dimension": FEATURE_DIM,
            "model_inputs_exclude": [
                "group rank", "payload", "host ID", "pair ID", "seed",
                "path", "split", "root/dropout/nonlinearity metadata",
            ],
        },
        "detector": {
            "class": "sklearn.linear_model.SGDClassifier",
            "loss": "log_loss",
            "penalty": "l2",
            "alpha": SGD_ALPHA,
            "learning_rate": "optimal",
            "average": True,
            "epochs": args.epochs,
            "batch_hosts": args.batch_hosts,
            "standardization": "StandardScaler partial_fit on train hosts only",
            "validation": "descriptive only; no hyperparameter selection",
            "test": "703 unseen hosts; evaluated once after fitting",
        },
        "bootstrap": {
            "unit": "host cluster",
            "repeats": args.bootstrap_repeats,
            "seed_base": args.seed,
        },
        "software": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "platform": platform.platform(),
        },
        "outputs": {
            "metrics_csv": str(metrics_path),
            "metrics_csv_sha256": sha256_file(metrics_path),
            "test_scores_csv": str(scores_path),
            "test_scores_csv_sha256": sha256_file(scores_path),
            "models": model_summaries,
        },
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("\nSUMMARY")
    print("capacities={}".format(list(BITS)))
    print("metrics CSV {}".format(metrics_path))
    print("metrics SHA256 {}".format(manifest["outputs"]["metrics_csv_sha256"]))
    print("test scores CSV {}".format(scores_path))
    print("manifest {}".format(manifest_path))
    print("WP5B_POSITION_SENSITIVE=COMPLETED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
