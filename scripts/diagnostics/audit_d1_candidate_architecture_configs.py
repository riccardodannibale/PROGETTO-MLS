#!/usr/bin/env python3
"""Summarize architecture-related hyperparameters encoded in candidate paths.

Loads only the trusted local stl10/dataset.pt metadata and inspects saved
path strings. It does not open individual checkpoint files, vectorize weights,
run inference, train models, or download data.
"""
from __future__ import annotations

import gc
import re
from collections import Counter, defaultdict
from pathlib import Path

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SPLITS = ("trainset", "valset", "testset")
ROOT_NAMES = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
CONFIG_KEYS = (
    "model::dropout",
    "model::type",
    "model::channels_in",
    "model::nlin",
    "model::init_type",
)


def root_label(path_text: str) -> str:
    matches = [name for name in ROOT_NAMES if name in path_text]
    return matches[0] if len(matches) == 1 else "<unclassified>"


def extract_config(path_text: str, key: str) -> str:
    match = re.search(re.escape(key) + r"=([^,]+)", path_text)
    return match.group(1).strip() if match else "<not_encoded>"


def main() -> None:
    print("D1 candidate architecture/config path audit")
    print(f"CANDIDATE {CANDIDATE}")
    print("Reads only path metadata; no checkpoint files are opened.")

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict root, got {type(obj).__name__}")

    all_counts = {key: Counter() for key in CONFIG_KEYS}
    per_root = {
        root: {key: Counter() for key in CONFIG_KEYS}
        for root in ROOT_NAMES
    }
    per_split = {
        split: {key: Counter() for key in CONFIG_KEYS}
        for split in SPLITS
    }

    total = 0
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            continue
        paths = [str(p) for p in (getattr(split, "paths", []) or [])]
        print(f"\nSPLIT {split_name}: {len(paths)} saved paths")
        total += len(paths)

        for path_text in paths:
            root = root_label(path_text)
            for key in CONFIG_KEYS:
                value = extract_config(path_text, key)
                all_counts[key][value] += 1
                per_split[split_name][key][value] += 1
                if root in per_root:
                    per_root[root][key][value] += 1

    print(f"\nTOTAL_PATHS {total}")
    for key in CONFIG_KEYS:
        print(f"\nCONFIG {key} — all splits")
        for value, count in sorted(all_counts[key].items()):
            print(f"  {value}: {count}")
        for split_name in SPLITS:
            counts = per_split[split_name][key]
            print(f"  {split_name}: {dict(counts)}")
        for root in ROOT_NAMES:
            counts = per_root[root][key]
            print(f"  {root}: {dict(counts)}")

    del obj
    gc.collect()


if __name__ == "__main__":
    main()
