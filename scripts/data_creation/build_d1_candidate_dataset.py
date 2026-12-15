#!/usr/bin/env python3
"""Build a journal-era D1 candidate dataset using the pinned GHRP loader.

This is an explicitly labeled reconstruction, not an author-confirmed copy of
the unpublished original stl10/dataset.pt builder.

Protocol candidate:
  roots: hyp_fix, then hyp_rand
  layers: [(0,conv2d),(3,conv2d),(6,conv2d),(9,fc),(11,fc)]
  epochs: [50]
  use_bias: True
  weight_threshold: 5
  trial split: 70/15/15 after one global GHRP seed-42 shuffle

The root split manifest must come from audit_d1_global_root_split.py run on the
same WSL filesystem. The builder calls the vendored GHRP ModelDatasetBase; it
does not copy or modify upstream implementation code.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import types
from pathlib import Path
from typing import Any

EXPECTED_CANDIDATE = "candidate_hyp_fix_plus_hyp_rand"
EXPECTED_EPOCH50_TOTAL = 4693
LAYER_LIST = [
    (0, "conv2d"),
    (3, "conv2d"),
    (6, "conv2d"),
    (9, "fc"),
    (11, "fc"),
]
# Public GHRP ModelDatasetBase accepts "train", "val", and "test".
# Keep "validation" as the descriptive project/manifest key, but translate
# it to GHRP's exact selector "val" at the call boundary.
SPLIT_MAP = {
    "train": ("trainset", "train"),
    "validation": ("valset", "val"),
    "test": ("testset", "test"),
}


def sha256_lines(values: list[str]) -> str:
    return hashlib.sha256("\n".join(values).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_split_manifest(
    manifest_path: Path,
    hyp_fix_root: Path,
    hyp_rand_root: Path,
) -> dict[str, list[str]]:
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    if doc.get("candidate") != EXPECTED_CANDIDATE:
        raise ValueError(
            f"Expected candidate {EXPECTED_CANDIDATE!r}, got {doc.get('candidate')!r}"
        )
    protocol = doc.get("source_protocol", {})
    if protocol.get("root_order") != ["hyp_fix", "hyp_rand"]:
        raise ValueError("Split manifest root order is not [hyp_fix, hyp_rand].")
    if protocol.get("split") != [0.7, 0.15, 0.15]:
        raise ValueError("Split manifest does not declare the 70/15/15 split.")
    root_rows = {row["label"]: Path(row["root"]).resolve() for row in doc["roots"]}
    if root_rows.get("hyp_fix") != hyp_fix_root.resolve():
        raise ValueError("hyp_fix root does not match the recorded split manifest.")
    if root_rows.get("hyp_rand") != hyp_rand_root.resolve():
        raise ValueError("hyp_rand root does not match the recorded split manifest.")

    result = {
        split: [str(Path(p).resolve()) for p in doc["splits"][split]["paths"]]
        for split in SPLIT_MAP
    }
    all_paths = [path for paths in result.values() for path in paths]
    if len(all_paths) != len(set(all_paths)):
        raise ValueError("Split manifest contains duplicate paths or cross-split overlap.")
    return result


def ensure_ordered_subsequence(got: list[str], expected: list[str], split: str) -> None:
    """Verify GHRP's filtered paths retain their original shuffled path order."""
    cursor = 0
    for value in got:
        try:
            cursor = expected.index(value, cursor) + 1
        except ValueError as exc:
            raise RuntimeError(
                f"{split}: retained path is missing or out of order in the split manifest: {value}"
            ) from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hyp-fix-root", required=True, type=Path)
    parser.add_argument("--hyp-rand-root", required=True, type=Path)
    parser.add_argument("--split-manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--num-threads", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    hyp_fix = args.hyp_fix_root.expanduser().resolve()
    hyp_rand = args.hyp_rand_root.expanduser().resolve()
    split_manifest = args.split_manifest.expanduser().resolve()
    output = args.output.expanduser().resolve()
    manifest_output = output.with_suffix(".manifest.json")

    if not hyp_fix.is_dir() or not hyp_rand.is_dir():
        raise FileNotFoundError("One or both raw GHRP roots do not exist.")
    if not split_manifest.is_file():
        raise FileNotFoundError(f"Split manifest not found: {split_manifest}")
    if output.exists() and not args.force:
        raise FileExistsError(
            f"Refusing to overwrite {output}; move it or pass --force explicitly."
        )
    if args.num_threads < 1:
        raise ValueError("--num-threads must be at least 1.")

    expected_paths = read_split_manifest(split_manifest, hyp_fix, hyp_rand)

    # These imports must resolve to the pinned Model X-Ray / GHRP checkout.
    try:
        import torch
        import ray
        from checkpoints_to_datasets.dataset_base import ModelDatasetBase
    except Exception as exc:
        raise RuntimeError(
            "Cannot import the legacy GHRP pickle namespace. Activate the "
            "modelxray-cpu environment and set GHRP_LEGACY_ROOT on PYTHONPATH."
        ) from exc

    # Compatibility bridge for legacy GHRP source: the pinned code checks
    # torch._six.string_classes, removed from modern PyTorch releases.
    # GHRP receives pathlib.Path roots here; on this Python 3 environment the
    # legacy string class tuple is simply (str,). This patch is process-local
    # and does not modify the pinned upstream checkout.
    if not hasattr(torch, "_six"):
        torch._six = types.SimpleNamespace(string_classes=(str,))
        print(
            "[compat] Added process-local torch._six.string_classes=(str,) "
            "for the legacy GHRP loader.",
            flush=True,
        )

    torch.set_num_threads(args.num_threads)
    dataset: dict[str, Any] = {}
    split_summary: dict[str, Any] = {}

    for split_name, (object_key, ghrp_split_name) in SPLIT_MAP.items():
        print(f"\n=== Building {split_name} ===", flush=True)
        try:
            obj = ModelDatasetBase(
                root=[hyp_fix, hyp_rand],
                layer_lst=LAYER_LIST,
                epoch_lst=[50],
                mode="checkpoint",
                task="reconstruction",
                use_bias=True,
                train_val_test=ghrp_split_name,
                ds_split=[0.7, 0.15, 0.15],
                max_samples=None,
                weight_threshold=5,
                filter_function=None,
                property_keys=None,
                num_threads=args.num_threads,
                shuffle_path=True,
                verbosity=0,
            )
        except Exception:
            if ray.is_initialized():
                ray.shutdown()
            raise

        got_paths = [str(Path(p).resolve()) for p in obj.paths]
        got_epochs = [int(e) for e in obj.epochs]
        expected = expected_paths[split_name]
        ensure_ordered_subsequence(got_paths, expected, split_name)

        if len(got_paths) != len(set(got_paths)):
            raise RuntimeError(f"{split_name}: duplicate retained trial paths found.")
        if any(epoch != 50 for epoch in got_epochs):
            raise RuntimeError(f"{split_name}: dataset contains an epoch other than 50.")
        if len(got_paths) != len(got_epochs):
            raise RuntimeError(f"{split_name}: path/epoch cardinalities differ.")

        dataset[object_key] = obj
        split_summary[split_name] = {
            "raw_trial_paths_in_split": len(expected),
            "retained_epoch50_checkpoints": len(got_paths),
            "retained_paths_sha256": sha256_lines(got_paths),
            "retained_path_order_matches_global_manifest": True,
            "epoch_ids": sorted(set(got_epochs)),
        }
        print(
            f"{split_name}: {len(got_paths)} retained epoch-50 checkpoints "
            f"out of {len(expected)} trial paths",
            flush=True,
        )

        # The GHRP constructor normally shuts Ray down on successful completion.
        if ray.is_initialized():
            ray.shutdown()

    total = sum(v["retained_epoch50_checkpoints"] for v in split_summary.values())
    print(f"\nTotal retained epoch-50 checkpoints: {total}")
    if total != EXPECTED_EPOCH50_TOTAL:
        raise RuntimeError(
            f"Expected {EXPECTED_EPOCH50_TOTAL} retained epoch-50 checkpoints "
            f"from the per-root metadata audits, got {total}. No output saved."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    if temporary.exists():
        temporary.unlink()
    torch.save(dataset, temporary)
    os.replace(temporary, output)

    file_hash = sha256_file(output)
    result_manifest = {
        "schema_version": 1,
        "artifact_type": "journal_era_d1_candidate_ghrp_dataset",
        "status": "candidate_reconstruction_not_author_confirmed_exact",
        "upstream_model_xray_commit": "a880e332f556fc71faf8d3753931005d5d019339",
        "python": platform.python_version(),
        "torch": torch.__version__,
        "roots_in_order": [str(hyp_fix), str(hyp_rand)],
        "split_manifest": str(split_manifest),
        "split_manifest_candidate": EXPECTED_CANDIDATE,
        "protocol": {
            "layer_lst": LAYER_LIST,
            "epoch_lst": [50],
            "mode": "checkpoint",
            "task": "reconstruction",
            "use_bias": True,
            "weight_threshold": 5,
            "ds_split": [0.7, 0.15, 0.15],
            "shuffle_path": True,
            "shuffle_seed": 42,
            "split_unit": "trial directory before checkpoint filtering",
            "num_threads": args.num_threads,
        },
        "split_results": split_summary,
        "total_epoch50_checkpoints": total,
        "dataset_pt": str(output),
        "dataset_pt_size_bytes": output.stat().st_size,
        "dataset_pt_sha256": file_hash,
        "limitations": [
            "The public pinned Model X-Ray repository does not include the original stl10/dataset.pt builder.",
            "The choice of hyp_fix+hyp_rand and epoch 50 is the best-supported journal-era reconstruction, not author-confirmed provenance.",
            "The 2024 preprint describes about 50,000 SCZ models; it is a separate paper version and is not conflated with the journal-era approximately 5,000 description.",
        ],
    }
    manifest_output.write_text(
        json.dumps(result_manifest, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Dataset: {output}")
    print(f"SHA256:  {file_hash}")
    print(f"Manifest: {manifest_output}")
    print("No weight vectors, weights.npy, attacks or detector training were produced.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
