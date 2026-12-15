#!/usr/bin/env python3
"""Audit preprocessed GHRP trial paths and retained epochs against a raw zoo.

Metadata-only: does not call __get_weights__(), inspect raw checkpoint tensors,
create a cache, or train a detector.

The GHRP pickle's legacy import namespace must be available through PYTHONPATH:
  export GHRP_LEGACY_ROOT="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
  export PYTHONPATH="$GHRP_LEGACY_ROOT\${PYTHONPATH:+:$PYTHONPATH}"
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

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
    parser.add_argument(
        "--expected-epochs",
        type=int,
        nargs="+",
        default=list(range(51)),
        help="Epoch IDs requested by the GHRP preprocessing pipeline (default: 0..50).",
    )
    parser.add_argument(
        "--epoch-policy",
        choices=("exact", "subset"),
        default="exact",
        help=(
            "'exact' requires every trial to retain every requested epoch; "
            "'subset' permits filtered snapshots but requires unique epoch IDs "
            "within the requested range."
        ),
    )
    parser.add_argument(
        "--mmap",
        action="store_true",
        help="Memory-map tensor storages; requires a torch.save ZIP-format file.",
    )
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"preprocessed dataset not found: {args.dataset}")
    if not args.raw_root.is_dir():
        parser.error(f"raw zoo directory not found: {args.raw_root}")
    if not args.expected_epochs:
        parser.error("--expected-epochs must not be empty")

    expected = set(args.expected_epochs)
    expected_sorted = sorted(expected)
    if len(expected) != len(args.expected_epochs):
        parser.error("--expected-epochs contains duplicates")

    print(f"Preprocessed dataset: {args.dataset}")
    print(f"Raw zoo root:         {args.raw_root}")
    print(f"Epoch policy:         {args.epoch_policy}")
    print("Loading GHRP metadata (no weight vectorization)...")
    dataset = torch.load(
        args.dataset, map_location="cpu", weights_only=False, mmap=args.mmap
    )

    raw_names = {p.name for p in args.raw_root.iterdir() if p.is_dir()}
    split_paths: dict[str, set[str]] = {}
    all_full_paths: set[str] = set()
    all_basenames: list[str] = []
    errors: list[str] = []

    for split_name in ("trainset", "valset", "testset"):
        part = dataset[split_name]
        paths = [str(p) for p in part.paths]
        epochs = [int(e) for e in part.epochs]

        print(f"\n=== {split_name} ===")
        print(f"Snapshots retained: {len(paths)}")
        print(f"Path entries:       {len(paths)}")
        print(f"Epoch entries:      {len(epochs)}")
        print(f"Stored weight_threshold: {getattr(part, 'weight_threshold', 'not stored')}")
        print(f"Stored requested epoch_lst: {getattr(part, 'epoch_lst', 'not stored')}")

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
        all_basenames.extend(Path(p).name for p in full_paths)

        snapshots_per_trial = Counter(len(v) for v in per_path.values())
        print(f"Distinct trial paths: {len(full_paths)}")
        print(f"Snapshots per trial (count -> trials): {dict(sorted(snapshots_per_trial.items()))}")

        full_trials = 0
        partial_trials = 0
        duplicate_trials = []
        out_of_range_trials = []
        incomplete_examples = []

        epoch_frequency = Counter(epochs)
        for full_path, observed in per_path.items():
            observed_sorted = sorted(observed)
            if len(observed) != len(set(observed)):
                duplicate_trials.append(Path(full_path).name)
            unexpected = sorted(set(observed) - expected)
            if unexpected:
                out_of_range_trials.append((Path(full_path).name, unexpected))
            if observed_sorted == expected_sorted:
                full_trials += 1
            else:
                partial_trials += 1
                if len(incomplete_examples) < 5:
                    incomplete_examples.append((Path(full_path).name, observed_sorted))

        retained_missing_from_full = (
            len(per_path) * len(expected) - len(epochs)
        )
        print(f"Trials retaining all requested epochs: {full_trials}")
        print(f"Trials retaining a subset of requested epochs: {partial_trials}")
        print(f"Checkpoint snapshots omitted vs full grid: {retained_missing_from_full}")
        print(f"Duplicate epoch IDs within a trial: {len(duplicate_trials)}")
        print(f"Trials with out-of-range epoch IDs: {len(out_of_range_trials)}")
        print(f"Retained snapshots by epoch: {dict(sorted(epoch_frequency.items()))}")

        if incomplete_examples:
            print("Partial-trial examples:")
            for name, observed in incomplete_examples:
                print(f"  {name}: {observed}")

        if duplicate_trials:
            errors.append(f"{split_name}: duplicate epoch IDs in {len(duplicate_trials)} trial paths")
        if out_of_range_trials:
            errors.append(f"{split_name}: out-of-range epoch IDs in {len(out_of_range_trials)} trial paths")

        if args.epoch_policy == "exact" and partial_trials:
            errors.append(
                f"{split_name}: {partial_trials} trial paths do not retain all requested epochs "
                "(use --epoch-policy subset when GHRP filtering is expected)"
            )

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
    print("PASS: GHRP train/validation/test splits are trial-disjoint.")
    if args.epoch_policy == "exact":
        print("PASS: every trial retains every requested epoch.")
    else:
        print("PASS: retained epochs are unique and within the requested epoch range.")
        print("NOTE: partial epoch trajectories are permitted by subset policy.")
    print("No weights were extracted; no cache or training output was created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
