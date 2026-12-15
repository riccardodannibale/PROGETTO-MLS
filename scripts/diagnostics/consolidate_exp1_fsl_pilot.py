#!/usr/bin/env python3
"""Consolidate the already validated repeat-0 Exp 1 FSL UB CSV fragments.

This utility does not rerun training. It validates each source fragment, joins
X=1..23 into one CSV, and writes a JSON manifest with SHA256 provenance.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

UPSTREAM_COMMIT = "a880e332f556fc71faf8d3753931005d5d019339"
WEIGHTS_SHA256 = "21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b"
EXPECTED_FIELDS = {"repeat", "X_hat", "X", "centroid", "nn"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"CSV sorgente non trovato: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"CSV senza intestazione: {path}")
        missing = EXPECTED_FIELDS - set(reader.fieldnames)
        if missing:
            raise ValueError(f"{path}: colonne mancanti {sorted(missing)}")
        rows = list(reader)
    return rows


def validate_row(row: dict[str, str], *, expected_x: int, source: Path) -> None:
    try:
        repeat = int(row["repeat"])
        x_hat = int(row["X_hat"])
        x = int(row["X"])
        centroid = float(row["centroid"])
        nn = float(row["nn"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{source}: riga non numerica per X={expected_x}: {row}") from exc

    if repeat != 0:
        raise ValueError(f"{source}: atteso repeat=0, trovato {repeat}")
    if x != expected_x or x_hat != expected_x:
        raise ValueError(
            f"{source}: atteso X_hat=X={expected_x}, trovato X_hat={x_hat}, X={x}"
        )
    if not math.isfinite(centroid) or not math.isfinite(nn):
        raise ValueError(f"{source}: metrica non finita per X={expected_x}")


def source_map(data_root: Path) -> list[tuple[str, Path, set[int]]]:
    entries: list[tuple[str, Path, set[int]]] = [
        (
            "continuous_partial_X1_18",
            data_root / "exp1_fsl_ub_cpu_x1-23_single_repeat_correct" / "fsl_osl.csv",
            set(range(1, 19)),
        )
    ]
    for x in range(19, 23):
        entries.append(
            (
                f"isolated_X{x}",
                data_root / "exp1_fsl_ub_cpu_missing_x19-22" / f"X{x}" / "fsl_osl.csv",
                {x},
            )
        )
    entries.append(
        (
            "isolated_X23",
            data_root / "exp1_fsl_ub_cpu_x1-23_single_repeat" / "fsl_osl.csv",
            {23},
        )
    )
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path.home() / "data" / "modelxray",
        help="Directory containing the previously generated Exp 1 output folders.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.home() / "data" / "modelxray" / "exp1_fsl_ub_repeat0_allx",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow replacing the consolidated CSV and manifest.",
    )
    args = parser.parse_args()

    data_root = args.data_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    csv_out = output_dir / "fsl_osl.csv"
    manifest_out = output_dir / "manifest.json"

    if not args.force and (csv_out.exists() or manifest_out.exists()):
        raise FileExistsError(
            f"Output già esistente in {output_dir}; usa --force solo dopo averne fatto backup."
        )

    combined: dict[int, dict[str, str]] = {}
    source_records: list[dict[str, Any]] = []

    for label, path, expected_xs in source_map(data_root):
        rows = read_csv(path)
        got_xs = []
        for row in rows:
            x = int(row["X"])
            validate_row(row, expected_x=x, source=path)
            got_xs.append(x)

        if set(got_xs) != expected_xs or len(got_xs) != len(expected_xs):
            raise ValueError(
                f"{label}: attesi X={sorted(expected_xs)}, trovati X={sorted(got_xs)}"
            )

        for row in rows:
            x = int(row["X"])
            if x in combined:
                raise ValueError(f"Duplicato X={x} tra i CSV sorgente")
            combined[x] = row

        source_records.append(
            {
                "label": label,
                "path": str(path.resolve()),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "rows": len(rows),
                "x_values": sorted(got_xs),
            }
        )
        print(f"PASS {label}: {len(rows)} riga/e, X={sorted(got_xs)}")

    expected_all = set(range(1, 24))
    got_all = set(combined)
    if got_all != expected_all:
        raise ValueError(
            f"Copertura X incompleta: mancanti={sorted(expected_all-got_all)}, "
            f"extra={sorted(got_all-expected_all)}"
        )

    ordered_rows = [combined[x] for x in range(1, 24)]
    output_dir.mkdir(parents=True, exist_ok=True)
    with csv_out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["repeat", "X_hat", "X", "centroid", "nn"]
        )
        writer.writeheader()
        writer.writerows(ordered_rows)

    manifest = {
        "status": "validated_one_repeat_all_x_pilot",
        "description": (
            "Exp 1 FSL OSL UB pilot: repeat 0, X=1..23, consolidated from "
            "one continuous partial process and separate per-X processes."
        ),
        "upstream_repository": "danigil/ModelXRay",
        "upstream_ref": "rev",
        "upstream_commit": UPSTREAM_COMMIT,
        "weights_sha256": WEIGHTS_SHA256,
        "protocol": {
            "method": "fsl",
            "model_arch": "osl_siamese_cnn",
            "mode": "ub",
            "imsize": 100,
            "repeat": 0,
            "x_values": list(range(1, 24)),
            "cli_seed": 0,
            "payload": "uniform pseudo-random default; no real payload file configured",
            "device": "CPU",
        },
        "caveats": [
            "This is one repeat only, not the 30-repeat paper-scale experiment.",
            "X=1..18 came from one continuous process; X=19..23 came from separate processes.",
            "The CLI seed recreates NumPy train/test row selection, but TensorFlow RNG is not seeded in the pinned source.",
            "The pseudo-random payload RNG is also unseeded; model initializations and payload byte draws are not bitwise reproducible across processes.",
            "The D1 population is a best-supported reconstruction, not author-confirmed exact provenance.",
            "The upstream runner caught a TensorFlow OOM at X=23 in the continuous process; the missing X values were subsequently obtained in fresh processes.",
            "Do not interpret the single-repeat metrics as detector-performance conclusions.",
        ],
        "sources": source_records,
        "output": {
            "csv": str(csv_out),
            "rows": len(ordered_rows),
            "x_values": list(range(1, 24)),
            "sha256": sha256_file(csv_out),
        },
    }
    manifest_out.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"\nConsolidated CSV: {csv_out}")
    print(f"Manifest: {manifest_out}")
    print(f"Rows: {len(ordered_rows)}; X=1..23 coverage: PASS")
    print(f"CSV SHA256: {manifest['output']['sha256']}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
