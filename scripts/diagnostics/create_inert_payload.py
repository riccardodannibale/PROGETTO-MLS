#!/usr/bin/env python3
"""Create deterministic inert synthetic bytes; NOT malware or the paper payload."""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path


def make_bytes(seed: int, size: int) -> bytes:
    out = bytearray()
    counter = 0
    seed_bytes = str(seed).encode("ascii")
    while len(out) < size:
        out.extend(hashlib.sha256(
            b"MLS-INERT-PAYLOAD-v1|" + seed_bytes + b"|" + counter.to_bytes(8, "big")
        ).digest())
        counter += 1
    return bytes(out[:size])


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--size-bytes", type=int, default=1_048_576)
    p.add_argument("--seed", type=int, default=20261218)
    a = p.parse_args()
    out = a.output.expanduser().resolve()
    if a.size_bytes < 1:
        p.error("--size-bytes must be positive")
    if out.exists():
        p.error("Refusing to overwrite: {}".format(out))
    out.parent.mkdir(parents=True, exist_ok=True)
    data = make_bytes(a.seed, a.size_bytes)
    out.write_bytes(data)
    print("Created inert synthetic bytes (not malware and not the paper payload).")
    print("Path: {}".format(out))
    print("Bytes: {}".format(len(data)))
    print("Seed: {}".format(a.seed))
    print("SHA256: {}".format(hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
