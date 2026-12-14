#!/usr/bin/env python3
"""Exercise the pinned upstream GF implementation with inert synthetic float32 values.

This is an implementation smoke test, not a steganalysis experiment or paper result.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--n-weights", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261214)
    args = parser.parse_args()

    upstream_root = args.upstream_root.expanduser().resolve()
    if not (upstream_root / "model_xray" / "procedures" / "image_rep_procs.py").is_file():
        raise FileNotFoundError(f"Model X-Ray source not found under {upstream_root}")

    sys.path.insert(0, str(upstream_root))
    from model_xray.procedures.image_rep_procs import _grayscale_fourpart

    rng = np.random.default_rng(args.seed)
    synthetic_weights = rng.standard_normal(args.n_weights).astype(np.float32)
    gf = _grayscale_fourpart(synthetic_weights)

    if gf.ndim != 3 or gf.shape[0] != 1:
        raise AssertionError(f"Expected shape (1, H, W), received {gf.shape}")
    if gf.dtype != np.uint8:
        raise AssertionError(f"Expected uint8 GF image, received {gf.dtype}")
    if gf.shape[1] != gf.shape[2]:
        raise AssertionError(f"Expected square GF image, received {gf.shape[1:]}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(gf[0]).save(args.output)

    print(f"upstream_root={upstream_root}")
    print(f"seed={args.seed}")
    print(f"input_shape={synthetic_weights.shape}")
    print(f"input_dtype={synthetic_weights.dtype}")
    print(f"gf_shape={gf.shape}")
    print(f"gf_dtype={gf.dtype}")
    print(f"gf_min={int(gf.min())}")
    print(f"gf_max={int(gf.max())}")
    print(f"output={args.output.resolve()}")
    print("RESULT=PASS (synthetic GF smoke test only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
