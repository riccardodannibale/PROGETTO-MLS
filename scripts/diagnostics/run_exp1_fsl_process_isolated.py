#!/usr/bin/env python3
"""Run the pinned upstream FSL function in isolated CPU processes.

The upstream run_fsl function is imported and called unchanged. This driver
restores the NumPy Generator state at the start of each repeat chunk so that
the train/test row selections match one continuous upstream run with the same
seed. A fresh process per (X, repeat chunk) bounds TensorFlow process lifetime.

TensorFlow initialization and the upstream random pseudo-payload remain
unseeded, just as in the pinned upstream source. This is process isolation,
not bitwise replay.
"""
from __future__ import annotations

import argparse
import csv
import copy
import hashlib
import importlib.util
import json
import math
import os
import resource
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

UPSTREAM_COMMIT = "a880e332f556fc71faf8d3753931005d5d019339"
WEIGHTS_SHA256 = "21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b"
FIELDS = ["repeat", "X_hat", "X", "centroid", "nn"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, obj: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def git_head(upstream: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(upstream), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def make_split_schedule(n_models: int, n_repeats: int, chunk_size: int, seed: int):
    """Match run_fsl's exact sequence of train/test choices."""
    rng = np.random.default_rng(seed)
    chunks = []
    split_hashes = []
    all_indices = np.arange(n_models)

    for start in range(0, n_repeats, chunk_size):
        state = copy.deepcopy(rng.bit_generator.state)
        count = min(chunk_size, n_repeats - start)
        chunk_hashes = []
        for repeat in range(start, start + count):
            train_idx = rng.choice(n_models, size=6, replace=False)
            test_idx = rng.choice(
                np.setdiff1d(all_indices, train_idx),
                size=min(300, n_models - 6),
                replace=False,
            )
            h = hashlib.sha256()
            h.update(np.asarray(train_idx, dtype="<i8").tobytes())
            h.update(b"\0")
            h.update(np.asarray(test_idx, dtype="<i8").tobytes())
            digest = h.hexdigest()
            split_hashes.append({"repeat": repeat, "sha256": digest})
            chunk_hashes.append(digest)

        chunks.append({
            "repeat_start": start,
            "repeat_count": count,
            "rng_state": state,
            "split_sha256": chunk_hashes,
        })
    return chunks, split_hashes


class SplitAuditGenerator:
    """Proxy for the exact Generator used by run_fsl; audits its two choice calls per repeat."""

    def __init__(self, generator, expected_hashes: list[str]):
        self.generator = generator
        self.expected_hashes = expected_hashes
        self.pending_train = None
        self.observed_hashes: list[str] = []

    def choice(self, *args, **kwargs):
        values = self.generator.choice(*args, **kwargs)
        if self.pending_train is None:
            self.pending_train = np.asarray(values, dtype="<i8")
        else:
            h = hashlib.sha256()
            h.update(self.pending_train.tobytes())
            h.update(b"\0")
            h.update(np.asarray(values, dtype="<i8").tobytes())
            self.observed_hashes.append(h.hexdigest())
            self.pending_train = None
        return values


def validate_csv(path: Path, *, expected_repeats: list[int], expected_x: int) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"CSV mancante: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError(f"Header CSV non valido in {path}: {reader.fieldnames}")
        rows = list(reader)
    if len(rows) != len(expected_repeats):
        raise ValueError(f"{path}: attese {len(expected_repeats)} righe, trovate {len(rows)}")
    got_repeats = sorted(int(r["repeat"]) for r in rows)
    if got_repeats != sorted(expected_repeats):
        raise ValueError(f"{path}: repeat attesi {expected_repeats}, trovati {got_repeats}")
    for row in rows:
        if int(row["X"]) != expected_x or int(row["X_hat"]) != expected_x:
            raise ValueError(f"{path}: X_hat/X non corrispondono a {expected_x}: {row}")
        if not math.isfinite(float(row["centroid"])) or not math.isfinite(float(row["nn"])):
            raise ValueError(f"{path}: metrica non finita: {row}")
    return rows


def worker(config_path: Path) -> int:
    worker_started = time.monotonic()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    upstream = Path(cfg["upstream_dir"]).resolve()
    if git_head(upstream) != UPSTREAM_COMMIT:
        raise RuntimeError(f"Checkout upstream non fissato a {UPSTREAM_COMMIT}")

    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "2")
    os.environ.setdefault("TF_NUM_INTEROP_THREADS", "2")

    sys.path.insert(0, str(upstream))
    legacy_root = os.environ.get("GHRP_LEGACY_ROOT")
    if legacy_root:
        sys.path.insert(0, legacy_root)

    runner_path = upstream / "scripts" / "experiments" / "run_exp1_scz_oml.py"
    spec = importlib.util.spec_from_file_location("_modelxray_pinned_exp1_runner", runner_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Impossibile importare il runner upstream: {runner_path}")
    runner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runner
    spec.loader.exec_module(runner)

    weights_file = Path(os.environ["MODELXRAY_GHRP_DIR"]) / cfg["mz_name"] / "weights.npy"
    if sha256_file(weights_file) != WEIGHTS_SHA256:
        raise RuntimeError(f"SHA256 weights.npy non coincide: {weights_file}")
    weights = runner._load_scz(cfg["mz_name"])

    # Intercept only run_fsl's seeded Generator creation. Calls with seed=None
    # (the upstream pseudo-payload path) pass through to NumPy unchanged.
    real_default_rng = np.random.default_rng
    intercepted = False
    expected_seed = int(cfg["seed"])
    restored_state = cfg["rng_state"]
    split_audit = None

    def restored_default_rng(seed=None):
        nonlocal intercepted, split_audit
        if not intercepted and seed is not None and int(seed) == expected_seed:
            gen = real_default_rng()
            gen.bit_generator.state = restored_state
            split_audit = SplitAuditGenerator(gen, cfg["split_sha256"])
            intercepted = True
            return split_audit
        return real_default_rng(seed)

    np.random.default_rng = restored_default_rng
    try:
        payload = cfg.get("payload_filepath")
        if payload is None:
            payload = runner._paths.get_payload_file()
        result = runner.run_fsl(
            weights,
            n_repeats=int(cfg["repeat_count"]),
            x_range=[int(cfg["x"])],
            payload_filepath=payload,
            imsize=int(cfg["imsize"]),
            mode=cfg["mode"],
            seed=expected_seed,
        )
    finally:
        np.random.default_rng = real_default_rng

    if not intercepted:
        raise RuntimeError("Il Generatore NumPy di run_fsl non è stato intercettato")
    if split_audit is None or split_audit.observed_hashes != cfg["split_sha256"]:
        raise RuntimeError(
            "Gli hash degli split train/test generati dal runner non coincidono con lo schedule: "
            f"{None if split_audit is None else split_audit.observed_hashes}"
        )
    count = int(cfg["repeat_count"])
    if len(result) != count:
        raise RuntimeError(
            f"Il runner ha prodotto {len(result)}/{count} righe; controllare gli errori nel log"
        )
    result = result.copy()
    result["repeat"] = result["repeat"].astype(int) + int(cfg["repeat_start"])
    out = Path(cfg["csv_path"])
    out.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(out, index=False)
    validate_csv(
        out,
        expected_repeats=list(range(int(cfg["repeat_start"]), int(cfg["repeat_start"]) + count)),
        expected_x=int(cfg["x"]),
    )
    print(f"WORKER PASS: X={cfg['x']} repeats={cfg['repeat_start']}..{cfg['repeat_start'] + count - 1}")
    print(f"CSV: {out}")
    print(f"CSV SHA256: {sha256_file(out)}")
    print(f"WORKER_WALL_SECONDS={time.monotonic() - worker_started:.3f}")
    print(f"WORKER_MAX_RSS_KIB={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}")
    return 0


def parent(args) -> int:
    upstream = args.upstream_dir.expanduser().resolve()
    if git_head(upstream) != UPSTREAM_COMMIT:
        raise RuntimeError(f"UPSTREAM_DIR deve essere al commit {UPSTREAM_COMMIT}")
    if not (upstream / "scripts/experiments/run_exp1_scz_oml.py").is_file():
        raise FileNotFoundError("Runner upstream non trovato")
    if not os.environ.get("MODELXRAY_GHRP_DIR"):
        raise RuntimeError("Impostare MODELXRAY_GHRP_DIR prima di avviare lo script")

    weights_file = Path(os.environ["MODELXRAY_GHRP_DIR"]) / args.mz_name / "weights.npy"
    if sha256_file(weights_file) != WEIGHTS_SHA256:
        raise RuntimeError(f"SHA256 weights.npy non coincide: {weights_file}")
    weights_shape = np.load(weights_file, mmap_mode="r").shape
    if len(weights_shape) != 2:
        raise ValueError(f"weights.npy deve essere una matrice 2D: {weights_shape}")
    n_models = int(weights_shape[0])

    if args.n_repeats < 1 or args.chunk_size < 1:
        raise ValueError("--n-repeats e --chunk-size devono essere >= 1")
    if not args.x_range or len(set(args.x_range)) != len(args.x_range):
        raise ValueError("--x-range deve contenere severità uniche")
    if any(x < 1 or x > 23 for x in args.x_range):
        raise ValueError("Le severità FSL devono essere comprese tra 1 e 23")

    chunks, split_hashes = make_split_schedule(
        n_models, args.n_repeats, args.chunk_size, args.seed
    )
    payload = args.payload_file or os.environ.get("MODELXRAY_PAYLOAD_FILE") or None
    run_config = {
        "upstream_commit": UPSTREAM_COMMIT,
        "weights_sha256": WEIGHTS_SHA256,
        "weights_shape": list(weights_shape),
        "mz_name": args.mz_name,
        "n_repeats": args.n_repeats,
        "x_range": args.x_range,
        "chunk_size": args.chunk_size,
        "seed": args.seed,
        "mode": args.mode,
        "imsize": args.imsize,
        "payload_filepath": payload,
        "device": "CPU",
    }

    n_jobs = len(chunks) * len(args.x_range)
    if args.dry_run:
        print(json.dumps({"jobs": n_jobs, "config": run_config}, indent=2))
        for chunk in chunks:
            print(f"repeat chunk {chunk['repeat_start']}..{chunk['repeat_start'] + chunk['repeat_count'] - 1}")
        return 0

    out_dir = args.out_dir.expanduser().resolve()
    schedule_path = out_dir / "split_schedule.json"
    manifest_path = out_dir / "manifest.json"
    if args.resume:
        if not schedule_path.is_file():
            raise FileNotFoundError("--resume richiede split_schedule.json già esistente")
        previous = json.loads(schedule_path.read_text(encoding="utf-8"))
        if previous.get("run_config") != run_config:
            raise ValueError("La configurazione non coincide con quella del run da riprendere")
        if not manifest_path.is_file():
            raise FileNotFoundError("--resume richiede manifest.json già esistente")
    else:
        if out_dir.exists():
            raise FileExistsError(f"Output già esistente: {out_dir}; usare --resume per riprendere")
        out_dir.mkdir(parents=True)
        write_json(schedule_path, {
            "run_config": run_config,
            "n_models": n_models,
            "chunks": chunks,
            "split_hashes": split_hashes,
        })
        write_json(manifest_path, {"status": "in_progress", "run_config": run_config, "jobs": []})

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    job_records = {j["job_id"]: j for j in manifest.get("jobs", [])}
    env = os.environ.copy()
    path_parts = [str(upstream)]
    if env.get("GHRP_LEGACY_ROOT"):
        path_parts.append(env["GHRP_LEGACY_ROOT"])
    if env.get("PYTHONPATH"):
        path_parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(path_parts)

    for chunk in chunks:
        start = int(chunk["repeat_start"])
        count = int(chunk["repeat_count"])
        expected_repeats = list(range(start, start + count))
        for x in args.x_range:
            job_id = f"x{x:02d}_r{start:03d}_{start + count - 1:03d}"
            job_dir = out_dir / "jobs" / job_id
            csv_path = job_dir / "fsl_osl.csv"
            log_path = job_dir / "worker.log"
            config_path = job_dir / "worker_config.json"

            if csv_path.is_file():
                try:
                    rows = validate_csv(csv_path, expected_repeats=expected_repeats, expected_x=x)
                    if not args.resume:
                        raise FileExistsError(f"Output job già esistente: {csv_path}")
                    print(f"SKIP già validato: {job_id}")
                    job_records[job_id] = {
                        "job_id": job_id, "status": "validated_existing",
                        "rows": len(rows), "csv_sha256": sha256_file(csv_path),
                        "csv_path": str(csv_path), "log_path": str(log_path),
                    }
                    continue
                except FileExistsError:
                    raise
                except Exception:
                    if not args.resume:
                        raise
                    csv_path.unlink(missing_ok=True)

            job_dir.mkdir(parents=True, exist_ok=True)
            worker_cfg = {
                "upstream_dir": str(upstream),
                "mz_name": args.mz_name,
                "x": x,
                "repeat_start": start,
                "repeat_count": count,
                "seed": args.seed,
                "rng_state": chunk["rng_state"],
                "split_sha256": chunk["split_sha256"],
                "mode": args.mode,
                "imsize": args.imsize,
                "payload_filepath": payload,
                "csv_path": str(csv_path),
            }
            write_json(config_path, worker_cfg)
            command = [sys.executable, str(Path(__file__).resolve()), "--worker-config", str(config_path)]
            proc = subprocess.run(command, capture_output=True, text=True, env=env)
            log_path.write_text(proc.stdout + proc.stderr, encoding="utf-8")
            if proc.returncode != 0:
                manifest.update({"status": "failed", "jobs": list(job_records.values())})
                write_json(manifest_path, manifest)
                print(proc.stdout)
                print(proc.stderr, file=sys.stderr)
                raise RuntimeError(f"Worker fallito: {job_id}; vedere {log_path}")
            rows = validate_csv(csv_path, expected_repeats=expected_repeats, expected_x=x)
            worker_wall = None
            worker_rss = None
            for line in proc.stdout.splitlines():
                if line.startswith("WORKER_WALL_SECONDS="):
                    worker_wall = float(line.split("=", 1)[1])
                elif line.startswith("WORKER_MAX_RSS_KIB="):
                    worker_rss = int(line.split("=", 1)[1])
            job_records[job_id] = {
                "job_id": job_id, "status": "validated",
                "rows": len(rows), "csv_sha256": sha256_file(csv_path),
                "worker_wall_seconds": worker_wall,
                "worker_max_rss_kib": worker_rss,
                "csv_path": str(csv_path), "log_path": str(log_path),
            }
            manifest.update({"status": "in_progress", "jobs": list(job_records.values())})
            write_json(manifest_path, manifest)
            print(
                f"PASS {job_id}: {len(rows)} righe; "
                f"worker peak RSS={worker_rss} KiB; wall={worker_wall} s"
            )

    all_rows = []
    expected_pairs = {(r, x) for r in range(args.n_repeats) for x in args.x_range}
    for chunk in chunks:
        start = int(chunk["repeat_start"])
        count = int(chunk["repeat_count"])
        for x in args.x_range:
            job_id = f"x{x:02d}_r{start:03d}_{start + count - 1:03d}"
            csv_path = out_dir / "jobs" / job_id / "fsl_osl.csv"
            rows = validate_csv(
                csv_path,
                expected_repeats=list(range(start, start + count)),
                expected_x=x,
            )
            all_rows.extend(rows)

    all_rows.sort(key=lambda r: (int(r["repeat"]), int(r["X"])))
    got_pairs = {(int(r["repeat"]), int(r["X"])) for r in all_rows}
    if got_pairs != expected_pairs or len(all_rows) != len(expected_pairs):
        raise RuntimeError("Copertura repeat × X incompleta o duplicata")

    combined_path = out_dir / "fsl_osl.csv"
    with combined_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(all_rows)

    manifest.update({
        "status": "complete",
        "run_config": run_config,
        "n_rows": len(all_rows),
        "x_values": args.x_range,
        "repeat_ids": list(range(args.n_repeats)),
        "combined_csv": str(combined_path),
        "combined_csv_sha256": sha256_file(combined_path),
        "split_hashes": split_hashes,
        "jobs": list(job_records.values()),
    })
    write_json(manifest_path, manifest)
    print(f"COMPLETE: {len(all_rows)} righe")
    print(f"CSV: {combined_path}")
    print(f"Manifest: {manifest_path}")
    print(f"CSV SHA256: {manifest['combined_csv_sha256']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-dir", type=Path, default=Path.home() / "upstream/ModelXRay-a880e33")
    parser.add_argument("--mz-name", default="stl10")
    parser.add_argument("--n-repeats", type=int)
    parser.add_argument("--x-range", type=int, nargs="+")
    parser.add_argument("--chunk-size", type=int, default=5)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--mode", choices=["ub", "es", "st"], default="ub")
    parser.add_argument("--imsize", type=int, default=100)
    parser.add_argument("--payload-file", default=None)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--worker-config", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker_config is not None:
        return worker(args.worker_config.expanduser().resolve())
    if args.n_repeats is None or args.x_range is None or args.out_dir is None:
        parser.error("specificare --n-repeats, --x-range e --out-dir")
    return parent(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
