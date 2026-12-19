#!/usr/bin/env python3
"""Audit saved path/epoch metadata in the trusted local GHRP candidate dataset.

This script loads only the aggregate Dataset object and inspects its saved
paths/epochs. It does not open individual checkpoint files, inspect tensor
values, vectorize weights, train models, or download data.
"""
from __future__ import annotations

import gc
from collections import Counter
from pathlib import Path

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SPLITS = ("trainset", "valset", "testset")
EXPECTED_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)


def normalize_path(value) -> Path:
    return value if isinstance(value, Path) else Path(str(value))


def root_label(path: Path) -> str:
    # Identify the known source-root component even if the serialized path
    # retains an original machine-specific absolute prefix.
    matches = [root for root in EXPECTED_ROOTS if root in path.parts]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        return "<ambiguous-root-components>"
    try:
        relative = path.resolve(strict=False).relative_to(ROOT.resolve(strict=False))
        return relative.parts[0] if relative.parts else "<root>"
    except (OSError, ValueError):
        return "<outside-or-unresolved>"


def checkpoint_presence(path: Path) -> str:
    standard = path / "checkpoint_50" / "checkpoints"
    padded = path / "checkpoint_000050" / "checkpoints"
    if standard.is_file():
        return "standard_present"
    if padded.is_file():
        return "zero_padded_present"
    if standard.parent.is_dir() or padded.parent.is_dir():
        return "checkpoint_dir_present_file_missing"
    return "checkpoint_50_path_missing"


def inspect_split(name: str, split) -> None:
    paths = list(getattr(split, "paths", []) or [])
    epochs = list(getattr(split, "epochs", []) or [])
    print()
    print(f"SPLIT {name}")
    print(f"  records={len(split)} saved_paths={len(paths)} saved_epochs={len(epochs)}")
    if len(paths) != len(split):
        print("  WARNING: record/path count mismatch")
    if len(epochs) != len(split):
        print("  WARNING: record/epoch count mismatch")

    normalized = [normalize_path(p) for p in paths]
    unique = {str(p) for p in normalized}
    print(f"  unique_paths={len(unique)} duplicate_path_entries={len(paths) - len(unique)}")

    roots = Counter(root_label(p) for p in normalized)
    for root in EXPECTED_ROOTS:
        print(f"  root[{root}]={roots.get(root, 0)}")
    other_roots = {k: v for k, v in roots.items() if k not in EXPECTED_ROOTS}
    if other_roots:
        print(f"  other_roots={other_roots}")

    epoch_counts = Counter(str(e) for e in epochs)
    print(f"  epoch_counts={dict(epoch_counts)}")

    presence = Counter(checkpoint_presence(p) for p in normalized)
    print(f"  checkpoint_path_presence={dict(presence)}")


def main() -> None:
    print("GHRP candidate saved-path provenance audit")
    print(f"ROOT {ROOT}")
    print(f"CANDIDATE {CANDIDATE}")
    print("Metadata only: saved paths/epochs and filesystem existence checks.")
    print("No checkpoint files are opened.")
    if not CANDIDATE.is_file():
        raise FileNotFoundError(CANDIDATE)

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict root, got {type(obj).__name__}")

    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            print(f"\nSPLIT {split_name}: MISSING")
            continue
        inspect_split(split_name, split)

    del obj
    gc.collect()


if __name__ == "__main__":
    main()
