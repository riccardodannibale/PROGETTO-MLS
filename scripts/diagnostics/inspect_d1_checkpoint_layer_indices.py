#!/usr/bin/env python3
"""Inspect parameter-bearing module_list indices for representative D1 records.

Reads the already-preprocessed trusted stl10/dataset.pt object and inspects
one stored state_dict per dropout value and source root. It does not open raw
checkpoint files, run forward passes, train models, or download data.
"""
from __future__ import annotations

import gc
import re
from pathlib import Path

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SPLITS = ("trainset", "valset", "testset")
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
TARGET_INDICES = (0, 3, 6, 9, 11)
DROPOUT_RE = re.compile(r"model::dropout=([^,]+)")


def identify(path_text: str):
    dropout_match = DROPOUT_RE.search(path_text)
    dropout = dropout_match.group(1) if dropout_match else "<not_encoded>"
    roots = [root for root in SOURCE_ROOTS if root in path_text]
    root = roots[0] if len(roots) == 1 else "<unclassified>"
    return root, dropout


def inspect_checkpoint(label: str, checkpoint) -> None:
    print(f"\nSAMPLE {label}")
    print(f"  checkpoint_type={type(checkpoint).__name__}")
    keys = list(checkpoint.keys()) if isinstance(checkpoint, dict) else []
    module_param_keys = []
    for key in keys:
        match = re.fullmatch(r"module_list\.(\d+)\.(weight|bias)", str(key))
        if match:
            module_param_keys.append((int(match.group(1)), match.group(2), key))

    print(f"  parameter_tensor_keys={len(module_param_keys)}")
    present_indices = sorted({idx for idx, _, _ in module_param_keys})
    print(f"  parameter_bearing_module_indices={present_indices}")

    for idx in range(0, 16):
        entries = []
        for field in ("weight", "bias"):
            key = f"module_list.{idx}.{field}"
            value = checkpoint.get(key) if isinstance(checkpoint, dict) else None
            if torch.is_tensor(value):
                entries.append(f"{field}=shape{tuple(value.shape)}/dtype{value.dtype}")
        if entries:
            print(f"  module_list.{idx}: " + "; ".join(entries))

    missing = []
    selected_shapes = []
    total_selected = 0
    for idx in TARGET_INDICES:
        for field in ("weight", "bias"):
            key = f"module_list.{idx}.{field}"
            value = checkpoint.get(key, torch.empty(0)) if isinstance(checkpoint, dict) else torch.empty(0)
            if value.numel() == 0:
                missing.append(key)
            else:
                selected_shapes.append((key, tuple(value.shape)))
                total_selected += value.numel()
    print(f"  target_indices={TARGET_INDICES}")
    print(f"  target_nonempty_shapes={selected_shapes}")
    print(f"  target_missing_or_empty={missing}")
    print(f"  target_vector_length={total_selected}")


def main() -> None:
    print("D1 representative checkpoint module-index audit")
    print(f"CANDIDATE {CANDIDATE}")
    print("Metadata/state-dict key and shape inspection only.")
    print("No raw checkpoint files, inference, training, or downloads.")

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict root, got {type(obj).__name__}")

    found = {}
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            continue
        paths = list(getattr(split, "paths", []) or [])
        data_in = list(getattr(split, "data_in", []) or [])
        if len(paths) != len(data_in):
            print(
                f"WARNING {split_name}: paths={len(paths)} data_in={len(data_in)}; "
                "index pairing may not be one-to-one"
            )
            continue
        for index, (path, checkpoint) in enumerate(zip(paths, data_in)):
            root, dropout = identify(str(path))
            if root == "<unclassified>" or dropout not in ("0", "0.5"):
                continue
            key = (root, dropout)
            if key not in found:
                found[key] = (split_name, index, str(path), checkpoint)
        if len(found) == len(SOURCE_ROOTS) * 2:
            break

    for root in SOURCE_ROOTS:
        for dropout in ("0", "0.5"):
            key = (root, dropout)
            if key not in found:
                print(f"\nMISSING REPRESENTATIVE root={root}; dropout={dropout}")
                continue
            split_name, index, path, checkpoint = found[key]
            label = (
                f"root={root}; dropout={dropout}; split={split_name}; "
                f"index={index}; trial={Path(path).name}"
            )
            inspect_checkpoint(label, checkpoint)

    del obj
    gc.collect()


if __name__ == "__main__":
    main()
