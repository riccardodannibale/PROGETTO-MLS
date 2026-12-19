#!/usr/bin/env python3
"""Apply the pinned GHRP validity filters to only the 427 excluded epoch-50 checkpoints.

The script:
- loads the aggregate candidate metadata to identify accepted trial paths;
- finds source trial directories not represented in the candidate;
- opens only each excluded trial's epoch-50 checkpoint file;
- calls the exact GHRP upstream NaN and threshold helper functions;
- reports aggregate outcomes by source root.

It does NOT read accepted checkpoints, vectorize weights, run model forward
passes, train models, or download data. Only use on trusted local GHRP files.
"""
from __future__ import annotations

import gc
from collections import Counter, defaultdict
from pathlib import Path

import torch
from checkpoints_to_datasets.dataset_auxiliaries import (
    test_checkpoint_for_nan,
    test_checkpoint_with_threshold,
)

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
SPLITS = ("trainset", "valset", "testset")

# Exact GHRP small-zoo layer selection and filtering settings from the
# recorded local D1 manifest / pinned loader configuration.
LAYER_LIST = [
    (0, "conv2d"),
    (3, "conv2d"),
    (6, "conv2d"),
    (9, "fc"),
    (11, "fc"),
]
USE_BIAS = True
WEIGHT_THRESHOLD = 5.0


def source_label(path: Path) -> str | None:
    matches = [name for name in SOURCE_ROOTS if name in path.parts]
    return matches[0] if len(matches) == 1 else None


def load_epoch50(trial_dir: Path):
    standard = trial_dir / "checkpoint_50" / "checkpoints"
    zero_padded = trial_dir / "checkpoint_000050" / "checkpoints"
    # Match GHRP convention: try non-padded first; on FileNotFoundError
    # fall back to six-digit zero-padded folder.
    try:
        return torch.load(str(standard), map_location=torch.device("cpu"), weights_only=False), standard
    except FileNotFoundError:
        return torch.load(str(zero_padded), map_location=torch.device("cpu"), weights_only=False), zero_padded


def main() -> None:
    print("GHRP excluded epoch-50 checkpoint filter audit")
    print(f"ROOT {ROOT}")
    print(f"CANDIDATE {CANDIDATE}")
    print(f"LAYERS {LAYER_LIST}; use_bias={USE_BIAS}; threshold={WEIGHT_THRESHOLD}")
    print("Uses exact upstream GHRP test_checkpoint_for_nan / test_checkpoint_with_threshold.")
    print("Only excluded epoch-50 checkpoint files are opened; no forward passes or training.")

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict candidate root, got {type(obj).__name__}")

    accepted_by_root: dict[str, set[str]] = {name: set() for name in SOURCE_ROOTS}
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            continue
        for raw_path in getattr(split, "paths", []) or []:
            trial_path = Path(str(raw_path)).resolve(strict=False)
            root_name = source_label(trial_path)
            if root_name is not None:
                accepted_by_root[root_name].add(str(trial_path))
    del obj
    gc.collect()

    overall = Counter()
    per_root: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, list[str]] = defaultdict(list)

    for root_name in SOURCE_ROOTS:
        root_dir = ROOT / root_name
        if not root_dir.is_dir():
            print(f"ROOT {root_name}: MISSING {root_dir}")
            continue

        source_dirs = {
            child.resolve(strict=False)
            for child in root_dir.iterdir()
            if child.is_dir()
        }
        excluded = sorted(
            source_dirs - {Path(p) for p in accepted_by_root[root_name]},
            key=lambda p: str(p),
        )

        for trial_dir in excluded:
            try:
                checkpoint, checkpoint_path = load_epoch50(trial_dir)
            except Exception as exc:
                status = "load_error"
                per_root[root_name][status] += 1
                overall[status] += 1
                if len(examples[status]) < 5:
                    examples[status].append(f"{root_name}/{trial_dir.name}: {type(exc).__name__}: {exc}")
                continue

            try:
                has_nan = bool(test_checkpoint_for_nan(checkpoint, LAYER_LIST, USE_BIAS))
                over_threshold = bool(
                    test_checkpoint_with_threshold(
                        checkpoint, LAYER_LIST, USE_BIAS, WEIGHT_THRESHOLD
                    )
                )
                if has_nan and over_threshold:
                    status = "nan_and_over_threshold"
                elif has_nan:
                    status = "nan_only"
                elif over_threshold:
                    status = "over_threshold_only"
                else:
                    status = "passes_both_filters"

                per_root[root_name][status] += 1
                overall[status] += 1
                if status != "passes_both_filters" and len(examples[status]) < 5:
                    examples[status].append(f"{root_name}/{trial_dir.name}")
            except Exception as exc:
                status = "filter_error"
                per_root[root_name][status] += 1
                overall[status] += 1
                if len(examples[status]) < 5:
                    examples[status].append(f"{root_name}/{trial_dir.name}: {type(exc).__name__}: {exc}")
            finally:
                del checkpoint
                gc.collect()

        print(f"\nROOT {root_name}: excluded_checked={len(excluded)}")
        for status, count in sorted(per_root[root_name].items()):
            print(f"  {status}={count}")

    print("\nOVERALL")
    for status, count in sorted(overall.items()):
        print(f"  {status}={count}")
    print(f"  total_excluded_processed={sum(overall.values())}")
    for status, items in sorted(examples.items()):
        if items:
            print(f"\nEXAMPLES {status}")
            for item in items:
                print(f"  {item}")


if __name__ == "__main__":
    main()
