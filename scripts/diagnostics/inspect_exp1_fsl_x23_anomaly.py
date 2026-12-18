#!/usr/bin/env python3
"""Inspect repeat-level FSL UB results at X=22 and X=23.

No training is performed. The script checks the exact 690-row combined CSV
hash and complete (repeat, X) coverage, then prints repeat-level metrics,
descriptive quantiles, and repeat-matched X23-X22 differences.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import statistics
from pathlib import Path

EXPECTED_SHA256 = "a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d"
FIELDS = {"repeat", "X_hat", "X", "centroid", "nn"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def describe(values: list[float], *, threshold: float = 0.5, count_label: str = "n>0.5") -> str:
    ordered = sorted(values)
    q25 = statistics.quantiles(ordered, n=4, method="inclusive")[0]
    q75 = statistics.quantiles(ordered, n=4, method="inclusive")[2]
    return (
        f"mean={statistics.fmean(ordered):.4f}, sd={statistics.stdev(ordered):.4f}, "
        f"median={statistics.median(ordered):.4f}, "
        f"q25={q25:.4f}, q75={q75:.4f}, "
        f"min={min(ordered):.4f}, max={max(ordered):.4f}, "
        f"{count_label}={sum(v > threshold for v in ordered)}/30"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--skip-hash", action="store_true", help="skip pinned input SHA256 check")
    args = parser.parse_args()

    path = args.csv.expanduser().resolve()
    actual_hash = sha256_file(path)
    if not args.skip_hash and actual_hash != EXPECTED_SHA256:
        raise ValueError(f"CSV SHA256 mismatch: expected {EXPECTED_SHA256}, got {actual_hash}")

    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not FIELDS.issubset(reader.fieldnames):
            raise ValueError(f"Invalid CSV header: {reader.fieldnames}")
        rows = list(reader)

    if len(rows) != 690:
        raise ValueError(f"Expected 690 rows, found {len(rows)}")

    records: dict[tuple[int, int], dict[str, float]] = {}
    for row in rows:
        repeat_id, x_value, x_hat = int(row["repeat"]), int(row["X"]), int(row["X_hat"])
        if repeat_id not in range(30) or x_value not in range(1, 24) or x_hat != x_value:
            raise ValueError(f"Invalid repeat/X/X_hat: {row}")
        metrics = {"centroid": float(row["centroid"]), "nn": float(row["nn"])}
        if not all(math.isfinite(value) for value in metrics.values()):
            raise ValueError(f"Nonfinite metric: {row}")
        key = (repeat_id, x_value)
        if key in records:
            raise ValueError(f"Duplicate repeat/X row: {key}")
        records[key] = metrics

    expected = {(repeat_id, x_value) for repeat_id in range(30) for x_value in range(1, 24)}
    if set(records) != expected:
        raise ValueError("Combined CSV does not contain exact 30 x 23 coverage")

    print(f"PASS: {len(records)}/690 rows; SHA256 {actual_hash}")
    by_x: dict[int, list[dict[str, float]]] = {
        x_value: [records[(repeat_id, x_value)] for repeat_id in range(30)]
        for x_value in (22, 23)
    }

    for x_value in (22, 23):
        print(f"\nX={x_value}")
        for metric in ("centroid", "nn"):
            values = [row[metric] for row in by_x[x_value]]
            print(f"  {metric}: {describe(values)}")
        print("  repeat,centroid,nn")
        for repeat_id, row in enumerate(by_x[x_value]):
            print(f"  {repeat_id},{row['centroid']:.6f},{row['nn']:.6f}")

    for metric in ("centroid", "nn"):
        deltas = [
            records[(repeat_id, 23)][metric] - records[(repeat_id, 22)][metric]
            for repeat_id in range(30)
        ]
        print(f"\nPaired diagnostic delta X23-X22 ({metric}): {describe(deltas, threshold=0.0, count_label="n>0")}")

    print(
        "\nCaveat: X22/X23 repeat indices share NumPy train/test selections, "
        "but TensorFlow initialization and pseudo-payload RNG were not fixed. "
        "Paired deltas are diagnostic, not causal estimates."
    )


if __name__ == "__main__":
    main()
