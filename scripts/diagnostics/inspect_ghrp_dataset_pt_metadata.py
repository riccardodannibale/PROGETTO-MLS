#!/usr/bin/env python3
"""Compact metadata audit for the local GHRP STL10 dataset.pt files.

Only inspect trusted GHRP artifacts from the expected project data directory.
This script deserializes PyTorch pickle files; do not point it at untrusted .pt
files. It does not vectorize model weights, train models, or download data.
"""
from __future__ import annotations

import gc
from collections import Counter
from pathlib import Path

import torch


ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
RELATIVE_FILES = (
    Path("tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt"),
    Path("tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt"),
    Path("stl10/dataset.pt"),
)
SPLITS = ("trainset", "valset", "testset")


def epoch_summary(dataset_split) -> str:
    values = getattr(dataset_split, "epochs", None)
    if values is None:
        return "not recorded"
    counts = Counter()
    for value in values:
        try:
            counts[int(value)] += 1
        except (TypeError, ValueError):
            counts[str(value)] += 1
    if not counts:
        return "empty"
    return ", ".join(f"{key}:{counts[key]}" for key in sorted(counts, key=str))


def inspect(path: Path) -> None:
    if not path.is_file():
        print(f"MISSING  {path.relative_to(ROOT)}")
        return

    print(f"FILE     {path.relative_to(ROOT)}")
    print(f"SIZE     {path.stat().st_size} bytes")

    # GHRP dataset.pt files contain custom pickled Dataset objects.
    # This is appropriate only for trusted local GHRP artifacts.
    obj = torch.load(path, map_location="cpu", weights_only=False)

    if not isinstance(obj, dict):
        print(f"FORMAT   unexpected root object: {type(obj).__name__}")
        return

    total = 0
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            print(f"{split_name:8s} missing")
            continue
        try:
            n = len(split)
        except Exception:
            n = "unknown"
        split_paths = getattr(split, "paths", None)
        path_count = len(split_paths) if split_paths is not None else 0
        print(
            f"{split_name:8s} n={n}; paths={path_count}; "
            f"epochs=[{epoch_summary(split)}]"
        )
        if isinstance(n, int):
            total += n

    print(f"TOTAL    {total}")
    del obj
    gc.collect()


def main() -> None:
    print("GHRP STL10 .pt metadata audit (no tensor vectorization, no training)")
    print(f"ROOT     {ROOT}")
    print("NOTE     only run on trusted GHRP project artifacts")
    for relative in RELATIVE_FILES:
        print()
        inspect(ROOT / relative)


if __name__ == "__main__":
    main()
