#!/usr/bin/env python3
"""Verify, merge, and summarize the three process-isolated Exp1 FSL UB CSVs.

This script does not train models. It checks the three known input CSV hashes
and their manifests, validates the 23 x 30 repeat/severity grid, writes one
690-row CSV, and emits descriptive per-severity summaries.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

FIELDS = ["repeat", "X_hat", "X", "centroid", "nn"]
EXPECTED = [
    {
        "label": "X=1",
        "x_values": [1],
        "rows": 30,
        "sha256": "366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6",
    },
    {
        "label": "X=2..22",
        "x_values": list(range(2, 23)),
        "rows": 630,
        "sha256": "8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5",
    },
    {
        "label": "X=23",
        "x_values": [23],
        "rows": 30,
        "sha256": "178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d",
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_and_validate(directory: Path, expected: dict) -> tuple[list[dict[str, str]], dict]:
    directory = directory.expanduser().resolve()
    csv_path = directory / "fsl_osl.csv"
    manifest_path = directory / "manifest.json"
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV mancante: {csv_path}")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest mancante: {manifest_path}")

    actual_sha = sha256_file(csv_path)
    if actual_sha != expected["sha256"]:
        raise ValueError(
            f"{expected['label']}: SHA256 CSV non corrispondente; "
            f"atteso {expected['sha256']}, trovato {actual_sha}"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise ValueError(f"{expected['label']}: manifest status={manifest.get('status')!r}")
    if manifest.get("n_rows") != expected["rows"]:
        raise ValueError(
            f"{expected['label']}: n_rows manifest={manifest.get('n_rows')}, "
            f"atteso {expected['rows']}"
        )
    if manifest.get("x_values") != expected["x_values"]:
        raise ValueError(
            f"{expected['label']}: x_values manifest non corrispondenti: "
            f"{manifest.get('x_values')}"
        )
    if manifest.get("repeat_ids") != list(range(30)):
        raise ValueError(f"{expected['label']}: repeat_ids manifest non sono 0..29")
    if manifest.get("combined_csv_sha256") != expected["sha256"]:
        raise ValueError(f"{expected['label']}: hash nel manifest non corrispondente")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError(f"{expected['label']}: header CSV non valido: {reader.fieldnames}")
        rows = list(reader)

    if len(rows) != expected["rows"]:
        raise ValueError(
            f"{expected['label']}: attese {expected['rows']} righe CSV, trovate {len(rows)}"
        )

    expected_pairs = {
        (repeat_id, x_value)
        for repeat_id in range(30)
        for x_value in expected["x_values"]
    }
    observed_pairs = set()
    for row in rows:
        try:
            repeat_id = int(row["repeat"])
            x_hat = int(row["X_hat"])
            x_value = int(row["X"])
            centroid = float(row["centroid"])
            nn = float(row["nn"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{expected['label']}: riga CSV non valida: {row}") from exc
        if x_value != x_hat or x_value not in expected["x_values"]:
            raise ValueError(f"{expected['label']}: X/X_hat inattesi: {row}")
        if repeat_id not in range(30):
            raise ValueError(f"{expected['label']}: repeat fuori range: {row}")
        if not math.isfinite(centroid) or not math.isfinite(nn):
            raise ValueError(f"{expected['label']}: metrica non finita: {row}")
        pair = (repeat_id, x_value)
        if pair in observed_pairs:
            raise ValueError(f"{expected['label']}: coppia repeat×X duplicata: {pair}")
        observed_pairs.add(pair)

    if observed_pairs != expected_pairs:
        missing = sorted(expected_pairs - observed_pairs)[:10]
        extra = sorted(observed_pairs - expected_pairs)[:10]
        raise ValueError(
            f"{expected['label']}: copertura incompleta; mancanti={missing}, extra={extra}"
        )
    return rows, {
        "directory": str(directory),
        "csv_path": str(csv_path),
        "manifest_path": str(manifest_path),
        "csv_sha256": actual_sha,
        "rows": len(rows),
        "x_values": expected["x_values"],
        "workers": len(manifest.get("jobs", [])),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x1-dir", type=Path, required=True)
    parser.add_argument("--x2-22-dir", type=Path, required=True)
    parser.add_argument("--x23-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="sovrascrive gli output esistenti")
    args = parser.parse_args()

    directories = [args.x1_dir, args.x2_22_dir, args.x23_dir]
    all_rows: list[dict[str, str]] = []
    inputs = []
    for directory, expected in zip(directories, EXPECTED):
        rows, input_record = read_and_validate(directory, expected)
        all_rows.extend(rows)
        inputs.append(input_record)
        print(f"PASS {expected['label']}: {len(rows)} righe; SHA256 verificato")

    all_rows.sort(key=lambda row: (int(row["X"]), int(row["repeat"])))
    expected_pairs = {
        (repeat_id, x_value)
        for repeat_id in range(30)
        for x_value in range(1, 24)
    }
    observed_pairs = {(int(row["repeat"]), int(row["X"])) for row in all_rows}
    if len(all_rows) != 690 or observed_pairs != expected_pairs:
        raise RuntimeError("La griglia complessiva non è esattamente 23 severità × 30 repeat")

    summary = []
    for x_value in range(1, 24):
        group = [row for row in all_rows if int(row["X"]) == x_value]
        record = {"X": x_value, "n": len(group)}
        for metric in ("centroid", "nn"):
            values = [float(row[metric]) for row in group]
            record[f"{metric}_mean"] = statistics.fmean(values)
            record[f"{metric}_sd"] = statistics.stdev(values) if len(values) > 1 else 0.0
            record[f"{metric}_median"] = statistics.median(values)
            record[f"{metric}_min"] = min(values)
            record[f"{metric}_max"] = max(values)
        summary.append(record)

    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    output_paths = [
        out_dir / "fsl_osl_full_grid_690rows.csv",
        out_dir / "fsl_osl_summary_by_x.csv",
        out_dir / "summary_manifest.json",
    ]
    existing = [path for path in output_paths if path.exists()]
    if existing and not args.force:
        raise FileExistsError(
            "Output già esistenti; scegliere una nuova --out-dir oppure usare --force: "
            + ", ".join(str(path) for path in existing)
        )

    combined_path, summary_path, manifest_path = output_paths
    with combined_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(all_rows)

    summary_fields = [
        "X", "n",
        "centroid_mean", "centroid_sd", "centroid_median", "centroid_min", "centroid_max",
        "nn_mean", "nn_sd", "nn_median", "nn_min", "nn_max",
    ]
    with summary_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    manifest = {
        "status": "complete",
        "experiment": "Exp1 FSL UB, OSL 100x100",
        "n_rows": len(all_rows),
        "x_values": list(range(1, 24)),
        "repeat_ids": list(range(30)),
        "inputs": inputs,
        "combined_csv": str(combined_path),
        "combined_csv_sha256": sha256_file(combined_path),
        "summary_csv": str(summary_path),
        "summary_csv_sha256": sha256_file(summary_path),
        "summary_statistics": "per-X descriptive mean, sample SD, median, min, max for centroid and nn",
        "caveats": [
            "MODELXRAY_PAYLOAD_FILE unset: upstream pseudo-random default payload, not the paper's real payload.",
            "TensorFlow initialization and payload RNG are not fixed; this is not bitwise replay.",
            "D1 root/epoch provenance remains provisional; actual UB epoch counts are not established.",
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"COMPLETE: {len(all_rows)}/690 righe; copertura X=1..23 × repeat=0..29")
    print(f"CSV combinato: {combined_path}")
    print(f"CSV summary: {summary_path}")
    print(f"Manifest: {manifest_path}")
    print(f"SHA256 combined: {manifest['combined_csv_sha256']}")
    print("\nRiepilogo descrittivo per severità:")
    for row in summary:
        print(
            f"X={row['X']:2d} n={row['n']:2d} | "
            f"centroid={row['centroid_mean']:.4f} ± {row['centroid_sd']:.4f} | "
            f"nn={row['nn_mean']:.4f} ± {row['nn_sd']:.4f}"
        )


if __name__ == "__main__":
    main()
