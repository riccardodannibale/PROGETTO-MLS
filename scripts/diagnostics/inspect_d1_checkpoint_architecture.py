#!/usr/bin/env python3
"""Read-only inspection of one real D1 candidate checkpoint and its architecture metadata.

This script performs no training, vectorization, permutation, or file writes.
It loads the candidate GHRP pickle (mmap where supported), resolves one trial
path against the local raw hyp_fix/hyp_rand roots, inspects epoch checkpoint
keys/shapes, and reads the matching result.json config record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import torch


SPLITS = ("trainset", "valset", "testset")
CONFIG_KEYS = (
    "model::type",
    "model::channels_in",
    "model::i_dim",
    "model::h_dim",
    "model::o_dim",
    "model::nlin",
    "model::dropout",
    "model::use_bias",
    "dataset::name",
    "dataset::type",
    "dataset::channels",
    "dataset::image_size",
    "training::task",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def find_trial_dir(serialized_path: str | Path, roots: list[Path]) -> Path:
    basename = Path(serialized_path).name
    matches = [root / basename for root in roots if (root / basename).is_dir()]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one local raw trial for basename {basename!r}; "
            f"found {len(matches)}: {matches}"
        )
    return matches[0]


def find_checkpoint(trial_dir: Path, epoch: int) -> Path:
    candidates = [
        trial_dir / f"checkpoint_{epoch}" / "checkpoints",
        trial_dir / f"checkpoint_{epoch:06d}" / "checkpoints",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"No checkpoint file for epoch {epoch}; tried: "
        + ", ".join(str(p) for p in candidates)
    )


def iter_tensor_mappings(obj: Any, prefix: str = ""):
    if isinstance(obj, dict):
        tensor_items = {key: value for key, value in obj.items() if torch.is_tensor(value)}
        if tensor_items:
            yield prefix or "<root>", tensor_items
        for key, value in obj.items():
            if isinstance(value, dict):
                child = f"{prefix}.{key}" if prefix else str(key)
                yield from iter_tensor_mappings(value, child)


def choose_state_mapping(obj: Any):
    candidates = list(iter_tensor_mappings(obj))
    if not candidates:
        raise RuntimeError("No tensor mapping found in checkpoint payload.")
    # Prefer conventional state-dict names, then the largest tensor mapping.
    preferred = [
        item for item in candidates
        if item[0].lower().endswith(("state_dict", "model_state_dict", "model"))
    ]
    pool = preferred or candidates
    return max(pool, key=lambda item: sum(t.numel() for t in item[1].values()))


def read_epoch_record(result_path: Path, epoch: int) -> dict[str, Any]:
    records = []
    with result_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    for record in records:
        iteration = record.get("training_iteration", record.get("epoch"))
        try:
            if int(iteration) == epoch:
                return record
        except (TypeError, ValueError):
            pass
    if records:
        return records[-1]
    raise RuntimeError(f"No valid JSON records in {result_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path.home() / "data/modelxray/ghrp_zoos/stl10/dataset.pt",
    )
    parser.add_argument(
        "--hyp-fix-root",
        type=Path,
        default=Path.home()
        / "data/modelxray/ghrp_zoos/tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    )
    parser.add_argument(
        "--hyp-rand-root",
        type=Path,
        default=Path.home()
        / "data/modelxray/ghrp_zoos/tune_zoo_stl_small_hyperparameter_10_random_seeds",
    )
    parser.add_argument("--split", choices=SPLITS, default="trainset")
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--epoch", type=int, default=50)
    parser.add_argument("--no-mmap", action="store_true")
    args = parser.parse_args()

    dataset_path = args.dataset.expanduser().resolve()
    roots = [
        args.hyp_fix_root.expanduser().resolve(),
        args.hyp_rand_root.expanduser().resolve(),
    ]
    if not dataset_path.is_file():
        parser.error(f"Candidate dataset not found: {dataset_path}")
    if any(not root.is_dir() for root in roots):
        parser.error("Both local hyp_fix and hyp_rand roots must exist.")

    print(f"Candidate dataset: {dataset_path}")
    print(f"Dataset SHA256:    {sha256_file(dataset_path)}")
    print("Loading candidate GHRP metadata/state (read-only)...")
    try:
        dataset = torch.load(
            dataset_path,
            map_location="cpu",
            weights_only=False,
            mmap=not args.no_mmap,
        )
    except TypeError:
        dataset = torch.load(dataset_path, map_location="cpu", weights_only=False)

    if args.split not in dataset:
        raise KeyError(f"Split {args.split!r} absent; found keys {list(dataset)}")
    part = dataset[args.split]
    paths = getattr(part, "paths", None)
    epochs = getattr(part, "epochs", None)
    if paths is None or epochs is None:
        raise RuntimeError("Selected GHRP split has no paths/epochs metadata.")
    if len(paths) != len(epochs):
        raise RuntimeError(f"paths/epochs cardinality mismatch: {len(paths)} vs {len(epochs)}")
    if args.index < 0 or args.index >= len(paths):
        raise IndexError(f"--index must be in [0, {len(paths)-1}]")
    epoch = int(epochs[args.index])
    if epoch != args.epoch:
        raise RuntimeError(
            f"Selected sample at index {args.index} has epoch {epoch}, "
            f"not requested epoch {args.epoch}. Select another --index."
        )

    serialized_path = paths[args.index]
    trial_dir = find_trial_dir(serialized_path, roots)
    checkpoint_path = find_checkpoint(trial_dir, epoch)
    result_path = trial_dir / "result.json"

    print(f"Split/index:       {args.split}/{args.index}")
    print(f"Serialized path:   {serialized_path}")
    print(f"Local trial:       {trial_dir}")
    print(f"Epoch:             {epoch}")
    print(f"Checkpoint:        {checkpoint_path}")
    print(f"Checkpoint SHA256: {sha256_file(checkpoint_path)}")

    record = read_epoch_record(result_path, epoch)
    config = record.get("config", {}) if isinstance(record, dict) else {}
    print("\n=== MODEL CONFIG (selected keys) ===")
    if isinstance(config, dict):
        for key in CONFIG_KEYS:
            if key in config:
                print(f"{key}: {config[key]}")
        print(f"All config keys: {sorted(config.keys())}")
    else:
        print("No config mapping found in selected result.json record.")

    print("\n=== CHECKPOINT PAYLOAD ===")
    payload = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    if isinstance(payload, dict):
        print(f"Top-level keys: {sorted(str(k) for k in payload.keys())}")
    else:
        print(f"Payload type: {type(payload).__name__}")

    state_name, state = choose_state_mapping(payload)
    print(f"Selected tensor mapping: {state_name}")
    total = sum(t.numel() for t in state.values())
    print(f"Tensor entries: {len(state)}; total elements: {total}")
    print("State keys / shapes / dtypes:")
    for key, tensor in state.items():
        print(f"  {key}: shape={tuple(tensor.shape)}, dtype={tensor.dtype}, numel={tensor.numel()}")

    params_file = trial_dir / "params.json"
    if params_file.is_file():
        try:
            params = json.loads(params_file.read_text(encoding="utf-8"))
            print("\n=== PARAMS.JSON MODEL KEYS ===")
            for key, value in params.items():
                if key.startswith(("model::", "dataset::", "training::task")):
                    print(f"{key}: {value}")
        except (OSError, json.JSONDecodeError):
            print("params.json present but unreadable as JSON.")

    print("\nREAD-ONLY INSPECTION COMPLETE: no model was instantiated, no logits computed, no files written.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
