#!/usr/bin/env python3
"""WP4A: audit a public content-only canonicalizer on the full D1 cohort.

The canonicalizer reuses the WP3 content signature (sorted incoming weights,
sorted consumer outgoing weights, bias). It must produce a unique order for
every hidden unit and the exact same canonical state_dict after arbitrary
function-preserving hidden permutations.

This is a read-only preflight: no payloads are encoded, no variants are saved,
no detector is trained, and no checkpoint is modified on disk.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import torch

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    ROOT,
    SPLITS,
    SOURCE_ROOTS,
    exact_state_dict_bytes_equal,
    float32_multiset_sha256,
    inverse_permutations,
    make_permutations,
    metadata,
    permute_state_dict,
    schema_signature,
)
from audit_d1_native_order_content_prediction import (
    extract_layer_features,
    LAYERS,
    SPLIT_ORDER,
)

WIDTHS = {"conv1": 8, "conv2": 6, "conv3": 4, "fc1": 20}
GROUP_ORDER = math.prod(math.factorial(WIDTHS[name]) for name in LAYERS)
PAYLOAD_BITS = (16, 32, 64, 90)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def state_dict_sha256(state_dict: dict[str, torch.Tensor]) -> str:
    """Hash keys, tensor schemas, and exact tensor bytes in stable key order."""
    digest = hashlib.sha256()
    for key in sorted(state_dict):
        value = state_dict[key]
        if not torch.is_tensor(value):
            raise TypeError("Non-tensor state_dict entry: " + str(key))
        tensor = value.detach().cpu().contiguous()
        digest.update(key.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(tensor.dtype).encode("ascii"))
        digest.update(b"\0")
        digest.update(json.dumps(list(tensor.shape)).encode("ascii"))
        digest.update(b"\0")
        digest.update(tensor.numpy().tobytes())
        digest.update(b"\0")
    return digest.hexdigest()


def project_head() -> str | None:
    project_root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def stable_seed(path_text: str, split_name: str, seed_index: int, base_seed: int) -> int:
    material = "{}|{}|{}|{}".format(
        base_seed, split_name, path_text, seed_index
    ).encode("utf-8")
    return int(hashlib.sha256(material).hexdigest()[:8], 16) & 0x7FFFFFFF


def canonical_orders(state_dict: dict[str, torch.Tensor]):
    """Return unique lexicographic content orders and exact-signature tie counts."""
    features = extract_layer_features(state_dict)
    orders: dict[str, torch.Tensor] = {}
    ties: dict[str, int] = {}

    for layer in LAYERS:
        matrix = np.asarray(features[layer], dtype=np.float32)
        if matrix.shape[0] != WIDTHS[layer]:
            raise RuntimeError(
                "{}: unexpected feature row count {}".format(layer, matrix.shape[0])
            )
        if not np.isfinite(matrix).all():
            raise ValueError(layer + ": non-finite content signature")

        # The tuple is exactly the WP3 signature: sorted incoming values,
        # sorted consumer-outgoing values, then bias. No native index is used.
        keys = [tuple(float(v) for v in row.tolist()) for row in matrix]
        order = sorted(range(len(keys)), key=lambda index: keys[index])
        tie_count = sum(
            1 for position in range(1, len(order))
            if keys[order[position]] == keys[order[position - 1]]
        )
        ties[layer] = tie_count
        orders[layer] = torch.tensor(order, dtype=torch.long)

    return orders, ties


def orders_equal(left: dict[str, torch.Tensor],
                 right: dict[str, torch.Tensor]) -> bool:
    return all(torch.equal(left[name], right[name]) for name in LAYERS)


def load_hosts(candidate: Path) -> list[dict[str, Any]]:
    dataset = torch.load(candidate, map_location="cpu", weights_only=False)
    if not isinstance(dataset, dict):
        raise TypeError("Expected GHRP dataset.pt root dict")

    hosts: list[dict[str, Any]] = []
    path_sets: dict[str, set[str]] = {}

    for split_name in SPLIT_ORDER:
        split_obj = dataset.get(split_name)
        if split_obj is None:
            raise RuntimeError("Missing GHRP split: " + split_name)
        paths = list(getattr(split_obj, "paths", []) or [])
        states = list(getattr(split_obj, "data_in", []) or [])
        if len(paths) != len(states):
            raise RuntimeError(
                "{} path/state mismatch: {} != {}".format(
                    split_name, len(paths), len(states)
                )
            )
        path_sets[split_name] = set(map(str, paths))
        for raw_path, state in zip(paths, states):
            path_text = str(raw_path)
            root_name, dropout, nlin = metadata(path_text)
            if root_name not in SOURCE_ROOTS:
                raise ValueError("Unexpected source root: " + root_name)
            hosts.append({
                "split": split_name,
                "root": root_name,
                "dropout": dropout,
                "nlin": nlin,
                "path": path_text,
                "state": state,
            })

    for index, left in enumerate(SPLIT_ORDER):
        for right in SPLIT_ORDER[index + 1:]:
            overlap = path_sets[left] & path_sets[right]
            if overlap:
                raise RuntimeError(
                    "Host leakage: {} shared paths between {} and {}".format(
                        len(overlap), left, right
                    )
                )

    del dataset
    return hosts


def run_host_check(host: dict[str, Any], permutations_per_host: int,
                   base_seed: int) -> dict[str, Any]:
    state = host["state"]
    row: dict[str, Any] = {
        "host_id": hashlib.sha256(host["path"].encode("utf-8")).hexdigest()[:16],
        "trial": Path(host["path"]).name,
        "split": host["split"],
        "root": host["root"],
        "dropout": host["dropout"],
        "nlin": host["nlin"],
        "state_dict_sha256": state_dict_sha256(state),
        "canonical_state_sha256": "",
        "ties_total": 0,
        "ties_conv1": 0,
        "ties_conv2": 0,
        "ties_conv3": 0,
        "ties_fc1": 0,
        "native_roundtrip_byte_exact": False,
        "canonical_form_identity": False,
        "random_permutation_checks": 0,
        "inverse_mapping_matches": 0,
        "canonical_state_matches": 0,
        "bitpattern_multiset_matches": 0,
        "schema_matches": 0,
        "failures": 0,
        "pass": False,
        "error": "",
    }

    native_order, native_ties = canonical_orders(state)
    for layer in LAYERS:
        row["ties_" + layer] = int(native_ties[layer])
    row["ties_total"] = int(sum(native_ties.values()))

    if row["ties_total"] != 0:
        row["error"] = "non-unique content signature; host excluded from canonicalizer"
        return row

    canonical = permute_state_dict(state, native_order)
    row["canonical_state_sha256"] = state_dict_sha256(canonical)

    restored = permute_state_dict(
        canonical, inverse_permutations(native_order)
    )
    row["native_roundtrip_byte_exact"] = exact_state_dict_bytes_equal(
        state, restored
    )

    canonical_order, canonical_ties = canonical_orders(canonical)
    identity = {
        name: torch.arange(WIDTHS[name], dtype=torch.long)
        for name in LAYERS
    }
    row["canonical_form_identity"] = (
        sum(canonical_ties.values()) == 0
        and orders_equal(canonical_order, identity)
    )

    original_schema = schema_signature(state)
    original_multiset = float32_multiset_sha256(state)
    failures = 0

    for seed_index in range(permutations_per_host):
        seed = stable_seed(
            host["path"], host["split"], seed_index, base_seed
        )
        chosen = make_permutations(seed)
        transformed = permute_state_dict(canonical, chosen)
        observed_order, observed_ties = canonical_orders(transformed)
        expected_order = inverse_permutations(chosen)

        mapping_ok = (
            sum(observed_ties.values()) == 0
            and orders_equal(observed_order, expected_order)
        )
        recovered = permute_state_dict(transformed, observed_order)
        canonical_ok = exact_state_dict_bytes_equal(canonical, recovered)
        multiset_ok = (
            float32_multiset_sha256(transformed) == original_multiset
        )
        schema_ok = schema_signature(transformed) == original_schema

        row["random_permutation_checks"] += 1
        row["inverse_mapping_matches"] += int(mapping_ok)
        row["canonical_state_matches"] += int(canonical_ok)
        row["bitpattern_multiset_matches"] += int(multiset_ok)
        row["schema_matches"] += int(schema_ok)

        if not (mapping_ok and canonical_ok and multiset_ok and schema_ok):
            failures += 1

    row["failures"] = failures
    row["pass"] = bool(
        row["native_roundtrip_byte_exact"]
        and row["canonical_form_identity"]
        and row["random_permutation_checks"] == permutations_per_host
        and row["inverse_mapping_matches"] == permutations_per_host
        and row["canonical_state_matches"] == permutations_per_host
        and row["bitpattern_multiset_matches"] == permutations_per_host
        and row["schema_matches"] == permutations_per_host
        and failures == 0
    )
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "wp4_canonicalizer_preflight_20261219",
    )
    parser.add_argument("--permutations-per-host", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261220)
    args = parser.parse_args()

    if args.permutations_per_host < 1:
        parser.error("--permutations-per-host must be positive")

    candidate = CANDIDATE.expanduser().resolve()
    if not candidate.is_file():
        raise FileNotFoundError(candidate)
    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=False)

    print("WP4A public content-only canonicalizer equivariance audit")
    print("Candidate: {}".format(candidate))
    print("No payload encoding, detector training, or checkpoint writes.")
    print("Canonical signature: sorted incoming + sorted consumer outgoing + bias.")
    print("Group: S8 x S6 x S4 x S20; order={}".format(GROUP_ORDER))
    print("Hosts: full GHRP D1 candidate cohort; permutations per host={}".format(
        args.permutations_per_host
    ))

    hosts = load_hosts(candidate)
    rows: list[dict[str, Any]] = []
    progress_step = max(1, len(hosts) // 10)
    for index, host in enumerate(hosts, start=1):
        try:
            row = run_host_check(
                host, args.permutations_per_host, args.seed
            )
        except Exception as exc:
            row = {
                "host_id": hashlib.sha256(host["path"].encode("utf-8")).hexdigest()[:16],
                "trial": Path(host["path"]).name,
                "split": host["split"],
                "root": host["root"],
                "dropout": host["dropout"],
                "nlin": host["nlin"],
                "state_dict_sha256": "",
                "canonical_state_sha256": "",
                "ties_total": 0,
                "ties_conv1": 0,
                "ties_conv2": 0,
                "ties_conv3": 0,
                "ties_fc1": 0,
                "native_roundtrip_byte_exact": False,
                "canonical_form_identity": False,
                "random_permutation_checks": 0,
                "inverse_mapping_matches": 0,
                "canonical_state_matches": 0,
                "bitpattern_multiset_matches": 0,
                "schema_matches": 0,
                "failures": 1,
                "pass": False,
                "error": "{}: {}".format(type(exc).__name__, exc),
            }
        rows.append(row)
        if index % progress_step == 0 or index == len(hosts):
            print("  processed {}/{} hosts".format(index, len(hosts)))

    fields = [
        "host_id", "trial", "split", "root", "dropout", "nlin",
        "state_dict_sha256", "canonical_state_sha256", "ties_total",
        "ties_conv1", "ties_conv2", "ties_conv3", "ties_fc1",
        "native_roundtrip_byte_exact", "canonical_form_identity",
        "random_permutation_checks", "inverse_mapping_matches",
        "canonical_state_matches", "bitpattern_multiset_matches",
        "schema_matches", "failures", "pass", "error",
    ]
    host_csv = out_dir / "wp4_canonicalizer_host_checks.csv"
    with host_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    total_hosts = len(rows)
    passing_hosts = sum(bool(row["pass"]) for row in rows)
    tie_hosts = sum(int(row["ties_total"]) > 0 for row in rows)
    total_ties = sum(int(row["ties_total"]) for row in rows)
    total_checks = sum(int(row["random_permutation_checks"]) for row in rows)
    total_failures = sum(int(row["failures"]) for row in rows)
    split_counts = Counter(row["split"] for row in rows)
    root_counts = Counter(row["root"] for row in rows)

    q_values = {
        str(bits): (2 ** bits) / GROUP_ORDER
        for bits in PAYLOAD_BITS
    }
    manifest = {
        "run_id": "WP4A-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "PASS" if passing_hosts == total_hosts and total_failures == 0
                  and tie_hosts == 0 else "FAIL",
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
        "permutations_per_host": args.permutations_per_host,
        "host_counts": {
            "total": total_hosts,
            "passed": passing_hosts,
            "ties": tie_hosts,
            "split": dict(split_counts),
            "root": dict(root_counts),
        },
        "equivariance_checks": {
            "expected": total_hosts * args.permutations_per_host,
            "completed": total_checks,
            "failures": total_failures,
        },
        "canonicalizer": {
            "definition": (
                "For each hidden unit, concatenate the WP3 sorted incoming "
                "weight values, sorted consumer outgoing weight values, and "
                "bias; lexicographically sort the unit signatures. No native "
                "index, host ID, or path is used as a tie-break."
            ),
            "layers": list(LAYERS),
            "widths": WIDTHS,
            "tie_policy": "Any duplicate signature blocks the host; no index-based tie-break.",
            "equivariance_target": (
                "Canonicalize(permute(canonical_state, p)) must equal "
                "canonical_state byte-for-byte, with recovered order inverse(p)."
            ),
        },
        "permutation_group": {
            "factors": {"conv1": 8, "conv2": 6, "conv3": 4, "fc1": 20},
            "order": GROUP_ORDER,
            "log2_order": math.log2(GROUP_ORDER),
            "max_integer_payload_bits": math.floor(math.log2(GROUP_ORDER)),
            "payload_bits": list(PAYLOAD_BITS),
            "support_fraction_q": q_values,
        },
        "outputs": {
            "host_csv": str(host_csv),
            "host_csv_sha256": sha256_file(host_csv),
        },
        "scope": (
            "Canonicalizer preflight only. No benign/stego examples are "
            "generated. A PASS is a gate for the later host-matched WP4 "
            "benchmark, not a steganalysis result."
        ),
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nSUMMARY")
    print("hosts={}; passed={}; tie_hosts={}; total_ties={}".format(
        total_hosts, passing_hosts, tie_hosts, total_ties
    ))
    print("equivariance_checks={}; expected={}; failures={}".format(
        total_checks, total_hosts * args.permutations_per_host, total_failures
    ))
    print("CANONICALIZER_PREFLIGHT={}".format(manifest["status"]))
    print("HOST_CSV {}".format(host_csv))
    print("MANIFEST {}".format(manifest_path))
    print("HOST_CSV_SHA256 {}".format(manifest["outputs"]["host_csv_sha256"]))

    return 0 if manifest["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
