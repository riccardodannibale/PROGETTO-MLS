#!/usr/bin/env python3
"""Compare candidate saved paths with immediate source trial directories.

Loads only the trusted aggregate dataset metadata and checks filesystem
presence of epoch-50 checkpoint files. It does NOT open/deserialise any
individual model checkpoint, inspect tensor values, vectorize weights,
train models, or download data.
"""
from __future__ import annotations

import gc
from collections import Counter
from pathlib import Path

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
SPLITS = ("trainset", "valset", "testset")


def get_source_label(path: Path) -> str | None:
    matches = [name for name in SOURCE_ROOTS if name in path.parts]
    return matches[0] if len(matches) == 1 else None


def checkpoint_status(trial_dir: Path) -> str:
    standard = trial_dir / "checkpoint_50" / "checkpoints"
    padded = trial_dir / "checkpoint_000050" / "checkpoints"
    standard_exists = standard.is_file()
    padded_exists = padded.is_file()
    if standard_exists and padded_exists:
        return "both_formats_present"
    if standard_exists:
        return "checkpoint_50_present"
    if padded_exists:
        return "checkpoint_000050_present"
    if standard.parent.is_dir() or padded.parent.is_dir():
        return "epoch50_dir_present_file_missing"
    return "no_epoch50_checkpoint_file"


def main() -> None:
    print("GHRP candidate-vs-source directory reconciliation")
    print(f"ROOT {ROOT}")
    print(f"CANDIDATE {CANDIDATE}")
    print("No individual checkpoint files are opened.")

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict root, got {type(obj).__name__}")

    accepted_by_root: dict[str, set[str]] = {name: set() for name in SOURCE_ROOTS}
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            continue
        for raw_path in getattr(split, "paths", []) or []:
            path = Path(str(raw_path)).resolve(strict=False)
            root_name = get_source_label(path)
            if root_name is None:
                print(f"WARNING unclassified saved path: {raw_path}")
                continue
            accepted_by_root[root_name].add(str(path))
    del obj
    gc.collect()

    for root_name in SOURCE_ROOTS:
        root_dir = ROOT / root_name
        if not root_dir.is_dir():
            print(f"\nROOT {root_name}: MISSING {root_dir}")
            continue

        source_dirs = {
            str(child.resolve(strict=False))
            for child in root_dir.iterdir()
            if child.is_dir()
        }
        accepted = accepted_by_root[root_name]
        missing_from_candidate = source_dirs - accepted
        accepted_not_in_source = accepted - source_dirs

        print(f"\nROOT {root_name}")
        print(f"  source_trial_dirs={len(source_dirs)}")
        print(f"  candidate_paths={len(accepted)}")
        print(f"  source_dirs_not_in_candidate={len(missing_from_candidate)}")
        print(f"  candidate_paths_not_in_source={len(accepted_not_in_source)}")
        status_counts = Counter(
            checkpoint_status(Path(path)) for path in missing_from_candidate
        )
        print(f"  excluded_epoch50_file_status={dict(status_counts)}")

        examples = sorted(missing_from_candidate)[:5]
        for example in examples:
            print(f"  excluded_example={Path(example).name}")

    print("\nInterpretation note:")
    print("A source directory with an epoch-50 file but absent from the candidate")
    print("was omitted for a reason other than the absence of that file; this")
    print("metadata-only script does not identify which data-quality filter applied.")


if __name__ == "__main__":
    main()
