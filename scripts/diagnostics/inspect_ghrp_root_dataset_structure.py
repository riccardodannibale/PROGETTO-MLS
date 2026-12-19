#!/usr/bin/env python3
"""Inspect metadata structure of trusted local GHRP source .pt datasets.

This script deserializes PyTorch pickle files. Use it only with trusted local
GHRP artifacts from the expected project directory. It reports object types,
attribute names, lengths and tensor shapes only; it does not print tensor
values, vectorize model weights, train models, or download data.
"""
from __future__ import annotations

import gc
from pathlib import Path
from typing import Any

import torch

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
RELATIVE_FILES = (
    Path("tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt"),
    Path("tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt"),
)
SPLITS = ("trainset", "valset", "testset")


def safe_len(value: Any) -> str:
    try:
        return str(len(value))
    except Exception:
        return "n/a"


def describe_value(name: str, value: Any, indent: str = "    ") -> None:
    cls = type(value).__name__
    if torch.is_tensor(value):
        print(f"{indent}{name}: {cls}; shape={tuple(value.shape)}; dtype={value.dtype}")
        return

    if isinstance(value, dict):
        keys = list(value.keys())
        preview = ", ".join(str(key) for key in keys[:12])
        suffix = ", ..." if len(keys) > 12 else ""
        print(f"{indent}{name}: dict; len={len(value)}; keys=[{preview}{suffix}]")
        return

    if isinstance(value, (list, tuple)):
        first = type(value[0]).__name__ if value else "empty"
        detail = ""
        if value and torch.is_tensor(value[0]):
            detail = f"; first_shape={tuple(value[0].shape)}; first_dtype={value[0].dtype}"
        elif value and isinstance(value[0], dict):
            keys = list(value[0].keys())
            detail = f"; first_keys={keys[:10]}"
        print(f"{indent}{name}: {cls}; len={len(value)}; first_type={first}{detail}")
        return

    if hasattr(value, "__dict__"):
        keys = list(vars(value).keys())
        preview = ", ".join(keys[:12])
        suffix = ", ..." if len(keys) > 12 else ""
        print(f"{indent}{name}: {cls}; attrs=[{preview}{suffix}]")
        return

    print(f"{indent}{name}: {cls}; len={safe_len(value)}")


def inspect(path: Path) -> None:
    print()
    print(f"FILE {path.relative_to(ROOT)}")
    if not path.is_file():
        print("  MISSING")
        return

    print(f"  SIZE {path.stat().st_size} bytes")
    obj = torch.load(path, map_location="cpu", weights_only=False)
    print(f"  ROOT_TYPE {type(obj).__name__}")

    if not isinstance(obj, dict):
        describe_value("root", obj, "  ")
        del obj
        gc.collect()
        return

    print(f"  ROOT_KEYS {list(obj.keys())}")
    for split_name in SPLITS:
        split = obj.get(split_name)
        if split is None:
            print(f"  {split_name}: MISSING")
            continue

        print(f"  {split_name}: type={type(split).__name__}; len={safe_len(split)}")
        if isinstance(split, dict):
            for key, value in list(split.items())[:30]:
                describe_value(str(key), value, "    ")
        elif hasattr(split, "__dict__"):
            for key, value in list(vars(split).items())[:30]:
                describe_value(key, value, "    ")
        elif isinstance(split, (list, tuple)) and split:
            describe_value("first_item", split[0], "    ")

    del obj
    gc.collect()


def main() -> None:
    print("GHRP source .pt structure audit (metadata only; no tensor values)")
    print(f"ROOT {ROOT}")
    print("Only use on trusted local GHRP project artifacts.")
    for relative in RELATIVE_FILES:
        inspect(ROOT / relative)


if __name__ == "__main__":
    main()
