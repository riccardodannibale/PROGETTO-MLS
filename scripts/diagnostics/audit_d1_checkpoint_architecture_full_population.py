#!/usr/bin/env python3
"""Audit parameter-key/shape signatures for all stored D1 candidate records.

Loads only the already-preprocessed trusted stl10/dataset.pt object. It does
not open raw checkpoint files, inspect tensor values, run forward passes,
vectorize weights, train models, or download data.

Also reads params.json for at most one representative trial per
(source-root, path-encoded dropout) group, when present.
"""
from __future__ import annotations

import gc
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SPLITS = ("trainset", "valset", "testset")
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
EXPECTED_INDICES = (0, 3, 6, 9, 11)
DROPOUT_RE = re.compile(r"model::dropout=([^,]+)")
PARAM_RE = re.compile(r"module_list\.(\d+)\.(weight|bias)$")


def path_metadata(path_text: str) -> tuple[str, str]:
    roots = [root for root in SOURCE_ROOTS if root in path_text]
    root = roots[0] if len(roots) == 1 else "<unclassified>"
    match = DROPOUT_RE.search(path_text)
    dropout = match.group(1) if match else "<not_encoded>"
    return root, dropout


def checkpoint_signature(checkpoint: Any):
    if not isinstance(checkpoint, dict):
        return (("<not-dict>", type(checkpoint).__name__), (), 0, ())

    entries = []
    indices = set()
    parameter_numel = 0
    unexpected = []
    for key, value in checkpoint.items():
        key_text = str(key)
        match = PARAM_RE.fullmatch(key_text)
        if match:
            idx = int(match.group(1))
            field = match.group(2)
            indices.add(idx)
            if torch.is_tensor(value):
                shape = tuple(int(x) for x in value.shape)
                dtype = str(value.dtype)
                parameter_numel += int(value.numel())
            else:
                shape = ("<non-tensor>",)
                dtype = type(value).__name__
            entries.append((key_text, shape, dtype))
        elif key_text.startswith("module_list."):
            unexpected.append(key_text)
    return tuple(sorted(entries)), tuple(sorted(indices)), parameter_numel, tuple(sorted(unexpected))


def flatten_find_keys(obj: Any, suffix: str = "") -> list[tuple[str, Any]]:
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            key_text = f"{suffix}.{key}" if suffix else str(key)
            if "dropout" in str(key).lower():
                found.append((key_text, value))
            found.extend(flatten_find_keys(value, key_text))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            found.extend(flatten_find_keys(value, f"{suffix}[{i}]"))
    return found


def inspect_params_json(trial_path: Path, label: str) -> None:
    params_path = trial_path / "params.json"
    print(f"\nPARAMS_JSON {label}")
    if not params_path.is_file():
        print(f"  missing: {params_path}")
        return
    try:
        with params_path.open("r", encoding="utf-8") as handle:
            params = json.load(handle)
        matches = flatten_find_keys(params)
        if not matches:
            print("  no key containing 'dropout' found")
        else:
            for key, value in matches[:20]:
                print(f"  {key}={value!r}")
    except Exception as exc:
        print(f"  read_error={type(exc).__name__}: {exc}")


def main() -> None:
    print("D1 full-population stored checkpoint architecture-signature audit")
    print(f"CANDIDATE {CANDIDATE}")
    print("Reads state-dict keys and tensor shapes only from dataset.pt.")
    print("No raw checkpoint files, tensor values, forward passes, or training.")

    if not CANDIDATE.is_file():
        raise FileNotFoundError(CANDIDATE)

    obj = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise TypeError(f"Expected dict root, got {type(obj).__name__}")

    signature_counts = Counter()
    by_group = defaultdict(Counter)
    noncanonical_by_group = Counter()
    representative_paths = {}
    total_records = 0
    total_alignment_warnings = 0

    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            continue
        paths = list(getattr(split, "paths", []) or [])
        checkpoints = list(getattr(split, "data_in", []) or [])
        print(f"\nSPLIT {split_name}: paths={len(paths)} stored_state_dicts={len(checkpoints)}")
        if len(paths) != len(checkpoints):
            total_alignment_warnings += 1
            print("  WARNING: path/state-dict count mismatch; zip pairing not assumed reliable")
            continue

        total_records += len(paths)
        for raw_path, checkpoint in zip(paths, checkpoints):
            path_text = str(raw_path)
            root, dropout = path_metadata(path_text)
            full_signature = checkpoint_signature(checkpoint)
            entries, indices, numel, unexpected = full_signature

            group = (root, dropout)
            by_group[group][full_signature] += 1
            signature_counts[full_signature] += 1
            representative_paths.setdefault(group, Path(path_text))

            # Confirm every expected parameter tensor exists and that the
            # selected five layers contain exactly 2,864 scalar values.
            param_keys = {entry[0] for entry in entries if isinstance(entry[0], str)}
            present_at_expected = all(
                f"module_list.{idx}.{field}" in param_keys
                for idx in EXPECTED_INDICES
                for field in ("weight", "bias")
            )
            if indices != EXPECTED_INDICES or numel != 2864 or not present_at_expected or unexpected:
                noncanonical_by_group[group] += 1

    print(f"\nTOTAL_RECORDS {total_records}")
    print(f"PATH_STATE_DICT_ALIGNMENT_WARNINGS {total_alignment_warnings}")
    print(f"UNIQUE_FULL_STATE_DICT_SIGNATURES {len(signature_counts)}")

    for group in sorted(by_group):
        root, dropout = group
        counts = by_group[group]
        group_records = sum(counts.values())
        print(f"\nGROUP root={root}; path_dropout={dropout}; records={group_records}")
        print(f"  noncanonical_records={noncanonical_by_group[group]}")
        for full_signature, count in counts.most_common():
            entries, indices, numel, unexpected = full_signature
            print(f"  signature_count={count}")
            print(f"  parameter_indices={indices}; parameter_numel={numel}")
            print(f"  keys_and_shapes={entries}")
            if unexpected:
                print(f"  unexpected_module_list_keys={unexpected}")

        rep = representative_paths[group]
        inspect_params_json(rep, f"root={root}; dropout={dropout}; trial={rep.name}")

    print("\nGLOBAL_SIGNATURE_COUNTS")
    for full_signature, count in signature_counts.most_common():
        entries, indices, numel, unexpected = full_signature
        print(f"  count={count}; indices={indices}; numel={numel}; signature={entries}")
        if unexpected:
            print(f"    unexpected_module_list_keys={unexpected}")

    print(f"\nTOTAL_NONCANONICAL_RECORDS {sum(noncanonical_by_group.values())}")
    del obj
    gc.collect()


if __name__ == "__main__":
    main()
