#!/usr/bin/env python3
"""Expanded D1 CNN permutation validation: 12 hosts x 5 seeds x 5 transforms.

Loads only the trusted, preprocessed GHRP stl10/dataset.pt candidate.
Hosts are selected from both source roots and all three GHRP splits, with
one dropout=0 and one dropout=0.5 record per (root, split).

No model training, no raw-checkpoint loading, no dataset download, and no
checkpoint writing. Inputs are deterministic synthetic tensors in eval mode.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    DEVICE,
    ROOT,
    SOURCE_ROOTS,
    SPLITS,
    ATOL,
    RTOL,
    exact_state_dict_bytes_equal,
    float32_multiset_sha256,
    inverse_permutations,
    make_case_permutations,
    make_permutations,
    metadata,
    permute_state_dict,
    schema_signature,
)



class ExpandedCheckpointCNN(nn.Module):
    """CNN matching D1 state_dict keys, with every upstream GHRP activation."""

    def __init__(self, nlin: str):
        super().__init__()
        activations = {
            "relu": nn.ReLU,
            "tanh": nn.Tanh,
            "gelu": nn.GELU,
            "sigmoid": nn.Sigmoid,
            "leakyrelu": nn.LeakyReLU,
            "silu": nn.SiLU,
        }
        if nlin not in activations:
            raise ValueError(f"Unsupported GHRP activation in trial path: {nlin}")
        self.module_list = nn.ModuleList([
            nn.Conv2d(3, 8, kernel_size=5),
            nn.MaxPool2d(2, 2),
            activations[nlin](),
            nn.Conv2d(8, 6, kernel_size=5),
            nn.MaxPool2d(2, 2),
            activations[nlin](),
            nn.Conv2d(6, 4, kernel_size=2),
            activations[nlin](),
            nn.Flatten(),
            nn.Linear(3 * 3 * 4, 20),
            activations[nlin](),
            nn.Linear(20, 10),
        ])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for layer in self.module_list:
            x = layer(x)
        return x


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def project_head() -> str | None:
    root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def collect_hosts(dataset: dict) -> list[dict]:
    selected: list[dict] = []
    for split_name in SPLITS:
        split_obj = dataset.get(split_name)
        if split_obj is None:
            raise RuntimeError(f"Missing GHRP split: {split_name}")
        paths = list(getattr(split_obj, "paths", []) or [])
        states = list(getattr(split_obj, "data_in", []) or [])
        if len(paths) != len(states):
            raise RuntimeError(
                f"{split_name}: paths/state_dict mismatch {len(paths)} != {len(states)}"
            )

        grouped: dict[tuple[str, str], list[tuple[str, str, dict]]] = {}
        for raw_path, state_dict in zip(paths, states):
            path_text = str(raw_path)
            root_name, dropout, nlin = metadata(path_text)
            grouped.setdefault((root_name, dropout), []).append(
                (path_text, nlin, state_dict)
            )

        for root_name in SOURCE_ROOTS:
            for dropout in ("0", "0.5"):
                candidates = sorted(grouped.get((root_name, dropout), []),
                                    key=lambda item: item[0])
                if not candidates:
                    raise RuntimeError(
                        f"No host in split={split_name}, root={root_name}, dropout={dropout}"
                    )
                path_text, nlin, state_dict = candidates[0]
                selected.append({
                    "split": split_name,
                    "root": root_name,
                    "dropout": dropout,
                    "nlin": nlin,
                    "path": path_text,
                    "state_dict": state_dict,
                })

    unique_paths = {row["path"] for row in selected}
    if len(selected) != 12 or len(unique_paths) != 12:
        raise RuntimeError(
            f"Expected 12 unique hosts (2 roots x 3 splits x 2 dropout), "
            f"got {len(selected)} rows and {len(unique_paths)} unique paths"
        )
    return selected


def stable_seed(path_text: str, split_name: str, seed_index: int) -> int:
    payload = f"{split_name}|{path_text}|{seed_index}".encode("utf-8")
    return int(hashlib.sha256(payload).hexdigest()[:8], 16) & 0x7FFFFFFF


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "d1_permutation_expanded_validation_20261219",
    )
    parser.add_argument("--num-seeds", type=int, default=5)
    args = parser.parse_args()

    if args.num_seeds < 1:
        parser.error("--num-seeds must be positive")
    if not CANDIDATE.is_file():
        raise FileNotFoundError(CANDIDATE)

    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=False)

    print("D1 expanded function-preserving permutation validation")
    print(f"CANDIDATE {CANDIDATE}")
    print(f"DEVICE {DEVICE}; ATOL={ATOL}; RTOL={RTOL}")
    print("12 hosts = 2 roots x 3 GHRP splits x 2 dropout strata")
    print(f"Permutation seeds per host: {args.num_seeds}")
    print("5 transformations per seed; synthetic inputs; eval mode; no training.")

    dataset = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(dataset, dict):
        raise TypeError(f"Expected dict root, got {type(dataset).__name__}")
    hosts = collect_hosts(dataset)

    x_generator = torch.Generator(device="cpu")
    x_generator.manual_seed(20261219)
    x = torch.randn((8, 3, 28, 28), generator=x_generator, device=DEVICE)
    x_sha256 = hashlib.sha256(x.contiguous().numpy().tobytes()).hexdigest()

    csv_path = out_dir / "permutation_checks.csv"
    fieldnames = [
        "split", "root", "dropout", "nlin", "trial", "seed_index",
        "permutation_seed", "case", "max_abs_error", "logits_allclose",
        "classes_identical", "schema_unchanged", "bitpattern_multiset_unchanged",
        "inverse_roundtrip_byte_exact", "pass",
    ]
    total_checks = 0
    failed_checks = 0
    failures: list[dict] = []
    per_host_counts = Counter()

    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()

        for host_index, host in enumerate(hosts, start=1):
            state = host["state_dict"]
            model = ExpandedCheckpointCNN(nlin=host["nlin"]).to(DEVICE).eval()
            model.load_state_dict(state, strict=True)
            original_schema = schema_signature(state)
            original_multiset = float32_multiset_sha256(state)

            print(
                f"\nHOST {host_index}/12 split={host['split']} "
                f"root={host['root']} dropout={host['dropout']} nlin={host['nlin']}"
            )
            print(f"  trial={Path(host['path']).name}")

            for seed_index in range(args.num_seeds):
                perm_seed = stable_seed(host["path"], host["split"], seed_index)
                all_perms = make_permutations(perm_seed)
                cases = make_case_permutations(all_perms)

                for case_name, case_perms in cases.items():
                    transformed = permute_state_dict(state, case_perms)
                    schema_ok = schema_signature(transformed) == original_schema
                    multiset_ok = (
                        float32_multiset_sha256(transformed) == original_multiset
                    )
                    inverse_state = permute_state_dict(
                        transformed, inverse_permutations(case_perms)
                    )
                    inverse_ok = exact_state_dict_bytes_equal(inverse_state, state)

                    model.load_state_dict(state, strict=True)
                    model.eval()
                    with torch.inference_mode():
                        baseline = model(x).clone()
                    model.load_state_dict(transformed, strict=True)
                    model.eval()
                    with torch.inference_mode():
                        changed = model(x).clone()

                    diff = (baseline - changed).abs()
                    max_abs = float(diff.max().item())
                    logits_ok = bool(torch.allclose(
                        baseline, changed, atol=ATOL, rtol=RTOL
                    ))
                    classes_ok = bool(torch.equal(
                        baseline.argmax(dim=1), changed.argmax(dim=1)
                    ))
                    passed = all((
                        schema_ok, multiset_ok, inverse_ok, logits_ok, classes_ok
                    ))

                    row = {
                        "split": host["split"],
                        "root": host["root"],
                        "dropout": host["dropout"],
                        "nlin": host["nlin"],
                        "trial": Path(host["path"]).name,
                        "seed_index": seed_index,
                        "permutation_seed": perm_seed,
                        "case": case_name,
                        "max_abs_error": f"{max_abs:.9g}",
                        "logits_allclose": logits_ok,
                        "classes_identical": classes_ok,
                        "schema_unchanged": schema_ok,
                        "bitpattern_multiset_unchanged": multiset_ok,
                        "inverse_roundtrip_byte_exact": inverse_ok,
                        "pass": passed,
                    }
                    writer.writerow(row)
                    total_checks += 1
                    per_host_counts[host_index] += 1
                    if not passed:
                        failed_checks += 1
                        failures.append(row)
                    print(
                        f"  seed={seed_index} case={case_name} "
                        f"max_abs={max_abs:.8g} pass={passed}"
                    )

            del model

    expected_checks = len(hosts) * args.num_seeds * 5
    status = "PASS" if total_checks == expected_checks and failed_checks == 0 else "FAIL"
    manifest = {
        "run_id": "D1-PERMUTATION-EXPANDED-" +
                  datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": status,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "dataset_path": str(CANDIDATE),
        "dataset_sha256": sha256_file(CANDIDATE),
        "dataset_weights_cache_path": str(ROOT / "stl10" / "weights.npy"),
        "dataset_weights_cache_sha256": (
            sha256_file(ROOT / "stl10" / "weights.npy")
            if (ROOT / "stl10" / "weights.npy").is_file() else None
        ),
        "torch_version": torch.__version__,
        "device": "cpu",
        "input_shape": [8, 3, 28, 28],
        "synthetic_input_sha256": x_sha256,
        "atol": ATOL,
        "rtol": RTOL,
        "host_design": "one host for each root x GHRP split x dropout stratum",
        "hosts": [
            {
                "split": h["split"], "root": h["root"],
                "dropout": h["dropout"], "nlin": h["nlin"],
                "trial": Path(h["path"]).name,
            } for h in hosts
        ],
        "permutation_seeds_per_host": args.num_seeds,
        "transforms": ["all_hidden", "conv1_only", "conv2_only",
                       "conv3_only", "fc1_only"],
        "expected_checks": expected_checks,
        "completed_checks": total_checks,
        "failed_checks": failed_checks,
        "failures": failures,
        "output_csv": str(csv_path),
        "output_csv_sha256": sha256_file(csv_path),
        "scope_note": (
            "Implementation validation for the stored D1 small-CNN state_dict "
            "geometry only; not a detection experiment and not validation of "
            "MLP/ResNet architectures or of the author-confirmed journal D1."
        ),
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nSUMMARY")
    print(f"hosts={len(hosts)}; checks={total_checks}; expected={expected_checks}")
    print(f"failures={failed_checks}; FUNCTION_PRESERVING_EXPANDED_TEST={status}")
    print(f"CSV {csv_path}")
    print(f"MANIFEST {manifest_path}")
    print(f"CSV_SHA256 {manifest['output_csv_sha256']}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
