#!/usr/bin/env python3
"""Verify that local D1 weights.npy exactly matches stl10/dataset.pt.

Uses the same extraction order as the pinned Model X-Ray loader:
trainset, testset, valset. It vectorizes only the already-preprocessed
trusted candidate .pt object; it does not open raw checkpoint files,
run model inference, train models, or download data.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
DATASET_PATH = ROOT / "stl10" / "dataset.pt"
WEIGHTS_PATH = ROOT / "stl10" / "weights.npy"
EXTRACTION_ORDER = ("trainset", "testset", "valset")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    print("D1 weights.npy ↔ dataset.pt exact identity audit")
    print(f"DATASET {DATASET_PATH}")
    print(f"WEIGHTS {WEIGHTS_PATH}")
    print("Extraction order: trainset -> testset -> valset")
    print("No raw checkpoint files, inference, training, or downloads.")

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(DATASET_PATH)
    if not WEIGHTS_PATH.is_file():
        raise FileNotFoundError(WEIGHTS_PATH)

    weights = np.load(WEIGHTS_PATH, mmap_mode="r")
    print(f"weights_shape={weights.shape}; dtype={weights.dtype}")
    print(f"weights_sha256={sha256_file(WEIGHTS_PATH)}")

    dataset = torch.load(DATASET_PATH, map_location="cpu", weights_only=False)
    if not isinstance(dataset, dict):
        raise TypeError(f"Expected dict root, got {type(dataset).__name__}")

    expected_total = sum(len(dataset[name]) for name in EXTRACTION_ORDER)
    print(f"dataset_total_in_extraction_order={expected_total}")
    if weights.ndim != 2 or weights.shape[0] != expected_total:
        raise ValueError(
            f"Shape/count mismatch: weights {weights.shape}, expected rows {expected_total}"
        )

    offset = 0
    all_exact = True
    for split_name in EXTRACTION_ORDER:
        split = dataset[split_name]
        print(f"\nSPLIT {split_name}: vectorizing {len(split)} stored records")
        extracted = split.__get_weights__()
        actual = extracted.detach().cpu().numpy()
        expected = weights[offset : offset + len(split)]

        same_shape = actual.shape == expected.shape
        same_dtype = actual.dtype == expected.dtype
        exact = same_shape and np.array_equal(actual, expected)
        print(
            f"  extracted_shape={actual.shape}; extracted_dtype={actual.dtype}; "
            f"shape_match={same_shape}; dtype_match={same_dtype}; exact_match={exact}"
        )

        if not exact:
            all_exact = False
            if same_shape:
                mismatch = np.argwhere(actual != expected)
                mismatch_count = int(mismatch.shape[0])
                max_abs_diff = float(np.nanmax(np.abs(actual - expected))) if actual.size else 0.0
                print(f"  differing_elements={mismatch_count}; max_abs_diff={max_abs_diff}")
                if mismatch_count:
                    first = mismatch[0]
                    print(
                        f"  first_mismatch_local_row={int(first[0])}; "
                        f"column={int(first[1])}"
                    )
        offset += len(split)

    print(f"\nRESULT exact_full_matrix_match={all_exact}")
    if all_exact:
        print("The 4,693-row cache exactly matches the local candidate .pt in Model X-Ray loader order.")


if __name__ == "__main__":
    main()
