#!/usr/bin/env python3
"""WP3/H1: host-held-out prediction of native neuron position from weight content.

Uses the frozen local GHRP STL10 candidate only. For each hidden unit/channel,
the feature signature is the sorted multiset of incoming and outgoing weights
plus its bias. This is invariant to reordering of the neighbouring hidden
axis and is a conservative content-only probe.

The GHRP trainset trains probes, valset is descriptive validation, and testset
is the held-out primary evaluation. No variants of a host cross splits.
No detector/FSL training, checkpoint writing, or downloads.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from test_d1_function_preserving_permutations import (
    CANDIDATE, ROOT, SOURCE_ROOTS, metadata,
)

LAYERS = ("conv1", "conv2", "conv3", "fc1")
SPLIT_ORDER = ("trainset", "valset", "testset")
NULL_REPEATS_DEFAULT = 1000
BOOTSTRAP_REPEATS_DEFAULT = 2000
SEED_DEFAULT = 20261219


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_head() -> str | None:
    root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def sorted_signature(incoming: np.ndarray, outgoing: np.ndarray, bias: float) -> np.ndarray:
    """Permutation-invariant content signature; no position or host ID included."""
    in_sorted = np.sort(np.asarray(incoming, dtype=np.float32).reshape(-1))
    out_sorted = np.sort(np.asarray(outgoing, dtype=np.float32).reshape(-1))
    return np.concatenate((
        in_sorted,
        out_sorted,
        np.asarray([bias], dtype=np.float32),
    ))


def extract_layer_features(state_dict: dict) -> dict[str, np.ndarray]:
    """Return one row per native unit, using producer and consumer tensors."""
    w0 = state_dict["module_list.0.weight"].detach().cpu().numpy()
    b0 = state_dict["module_list.0.bias"].detach().cpu().numpy()
    w3 = state_dict["module_list.3.weight"].detach().cpu().numpy()
    b3 = state_dict["module_list.3.bias"].detach().cpu().numpy()
    w6 = state_dict["module_list.6.weight"].detach().cpu().numpy()
    b6 = state_dict["module_list.6.bias"].detach().cpu().numpy()
    w9 = state_dict["module_list.9.weight"].detach().cpu().numpy()
    b9 = state_dict["module_list.9.bias"].detach().cpu().numpy()
    w11 = state_dict["module_list.11.weight"].detach().cpu().numpy()
    b11 = state_dict["module_list.11.bias"].detach().cpu().numpy()

    # Fixed D1 geometry established by the full-population signature audit.
    if (w0.shape, w3.shape, w6.shape, w9.shape, w11.shape) != (
        (8, 3, 5, 5), (6, 8, 5, 5), (4, 6, 2, 2), (20, 36), (10, 20)
    ):
        raise ValueError("Unexpected D1 state_dict geometry")

    fc1_as_channels = w9.reshape(20, 4, 9)
    features: dict[str, list[np.ndarray]] = {
        "conv1": [], "conv2": [], "conv3": [], "fc1": []
    }

    for i in range(8):
        incoming = w0[i]
        outgoing = w3[:, i, :, :]
        features["conv1"].append(sorted_signature(incoming, outgoing, float(b0[i])))

    for i in range(6):
        incoming = w3[i]
        outgoing = w6[:, i, :, :]
        features["conv2"].append(sorted_signature(incoming, outgoing, float(b3[i])))

    for i in range(4):
        incoming = w6[i]
        outgoing = fc1_as_channels[:, i, :]
        features["conv3"].append(sorted_signature(incoming, outgoing, float(b6[i])))

    for i in range(20):
        incoming = w9[i]
        outgoing = w11[:, i]
        features["fc1"].append(sorted_signature(incoming, outgoing, float(b9[i])))

    return {name: np.stack(rows, axis=0) for name, rows in features.items()}


def load_hosts(candidate: Path) -> dict[str, list[dict]]:
    dataset = torch.load(candidate, map_location="cpu", weights_only=False)
    if not isinstance(dataset, dict):
        raise TypeError("Expected GHRP dataset.pt root dict")

    result: dict[str, list[dict]] = {split: [] for split in SPLIT_ORDER}
    path_sets: dict[str, set[str]] = {}

    for split_name in SPLIT_ORDER:
        split_obj = dataset.get(split_name)
        if split_obj is None:
            raise RuntimeError("Missing GHRP split: " + split_name)
        paths = list(getattr(split_obj, "paths", []) or [])
        states = list(getattr(split_obj, "data_in", []) or [])
        if len(paths) != len(states):
            raise RuntimeError(
                "{} paths/state_dict mismatch: {} != {}".format(
                    split_name, len(paths), len(states)
                )
            )
        path_sets[split_name] = set(map(str, paths))
        for raw_path, state_dict in zip(paths, states):
            path_text = str(raw_path)
            root_name, dropout, nlin = metadata(path_text)
            if root_name not in SOURCE_ROOTS:
                raise ValueError("Unexpected source root: " + root_name)
            features = extract_layer_features(state_dict)
            result[split_name].append({
                "path": path_text,
                "trial": Path(path_text).name,
                "root": root_name,
                "dropout": dropout,
                "nlin": nlin,
                "features": features,
            })

    for i, left in enumerate(SPLIT_ORDER):
        for right in SPLIT_ORDER[i + 1:]:
            overlap = path_sets[left] & path_sets[right]
            if overlap:
                raise RuntimeError(
                    "Host leakage: {} paths shared by {} and {}".format(
                        len(overlap), left, right
                    )
                )

    del dataset
    return result


def stack_split(records: list[dict], layer: str):
    if not records:
        raise RuntimeError("Empty split for layer " + layer)
    width = records[0]["features"][layer].shape[0]
    feature_dim = records[0]["features"][layer].shape[1]
    for record in records:
        matrix = record["features"][layer]
        if matrix.shape != (width, feature_dim):
            raise RuntimeError("Inconsistent feature geometry in " + layer)
    x = np.concatenate([record["features"][layer] for record in records], axis=0)
    y = np.tile(np.arange(width, dtype=np.int64), len(records))
    return x, y, width


def model_factories(seed: int):
    return {
        "linear_logistic": lambda: make_pipeline(
            StandardScaler(),
            LogisticRegression(
                C=1.0, max_iter=1500, solver="lbfgs",
                class_weight=None, random_state=seed,
            ),
        ),
        "nonlinear_histgb": lambda: HistGradientBoostingClassifier(
            learning_rate=0.08,
            max_iter=100,
            max_leaf_nodes=15,
            l2_regularization=1.0,
            early_stopping=False,
            random_state=seed,
        ),
    }


def topk_accuracy(probabilities: np.ndarray, labels: np.ndarray, k: int) -> float:
    top = np.argsort(probabilities, axis=1)[:, -min(k, probabilities.shape[1]):]
    return float((top == labels[:, None]).any(axis=1).mean())


def host_cluster_bootstrap(
    correct_by_host: np.ndarray, rng: np.random.Generator, repeats: int
) -> tuple[float, float]:
    n_hosts = len(correct_by_host)
    indices = rng.integers(0, n_hosts, size=(repeats, n_hosts))
    means = correct_by_host[indices].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return float(lo), float(hi)


def within_host_label_null(
    predictions: np.ndarray,
    width: int,
    rng: np.random.Generator,
    repeats: int,
    chunk_size: int = 100,
) -> np.ndarray:
    """Permute position labels independently within every held-out host."""
    n_hosts = predictions.shape[0]
    null_scores = np.empty(repeats, dtype=np.float64)
    start = 0
    while start < repeats:
        stop = min(start + chunk_size, repeats)
        random_keys = rng.random((stop - start, n_hosts, width))
        randomized_labels = np.argsort(random_keys, axis=2)
        null_scores[start:stop] = (
            predictions[None, :, :] == randomized_labels
        ).mean(axis=(1, 2))
        start = stop
    return null_scores


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def holm_adjust(p_values: list[float]) -> list[float]:
    m = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.empty(m, dtype=np.float64)
    running = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, (m - rank) * p_values[index])
        running = max(running, value)
        adjusted[index] = running
    return adjusted.tolist()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "wp3_native_order_audit_20261219",
    )
    parser.add_argument("--null-repeats", type=int, default=NULL_REPEATS_DEFAULT)
    parser.add_argument("--bootstrap-repeats", type=int, default=BOOTSTRAP_REPEATS_DEFAULT)
    parser.add_argument("--seed", type=int, default=SEED_DEFAULT)
    args = parser.parse_args()
    if args.null_repeats < 100 or args.bootstrap_repeats < 100:
        parser.error("Use at least 100 null and bootstrap repeats")

    candidate = CANDIDATE.expanduser().resolve()
    if not candidate.is_file():
        raise FileNotFoundError(candidate)
    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=False)

    print("WP3/H1 native neuron order content-prediction audit")
    print("Candidate: {}".format(candidate))
    print("No checkpoint/model detector training; classical position probes only.")
    print("Feature: sorted incoming weights + sorted outgoing weights + bias.")
    print("Splits: GHRP trainset -> fit; valset -> descriptive; testset -> primary.")

    hosts = load_hosts(candidate)
    summary_rows: list[dict] = []
    host_rows: list[dict] = []
    p_values: list[float] = []
    p_row_indices: list[int] = []

    for layer_index, layer in enumerate(LAYERS):
        train_x, train_y, width = stack_split(hosts["trainset"], layer)
        val_x, val_y, val_width = stack_split(hosts["valset"], layer)
        test_x, test_y, test_width = stack_split(hosts["testset"], layer)
        if val_width != width or test_width != width:
            raise RuntimeError("Layer width differs across GHRP splits: " + layer)

        n_train_hosts = len(hosts["trainset"])
        n_val_hosts = len(hosts["valset"])
        n_test_hosts = len(hosts["testset"])
        feature_dim = train_x.shape[1]
        print(
            "\nLAYER {} width={} feature_dim={} hosts train/val/test={}/{}/{}".format(
                layer, width, feature_dim,
                n_train_hosts, n_val_hosts, n_test_hosts
            )
        )

        factories = model_factories(args.seed + layer_index)
        for model_index, (model_name, factory) in enumerate(factories.items()):
            probe = factory()
            probe.fit(train_x, train_y)

            val_prob = probe.predict_proba(val_x)
            val_pred = probe.predict(val_x)
            val_top1 = float((val_pred == val_y).mean())
            val_top3 = topk_accuracy(val_prob, val_y, 3)

            test_prob = probe.predict_proba(test_x)
            test_pred = probe.predict(test_x)
            test_top1 = float((test_pred == test_y).mean())
            test_top3 = topk_accuracy(test_prob, test_y, 3)
            test_pred_matrix = test_pred.reshape(n_test_hosts, width)
            test_correct_by_host = (
                test_pred_matrix == np.arange(width, dtype=np.int64)[None, :]
            ).mean(axis=1)

            rng = np.random.default_rng(
                args.seed + 1000 * (layer_index + 1) + 100 * (model_index + 1)
            )
            ci_low, ci_high = host_cluster_bootstrap(
                test_correct_by_host, rng, args.bootstrap_repeats
            )
            null_scores = within_host_label_null(
                test_pred_matrix, width, rng, args.null_repeats
            )
            p_value = float(
                (1 + np.count_nonzero(null_scores >= test_top1)) /
                (args.null_repeats + 1)
            )
            null_95 = float(np.quantile(null_scores, 0.95))

            row = {
                "layer": layer,
                "width": width,
                "feature_dim": feature_dim,
                "probe": model_name,
                "train_hosts": n_train_hosts,
                "validation_hosts": n_val_hosts,
                "test_hosts": n_test_hosts,
                "chance_top1": 1.0 / width,
                "chance_top3": min(3, width) / width,
                "validation_top1": val_top1,
                "validation_top3": val_top3,
                "test_top1": test_top1,
                "test_top3": test_top3,
                "test_host_bootstrap_ci95_low": ci_low,
                "test_host_bootstrap_ci95_high": ci_high,
                "within_host_null_95": null_95,
                "within_host_null_p": p_value,
                "null_repeats": args.null_repeats,
                "bootstrap_repeats": args.bootstrap_repeats,
            }
            p_row_indices.append(len(summary_rows))
            p_values.append(p_value)
            summary_rows.append(row)

            test_records = hosts["testset"]
            for host_index, record in enumerate(test_records):
                host_rows.append({
                    "layer": layer,
                    "probe": model_name,
                    "trial": record["trial"],
                    "root": record["root"],
                    "dropout": record["dropout"],
                    "nlin": record["nlin"],
                    "host_accuracy": float(test_correct_by_host[host_index]),
                })

            print(
                "  {}: validation={:.4f}; test={:.4f}; chance={:.4f}; "
                "host-bootstrap95=[{:.4f},{:.4f}]; null95={:.4f}; p={:.5g}".format(
                    model_name, val_top1, test_top1, 1.0 / width,
                    ci_low, ci_high, null_95, p_value
                )
            )
            del probe, val_prob, val_pred, test_prob, test_pred

    adjusted = holm_adjust(p_values)
    for row_index, p_adj in zip(p_row_indices, adjusted):
        summary_rows[row_index]["within_host_null_p_holm_8tests"] = p_adj

    metrics_path = out_dir / "wp3_probe_metrics.csv"
    host_path = out_dir / "wp3_test_host_metrics.csv"
    metric_fields = [
        "layer", "width", "feature_dim", "probe", "train_hosts",
        "validation_hosts", "test_hosts", "chance_top1", "chance_top3",
        "validation_top1", "validation_top3", "test_top1", "test_top3",
        "test_host_bootstrap_ci95_low", "test_host_bootstrap_ci95_high",
        "within_host_null_95", "within_host_null_p",
        "within_host_null_p_holm_8tests", "null_repeats", "bootstrap_repeats",
    ]
    host_fields = [
        "layer", "probe", "trial", "root", "dropout", "nlin", "host_accuracy"
    ]
    write_csv(metrics_path, summary_rows, metric_fields)
    write_csv(host_path, host_rows, host_fields)

    manifest = {
        "run_id": "WP3-H1-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "complete",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "candidate_dataset": str(candidate),
        "candidate_dataset_sha256": sha256_file(candidate),
        "weights_cache": str(ROOT / "stl10" / "weights.npy"),
        "weights_cache_sha256": (
            sha256_file(ROOT / "stl10" / "weights.npy")
            if (ROOT / "stl10" / "weights.npy").is_file() else None
        ),
        "torch_version": torch.__version__,
        "numpy_version": np.__version__,
        "seed": args.seed,
        "null_repeats": args.null_repeats,
        "bootstrap_repeats": args.bootstrap_repeats,
        "splits": {
            name: len(hosts[name]) for name in SPLIT_ORDER
        },
        "host_split_semantics": (
            "Uses the existing GHRP trial-level train/validation/test splits; "
            "the script checks path disjointness and never splits neurons from "
            "one host across model-fitting and evaluation."
        ),
        "layers": list(LAYERS),
        "feature_definition": (
            "For each neuron/channel: sorted incoming weight values, sorted "
            "outgoing consumer weight values, and its bias. No native position "
            "or host identity is included in the features."
        ),
        "probes": ["linear_logistic", "nonlinear_histgb"],
        "primary_metric": "test_top1_position_accuracy",
        "chance_levels": {
            layer: 1.0 / width
            for layer, width in zip(LAYERS, (8, 6, 4, 20))
        },
        "null": (
            "For each held-out checkpoint independently, randomly permute "
            "the native-position labels across its neurons; compare observed "
            "test top-1 accuracy to this within-host label-permutation null."
        ),
        "multiple_testing": "Holm correction over eight layer x probe tests.",
        "outputs": {
            "metrics_csv": str(metrics_path),
            "metrics_sha256": sha256_file(metrics_path),
            "host_metrics_csv": str(host_path),
            "host_metrics_sha256": sha256_file(host_path),
        },
        "scope_note": (
            "A positive result supports cross-host predictability of native "
            "position from the chosen content signature. A null result does "
            "not prove all possible content-position dependencies absent; "
            "the signature is deliberately invariant to reordering of "
            "neighbouring hidden axes. The D1 population remains a local "
            "candidate reconstruction, not author-confirmed journal D1."
        ),
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nSUMMARY")
    print("Rows in probe metrics: {}".format(len(summary_rows)))
    print("Metrics CSV: {}".format(metrics_path))
    print("Host metrics CSV: {}".format(host_path))
    print("Manifest: {}".format(manifest_path))
    print("Metrics SHA256: {}".format(manifest["outputs"]["metrics_sha256"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
