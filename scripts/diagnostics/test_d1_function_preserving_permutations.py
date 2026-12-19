#!/usr/bin/env python3
"""Validate D1 hidden-unit permutations with functional and exact invariants.

Loads stored state_dicts from trusted preprocessed stl10/dataset.pt, tests a
checkpoint-compatible CNN in eval mode on deterministic synthetic inputs,
checks the global multiset of float32 parameter bit patterns, and verifies
that applying inverse permutations restores each state_dict byte-for-byte.

No raw checkpoint files are opened, no model is trained, and no data is
downloaded. This is an operator unit test, not a steganalysis experiment.
"""
from __future__ import annotations

import copy
import hashlib
import re
from pathlib import Path
from typing import Dict

import numpy as np
import torch
import torch.nn as nn

ROOT = Path.home() / "data" / "modelxray" / "ghrp_zoos"
CANDIDATE = ROOT / "stl10" / "dataset.pt"
SPLITS = ("trainset", "valset", "testset")
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
ROOT_PATTERN = re.compile("|".join(re.escape(x) for x in SOURCE_ROOTS))
DROPOUT_RE = re.compile(r"model::dropout=([^,]+)")
NLIN_RE = re.compile(r"model::nlin=([^,]+)")
DEVICE = torch.device("cpu")
ATOL = 1e-5
RTOL = 1e-4


class CheckpointCompatibleCNN(nn.Module):
    """CNN whose parameter keys match the stored D1 state_dict indices."""

    def __init__(self, nlin: str):
        super().__init__()
        activations = {
            "relu": nn.ReLU,
            "tanh": nn.Tanh,
            "gelu": nn.GELU,
            "sigmoid": nn.Sigmoid,
        }
        if nlin not in activations:
            raise ValueError(f"Unsupported activation in trial path: {nlin}")

        self.module_list = nn.ModuleList(
            [
                nn.Conv2d(3, 8, kernel_size=5),
                nn.MaxPool2d(2, 2),
                activations[nlin](),
                nn.Conv2d(8, 6, kernel_size=5),
                nn.MaxPool2d(2, 2),
                activations[nlin](),
                nn.Conv2d(6, 4, kernel_size=2),
                activations[nlin](),
                nn.Flatten(),
                nn.Linear(3 * 3 * 4, 20),
                activations[nlin](),
                nn.Linear(20, 10),
            ]
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for layer in self.module_list:
            x = layer(x)
        return x


def metadata(path_text: str):
    root_match = ROOT_PATTERN.search(path_text)
    dropout_match = DROPOUT_RE.search(path_text)
    nlin_match = NLIN_RE.search(path_text)
    if not (root_match and dropout_match and nlin_match):
        raise ValueError(f"Required path metadata missing: {path_text}")
    return root_match.group(0), dropout_match.group(1), nlin_match.group(1)


def collect_representatives(dataset: dict):
    found = {}
    for split_name in SPLITS:
        split = dataset.get(split_name)
        if split is None:
            continue
        paths = list(getattr(split, "paths", []) or [])
        checkpoints = list(getattr(split, "data_in", []) or [])
        if len(paths) != len(checkpoints):
            raise RuntimeError(
                f"{split_name}: path/state_dict count mismatch "
                f"({len(paths)} vs {len(checkpoints)})"
            )
        for path, state_dict in zip(paths, checkpoints):
            root, dropout, nlin = metadata(str(path))
            key = (root, dropout)
            found.setdefault(key, (str(path), nlin, state_dict))
    expected = {(root, d) for root in SOURCE_ROOTS for d in ("0", "0.5")}
    missing = expected - set(found)
    if missing:
        raise RuntimeError(f"Missing representative groups: {sorted(missing)}")
    return found


def make_permutations(seed: int):
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    return {
        "conv1": torch.randperm(8, generator=generator),
        "conv2": torch.randperm(6, generator=generator),
        "conv3": torch.randperm(4, generator=generator),
        "fc1": torch.randperm(20, generator=generator),
    }


def inverse_permutations(perms):
    return {name: torch.argsort(index) for name, index in perms.items()}


def identity_permutations():
    return {
        "conv1": torch.arange(8),
        "conv2": torch.arange(6),
        "conv3": torch.arange(4),
        "fc1": torch.arange(20),
    }


def make_case_permutations(all_perms):
    cases = {"all_hidden": all_perms}
    for name in ("conv1", "conv2", "conv3", "fc1"):
        one = identity_permutations()
        one[name] = all_perms[name]
        cases[f"{name}_only"] = one
    return cases


def permute_state_dict(state_dict: Dict[str, torch.Tensor], perms):
    p1 = perms["conv1"]
    p2 = perms["conv2"]
    p3 = perms["conv3"]
    p4 = perms["fc1"]

    result = copy.deepcopy(state_dict)

    result["module_list.0.weight"] = state_dict["module_list.0.weight"].index_select(0, p1)
    result["module_list.0.bias"] = state_dict["module_list.0.bias"].index_select(0, p1)

    result["module_list.3.weight"] = (
        state_dict["module_list.3.weight"].index_select(0, p2).index_select(1, p1)
    )
    result["module_list.3.bias"] = state_dict["module_list.3.bias"].index_select(0, p2)

    result["module_list.6.weight"] = (
        state_dict["module_list.6.weight"].index_select(0, p3).index_select(1, p2)
    )
    result["module_list.6.bias"] = state_dict["module_list.6.bias"].index_select(0, p3)

    # nn.Flatten uses channel-major NCHW order. Each of the 4 conv3 channels
    # contributes a contiguous 3x3=9 feature block to the FC1 input.
    fc1_weight = state_dict["module_list.9.weight"].reshape(20, 4, 9)
    fc1_weight = fc1_weight.index_select(1, p3).reshape(20, 36)
    fc1_weight = fc1_weight.index_select(0, p4)
    result["module_list.9.weight"] = fc1_weight
    result["module_list.9.bias"] = state_dict["module_list.9.bias"].index_select(0, p4)

    # Preserve the fixed 10-way output semantics; only reindex hidden inputs.
    result["module_list.11.weight"] = state_dict["module_list.11.weight"].index_select(1, p4)
    result["module_list.11.bias"] = state_dict["module_list.11.bias"].clone()
    return result


def schema_signature(state_dict):
    return {
        key: (tuple(value.shape), value.dtype, value.numel())
        for key, value in state_dict.items()
        if torch.is_tensor(value)
    }


def float32_multiset_sha256(state_dict) -> str:
    """Hash sorted uint32 bit patterns of all float32 entries in the state_dict."""
    pieces = []
    for key in sorted(state_dict):
        value = state_dict[key]
        if torch.is_tensor(value) and value.dtype == torch.float32:
            bits = value.detach().cpu().contiguous().numpy().view(np.uint32).reshape(-1)
            pieces.append(bits)
    if not pieces:
        raise RuntimeError("No float32 tensors found in state_dict")
    merged = np.concatenate(pieces)
    merged.sort()
    return hashlib.sha256(merged.tobytes()).hexdigest()


def exact_state_dict_bytes_equal(left, right) -> bool:
    if list(left.keys()) != list(right.keys()):
        return False
    for key in left:
        a, b = left[key], right[key]
        if torch.is_tensor(a) and torch.is_tensor(b):
            if a.shape != b.shape or a.dtype != b.dtype:
                return False
            if a.detach().cpu().contiguous().numpy().tobytes() != b.detach().cpu().contiguous().numpy().tobytes():
                return False
        elif a != b:
            return False
    return True


def compare_outputs(model, original_state, permuted_state, x):
    model.load_state_dict(original_state, strict=True)
    model.eval()
    with torch.inference_mode():
        baseline = model(x).clone()

    model.load_state_dict(permuted_state, strict=True)
    model.eval()
    with torch.inference_mode():
        changed = model(x).clone()

    diff = (baseline - changed).abs()
    max_abs = float(diff.max().item())
    allclose = bool(torch.allclose(baseline, changed, atol=ATOL, rtol=RTOL))
    classes_identical = bool(torch.equal(baseline.argmax(dim=1), changed.argmax(dim=1)))
    return max_abs, allclose, classes_identical


def main() -> None:
    print("D1 function-preserving permutation validation")
    print(f"CANDIDATE {CANDIDATE}")
    print(f"DEVICE {DEVICE}; ATOL={ATOL}; RTOL={RTOL}")
    print("Stored state_dicts only; synthetic inputs; eval mode; no training.")

    if not CANDIDATE.is_file():
        raise FileNotFoundError(CANDIDATE)
    dataset = torch.load(CANDIDATE, map_location="cpu", weights_only=False)
    if not isinstance(dataset, dict):
        raise TypeError(f"Expected dict root, got {type(dataset).__name__}")

    representatives = collect_representatives(dataset)
    x_generator = torch.Generator(device="cpu")
    x_generator.manual_seed(20261219)
    x = torch.randn((8, 3, 28, 28), generator=x_generator, device=DEVICE)

    total_checks = 0
    failed_checks = 0
    for (root, dropout), (path, nlin, original_state) in sorted(representatives.items()):
        print(f"\nMODEL root={root}; dropout={dropout}; nlin={nlin}")
        print(f"  trial={Path(path).name}")

        model = CheckpointCompatibleCNN(nlin=nlin).to(DEVICE).eval()
        model.load_state_dict(original_state, strict=True)
        original_schema = schema_signature(original_state)
        original_multiset_hash = float32_multiset_sha256(original_state)
        seed = 20261219 + len(root) + int(float(dropout) * 10)
        permutations = make_permutations(seed)

        for case_name, case_perms in make_case_permutations(permutations).items():
            permuted_state = permute_state_dict(original_state, case_perms)

            schema_ok = schema_signature(permuted_state) == original_schema
            multiset_hash = float32_multiset_sha256(permuted_state)
            multiset_ok = multiset_hash == original_multiset_hash

            inverse_state = permute_state_dict(
                permuted_state,
                inverse_permutations(case_perms),
            )
            roundtrip_ok = exact_state_dict_bytes_equal(original_state, inverse_state)

            max_abs, allclose, classes_identical = compare_outputs(
                model, original_state, permuted_state, x
            )
            passed = (
                schema_ok
                and multiset_ok
                and roundtrip_ok
                and allclose
                and classes_identical
            )
            total_checks += 1
            if not passed:
                failed_checks += 1

            print(
                f"  case={case_name}; max_abs_error={max_abs:.9g}; "
                f"logits_allclose={allclose}; classes_identical={classes_identical}; "
                f"schema_unchanged={schema_ok}; bitpattern_multiset_unchanged={multiset_ok}; "
                f"inverse_roundtrip_byte_exact={roundtrip_ok}"
            )

    print(f"\nSUMMARY checks={total_checks}; failures={failed_checks}")
    print(f"FUNCTION_PRESERVING_TEST={'PASS' if failed_checks == 0 else 'FAIL'}")
    del dataset


if __name__ == "__main__":
    main()
