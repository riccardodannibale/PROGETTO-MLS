#!/usr/bin/env python3
"""Audit the preprocessed GHRP STL10 trial paths against the extracted raw zoo.

This is metadata-only: it does not call __get_weights__(), load checkpoint
files, create a cache, or train a detector.

The legacy GHRP pickle namespace must be available through PYTHONPATH, e.g.:
  export GHRP_LEGACY_ROOT="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
  export PYTHONPATH="$GHRP_LEGACY_ROOT${PYTHONPATH:+:$PYTHONPATH}"
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys

import torch

# Register the exact legacy module name stored in the upstream pickle.
import checkpoints_to_datasets.dataset_base  # noqa: F401


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path.home()
        / "data/modelxray/preprocessed_stl10/dataset_stl_small_seed.pt",
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=Path.home()
        / "data/modelxray/ghrp_zoos/tune_zoo_stl_small_uniform",
    )
    parser.add_argument("--expected-epochs", type=int, nargs="+", default=list(range(51)))
    parser.add_argument(
        "--mmap", action="store_true",
        help="Memory-map tensor storages; requires a torch.save ZIP-format file.",
    )
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"preprocessed dataset not found: {args.dataset}")
    if not args.raw_root.is_dir():
        parser.error(f"raw zoo directory not found: {args.raw_root}")

    print(f"Preprocessed dataset: {args.dataset}")
    print(f"Raw zoo root:         {args.raw_root}")
    print("Loading GHRP metadata (no weight vectorization)...")
    dataset = torch.load(
        args.dataset, map_location="cpu", weights_only=False, mmap=args.mmap
    )

    raw_names = {
        p.name for p in args.raw_root.iterdir()
        if p.is_dir()
    }
    split_paths: dict[str, set[str]] = {}
    all_full_paths: set[str] = set()
    all_basenames: list[str] = []
    errors: list[str] = []

    for split_name in ("trainset", "valset", "testset"):
        part = dataset[split_name]
        paths = [str(p) for p in part.paths]
        epochs = [int(e) for e in part.epochs]

        print(f"\n=== {split_name} ===")
        print(f"Snapshots: {len(paths)}")
        print(f"Path entries: {len(paths)}")
        print(f"Epoch entries: {len(epochs)}")

        if len(paths) != len(epochs):
            errors.append(
                f"{split_name}: paths ({len(paths)}) and epochs ({len(epochs)}) differ"
            )
            continue

        per_path: dict[str, list[int]] = defaultdict(list)
        for full_path, epoch in zip(paths, epochs):
            per_path[full_path].append(epoch)

        full_paths = set(per_path)
        split_paths[split_name] = full_paths
        all_full_paths.update(full_paths)
        basenames = [Path(p).name for p in full_paths]
        all_basenames.extend(basenames)

        counts = Counter(len(v) for v in per_path.values())
        print(f"Distinct trial paths: {len(full_paths)}")
        print(f"Snapshots per trial (count -> trials): {dict(sorted(counts.items()))}")

        bad_epochs = []
        for full_path, observed in per_path.items():
            if sorted(observed) != args.expected_epochs:
                bad_epochs.append((Path(full_path).name, sorted(observed)))
        print(f"Trials with unexpected epoch sequence: {len(bad_epochs)}")
        if bad_epochs:
            errors.append(f"{split_name}: {len(bad_epochs)} trials have missing/duplicate/unexpected epochs")
            for name, observed in bad_epochs[:5]:
                print(f"  {name}: {observed}")

        props = getattr(part, "properties", None)
        print(f"Properties present: {sorted(props.keys()) if isinstance(props, dict) else 'none'}")

    print("\n=== SPLIT PATH OVERLAP ===")
    split_names = ("trainset", "valset", "testset")
    for i, left in enumerate(split_names):
        if left not in split_paths:
            continue
        for right in split_names[i + 1:]:
            if right not in split_paths:
                continue
            overlap = split_paths[left] & split_paths[right]
            print(f"{left} ∩ {right}: {len(overlap)}")
            if overlap:
                errors.append(f"trial paths overlap between {left} and {right}")

    basename_counts = Counter(all_basenames)
    collisions = sorted(name for name, n in basename_counts.items() if n > 1)
    serialized_names = set(basename_counts)

    print("\n=== RAW-DIRECTORY MAPPING ===")
    print(f"Serialized distinct full paths: {len(all_full_paths)}")
    print(f"Serialized distinct basenames:  {len(serialized_names)}")
    print(f"Raw model directories:          {len(raw_names)}")
    print(f"Basename collisions:            {len(collisions)}")
    print(f"Raw directories missing from pickle: {len(raw_names - serialized_names)}")
    print(f"Pickle paths missing from raw zoo:    {len(serialized_names - raw_names)}")

    if collisions:
        errors.append("serialized paths are not one-to-one by basename")
        print("Collision examples:", collisions[:10])
    missing = sorted(raw_names - serialized_names)
    extra = sorted(serialized_names - raw_names)
    if missing:
        print("Raw-only examples:", missing[:10])
        errors.append("some raw trial directories are absent from serialized paths")
    if extra:
        print("Pickle-only examples:", extra[:10])
        errors.append("some serialized paths do not map to a local raw trial directory")

    print("\n=== RESULT ===")
    if errors:
        for error in errors:
            print("FAIL:", error)
        return 1

    print("PASS: serialized GHRP paths map one-to-one to local raw trial directories.")
    print("PASS: every trial has the expected epoch sequence.")
    print("PASS: GHRP train/validation/test splits are trial-disjoint.")
    print("No weights were extracted; no cache or training output was created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
