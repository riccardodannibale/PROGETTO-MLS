#!/usr/bin/env python3
"""Nested-support E0-A diagnostic pilot; does not modify the pinned upstream.

Compares K={3,10,20} identities per class at X={22,23}, on one fixed
40-identity support pool and one fixed held-out test set. Each (K, X, TF seed)
job runs in a fresh process. The default upstream triplets_per_class=10 is
preserved. This is a diagnostic on the local D1 candidate and synthetic
inert payload A, not a paper-faithful Model X-Ray reproduction.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import multiprocessing as mp
import os
import subprocess
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

UPSTREAM = "a880e332f556fc71faf8d3753931005d5d019339"
EXPECTED_WEIGHTS_SHA256 = "21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b"
EXPECTED_PAYLOAD_SHA256 = "247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a"
EXPECTED_WEIGHTS_SHAPE = (4693, 2864)
UPSTREAM_TRIPLETS_PER_CLASS = 10

RESULT_FIELDS = [
    "support_per_class", "X_hat", "X", "tf_seed", "centroid", "nn",
]
CHECK_FIELDS = [
    "support_per_class", "X_hat", "tf_seed",
    "a0_centroid", "ai_centroid", "combined_centroid",
    "balanced_mean_centroid", "centroid_abs_error",
    "a0_nn", "ai_nn", "combined_nn", "balanced_mean_nn", "nn_abs_error",
    "n_test_per_class", "worker_elapsed_seconds",
]


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_ids(values) -> str:
    import numpy as np
    return hashlib.sha256(np.asarray(values, dtype="<i8").tobytes()).hexdigest()


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def project_head() -> str | None:
    root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def triplet_counts(support_per_class: int) -> dict:
    used_per_class = min(support_per_class, UPSTREAM_TRIPLETS_PER_CLASS)
    # make_triplets creates within-class unordered anchor/positive pairs,
    # crossed with every sampled negative from the opposite class.
    one_generator = 2 * math.comb(used_per_class, 2) * used_per_class
    return {
        "triplets_per_class_cap": UPSTREAM_TRIPLETS_PER_CLASS,
        "examples_per_class_sampled_per_generator": used_per_class,
        "triplets_per_generator_pass": one_generator,
        "train_triplets_generated": one_generator,
        "validation_triplets_generated": one_generator,
        "total_train_plus_validation_triplets_generated": 2 * one_generator,
    }


def build_split(n_rows: int, max_support: int, n_test: int, seed: int):
    import numpy as np

    if n_rows < (2 * max_support + n_test):
        raise ValueError(
            "Not enough distinct host identities: need at least {}, got {}".format(
                2 * max_support + n_test, n_rows
            )
        )
    rng = np.random.default_rng(seed)
    support_pool = rng.choice(n_rows, 2 * max_support, replace=False).astype(np.int64)
    benign_pool = support_pool[:max_support].copy()
    attacked_pool = support_pool[max_support:].copy()
    remaining = np.setdiff1d(np.arange(n_rows, dtype=np.int64), support_pool)
    test_idx = rng.choice(remaining, n_test, replace=False).astype(np.int64)

    if len(np.unique(support_pool)) != 2 * max_support:
        raise RuntimeError("Support pool contains duplicate identities")
    if len(np.unique(test_idx)) != n_test:
        raise RuntimeError("Test set contains duplicate identities")
    if np.intersect1d(support_pool, test_idx).size:
        raise RuntimeError("Support and test identities overlap")

    return benign_pool, attacked_pool, test_idx


def validate_nested_supports(benign_pool, attacked_pool, test_idx, support_sizes):
    import numpy as np

    max_support = len(benign_pool)
    if len(attacked_pool) != max_support:
        raise RuntimeError("Benign and attacked support pools must have equal size")
    if np.intersect1d(benign_pool, attacked_pool).size:
        raise RuntimeError("Benign and attacked support pools overlap")
    if np.intersect1d(np.concatenate([benign_pool, attacked_pool]), test_idx).size:
        raise RuntimeError("Support and test identities overlap")
    for k in support_sizes:
        if k < 2 or k > max_support:
            raise ValueError("Each support size must be in [2, {}]".format(max_support))
    ordered = sorted(support_sizes)
    nested = {
        k: (benign_pool[:k].copy(), attacked_pool[:k].copy())
        for k in ordered
    }
    for smaller, larger in zip(ordered, ordered[1:]):
        if not np.array_equal(nested[smaller][0], nested[larger][0][:smaller]):
            raise RuntimeError("Benign supports are not nested")
        if not np.array_equal(nested[smaller][1], nested[larger][1][:smaller]):
            raise RuntimeError("Attacked supports are not nested")


def worker(conn, job: dict) -> None:
    model = None
    try:
        import numpy as np
        import tensorflow as tf
        from model_xray.data.attack_pipeline import img_pp_xlsb_attack
        from model_xray.fsl.train import train_fsl
        from model_xray.fsl.evaluate import evaluate_model

        started = time.monotonic()
        weights = np.load(job["weights"], mmap_mode="r")
        k = int(job["support_per_class"])
        train_idx = np.asarray(job["train_idx"], dtype=np.int64)
        test_idx = np.asarray(job["test_idx"], dtype=np.int64)
        x = int(job["x"])
        payload = job["payload"]

        if train_idx.size != 2 * k:
            raise ValueError("Expected exactly 2*K training identities")
        if np.unique(train_idx).size != train_idx.size:
            raise ValueError("Training identities are not unique")
        if np.intersect1d(train_idx, test_idx).size:
            raise ValueError("Training and test identities overlap")

        benign_train_idx, attacked_train_idx = train_idx[:k], train_idx[k:]
        xb_train = img_pp_xlsb_attack(
            np.asarray(weights[benign_train_idx]), imsize=100, x=0,
            payload_filepath=payload,
        )
        xm_train = img_pp_xlsb_attack(
            np.asarray(weights[attacked_train_idx]), imsize=100, x=x,
            payload_filepath=payload,
        )
        x_train = np.concatenate([xb_train, xm_train])
        y_train = np.concatenate([
            np.zeros(k, dtype=np.int64), np.ones(k, dtype=np.int64),
        ])

        xb_test = img_pp_xlsb_attack(
            np.asarray(weights[test_idx]), imsize=100, x=0,
            payload_filepath=payload,
        )
        xm_test = img_pp_xlsb_attack(
            np.asarray(weights[test_idx]), imsize=100, x=x,
            payload_filepath=payload,
        )
        y_benign = np.zeros(len(xb_test), dtype=np.int64)
        y_attacked = np.ones(len(xm_test), dtype=np.int64)

        # set_random_seed seeds Python random, NumPy and TensorFlow. This is
        # deliberately immediately before train_fsl, which calls make_triplets.
        tf.keras.utils.set_random_seed(int(job["tf_seed"]))
        model = train_fsl(
            x_train, y_train, model_arch="osl_siamese_cnn",
            imsize=100, mode=job["mode"],
        )

        benign = evaluate_model(model, xb_test, y_benign)
        attacked = evaluate_model(model, xm_test, y_attacked)
        combined = evaluate_model(
            model,
            np.concatenate([xb_test, xm_test]),
            np.concatenate([y_benign, y_attacked]),
        )

        checks = {}
        for method in ("centroid", "nn"):
            balanced_mean = (float(benign[method]) + float(attacked[method])) / 2.0
            error = abs(float(combined[method]) - balanced_mean)
            if error > 1e-8:
                raise RuntimeError(
                    "{} balanced-accuracy identity failed: {}".format(method, error)
                )
            checks[method] = {
                "a0": float(benign[method]),
                "ai": float(attacked[method]),
                "combined": float(combined[method]),
                "balanced_mean": balanced_mean,
                "abs_error": error,
            }

        conn.send({
            "status": "ok",
            "a0": benign,
            "ai": attacked,
            "checks": checks,
            "n_test_per_class": len(xb_test),
            "elapsed_seconds": time.monotonic() - started,
        })
    except BaseException as exc:
        try:
            conn.send({
                "status": "error",
                "error": type(exc).__name__ + ": " + str(exc),
                "traceback": traceback.format_exc(),
            })
        except Exception:
            pass
    finally:
        if model is not None:
            del model
        try:
            import tensorflow as tf
            tf.keras.backend.clear_session()
        except Exception:
            pass
        conn.close()


def run_worker(task: dict):
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=worker, args=(child, task))
    proc.start()
    child.close()
    result = None
    last_heartbeat = time.monotonic()
    try:
        while True:
            if parent.poll(5):
                result = parent.recv()
                break
            if not proc.is_alive():
                proc.join()
                if parent.poll():
                    result = parent.recv()
                break
            if time.monotonic() - last_heartbeat >= 60:
                print(
                    "[monitor] K={} X={} TF seed={} ancora attivo".format(
                        task["support_per_class"], task["x"], task["tf_seed"]
                    ),
                    flush=True,
                )
                last_heartbeat = time.monotonic()
        proc.join()
    finally:
        parent.close()

    if proc.exitcode != 0 or not result or result.get("status") != "ok":
        raise RuntimeError(
            "Worker failed (exitcode={}): {}".format(proc.exitcode, result)
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=None)
    parser.add_argument("--payload-file", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--support-sizes", type=int, nargs="+", default=[3, 10, 20])
    parser.add_argument("--x-range", type=int, nargs="+", default=[22, 23])
    parser.add_argument("--tf-seeds", type=int, nargs="+", default=[0, 1])
    parser.add_argument("--seed", type=int, default=0, help="NumPy seed for the shared support/test split")
    parser.add_argument("--n-test", type=int, default=300)
    parser.add_argument("--mode", choices=("ub", "es", "st"), default="ub")
    parser.add_argument("--num-threads", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs/splits and print the 12-job plan; do not train")
    args = parser.parse_args()

    if args.n_test < 1 or args.num_threads < 1:
        parser.error("--n-test and --num-threads must be positive")
    if not args.support_sizes or any(k < 2 for k in args.support_sizes):
        parser.error("--support-sizes must contain integers >= 2")
    if len(set(args.support_sizes)) != len(args.support_sizes):
        parser.error("--support-sizes must be unique")
    if not args.x_range or any(x < 1 or x > 23 for x in args.x_range):
        parser.error("--x-range must contain values from 1 to 23")
    if len(set(args.x_range)) != len(args.x_range):
        parser.error("--x-range must be unique")
    if not args.tf_seeds or len(set(args.tf_seeds)) != len(args.tf_seeds):
        parser.error("--tf-seeds must be non-empty and unique")
    if sorted(args.x_range) != [22, 23]:
        parser.error("This frozen protocol requires X anchors exactly 22 and 23")
    if sorted(args.tf_seeds) != [0, 1]:
        parser.error("This frozen protocol requires TensorFlow seeds exactly 0 and 1")
    if args.seed != 0 or args.n_test != 300 or args.mode != "ub" or args.num_threads != 2:
        parser.error("Frozen protocol requires NumPy seed 0, 300 test identities, FSL mode UB and 2 CPU threads")

    payload_path = args.payload_file.expanduser().resolve()
    if not payload_path.is_file():
        parser.error("payload file not found: {}".format(payload_path))
    actual_payload_sha = sha_file(payload_path)
    if actual_payload_sha != EXPECTED_PAYLOAD_SHA256:
        parser.error(
            "payload SHA-256 mismatch: expected {}, got {}".format(
                EXPECTED_PAYLOAD_SHA256, actual_payload_sha
            )
        )

    env = os.environ.get("MODELXRAY_GHRP_DIR")
    weights_path = args.weights.expanduser() if args.weights else (
        Path(env).expanduser() / "stl10" / "weights.npy" if env else None
    )
    if weights_path is None or not weights_path.is_file():
        parser.error("Provide --weights or set MODELXRAY_GHRP_DIR with stl10/weights.npy")
    weights_path = weights_path.resolve()
    actual_weights_sha = sha_file(weights_path)
    if actual_weights_sha != EXPECTED_WEIGHTS_SHA256:
        parser.error(
            "D1 weights SHA-256 mismatch: expected {}, got {}".format(
                EXPECTED_WEIGHTS_SHA256, actual_weights_sha
            )
        )

    import numpy as np
    weights = np.load(weights_path, mmap_mode="r")
    if weights.ndim != 2 or weights.dtype != np.float32 or tuple(weights.shape) != EXPECTED_WEIGHTS_SHAPE:
        parser.error(
            "Expected D1 candidate shape {} and dtype float32; got shape {} dtype {}".format(
                EXPECTED_WEIGHTS_SHAPE, tuple(weights.shape), weights.dtype
            )
        )

    max_support = max(args.support_sizes)
    if max_support != 20:
        parser.error("This frozen protocol requires max support size 20 per class")
    if sorted(args.support_sizes) != [3, 10, 20]:
        parser.error("This frozen protocol requires support sizes exactly 3, 10, 20")

    benign_pool, attacked_pool, test_idx = build_split(
        int(weights.shape[0]), max_support, args.n_test, args.seed
    )
    validate_nested_supports(
        benign_pool, attacked_pool, test_idx, args.support_sizes
    )

    jobs = []
    for k in args.support_sizes:
        train_idx = np.concatenate([benign_pool[:k], attacked_pool[:k]]).astype(np.int64)
        if np.unique(train_idx).size != 2 * k:
            raise RuntimeError("Nested train support contains duplicate identities")
        if np.intersect1d(train_idx, test_idx).size:
            raise RuntimeError("Train/test identity overlap detected")
        for x in args.x_range:
            for tf_seed in args.tf_seeds:
                job_id = "K{}_X{}_TF{}".format(k, x, tf_seed)
                counts = triplet_counts(k)
                jobs.append({
                    "job_id": job_id,
                    "support_per_class": k,
                    "x": x,
                    "tf_seed": tf_seed,
                    "train_idx": train_idx.tolist(),
                    "test_idx": test_idx.tolist(),
                    "train_indices_sha256": sha_ids(train_idx),
                    "test_indices_sha256": sha_ids(test_idx),
                    "benign_support_pool_sha256": sha_ids(benign_pool),
                    "attacked_support_pool_sha256": sha_ids(attacked_pool),
                    "counts": counts,
                })

    split_record = {
        "numpy_seed": args.seed,
        "max_support_per_class": max_support,
        "benign_support_pool": benign_pool.tolist(),
        "attacked_support_pool": attacked_pool.tolist(),
        "test_indices": test_idx.tolist(),
        "benign_support_pool_sha256": sha_ids(benign_pool),
        "attacked_support_pool_sha256": sha_ids(attacked_pool),
        "test_indices_sha256": sha_ids(test_idx),
        "support_sets": {
            str(k): {
                "benign": benign_pool[:k].tolist(),
                "attacked": attacked_pool[:k].tolist(),
                "combined_sha256": sha_ids(
                    np.concatenate([benign_pool[:k], attacked_pool[:k]])
                ),
            }
            for k in args.support_sizes
        },
    }

    out_dir = args.out_dir.expanduser().resolve()
    summary = {
        "job_count": len(jobs),
        "jobs": [
            {
                "job_id": j["job_id"],
                "support_per_class": j["support_per_class"],
                "X": j["x"],
                "tf_seed": j["tf_seed"],
                "triplets_per_generator_pass": j["counts"]["triplets_per_generator_pass"],
                "total_train_plus_validation_triplets_generated":
                    j["counts"]["total_train_plus_validation_triplets_generated"],
            }
            for j in jobs
        ],
        "weights_sha256": actual_weights_sha,
        "payload_sha256": actual_payload_sha,
        "benign_support_pool_sha256": split_record["benign_support_pool_sha256"],
        "attacked_support_pool_sha256": split_record["attacked_support_pool_sha256"],
        "test_indices_sha256": split_record["test_indices_sha256"],
        "out_dir": str(out_dir),
    }

    if args.dry_run:
        if out_dir.exists():
            summary["out_dir_already_exists"] = True
        print(json.dumps(summary, indent=2, sort_keys=True))
        print("DRY RUN OK: no output directory created and no training launched")
        return 0

    try:
        out_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("Refusing to overwrite existing output directory: {}".format(out_dir))

    # This pilot is CPU-only by protocol; override inherited settings so that
    # spawned TensorFlow workers cannot silently select a visible GPU.
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    for key in ("OMP_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
        os.environ[key] = str(args.num_threads)

    job_manifest_dir = out_dir / "job_manifests"
    job_manifest_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": "E0A-SUPPORT-SIZE-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "running",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "upstream_commit": UPSTREAM,
        "weights_path": str(weights_path),
        "weights_sha256": actual_weights_sha,
        "weights_shape": list(weights.shape),
        "payload_path": str(payload_path),
        "payload_sha256": actual_payload_sha,
        "payload_mode": "synthetic_inert_binary_file",
        "mode": args.mode,
        "architecture": "osl_siamese_cnn",
        "numpy_split_seed": args.seed,
        "tensorflow_seeds": args.tf_seeds,
        "tensorflow_seed_method": "tf.keras.utils.set_random_seed immediately before train_fsl",
        "tensorflow_seeded": True,
        "support_sizes_per_class": args.support_sizes,
        "maximum_support_per_class": max_support,
        "x_range": args.x_range,
        "test_per_class": args.n_test,
        "num_threads": args.num_threads,
        "triplets_per_class_cap": UPSTREAM_TRIPLETS_PER_CLASS,
        "triplet_count_semantics": (
            "Counts are per make_triplets generator call. fit_and_keep_refs creates "
            "separate train and validation triplet datasets from the same support data."
        ),
        "split": split_record,
        "expected_job_count": len(jobs),
        "job_manifest_paths": [],
        "completed_jobs": [],
    }
    write_json(out_dir / "split_indices.json", split_record)
    write_json(out_dir / "manifest.json", manifest)

    for job in jobs:
        job_id = job["job_id"]
        job_manifest_path = job_manifest_dir / (job_id + ".json")
        job_manifest = {
            "run_id": manifest["run_id"],
            "job_id": job_id,
            "status": "pending",
            "upstream_commit": UPSTREAM,
            "weights_sha256": actual_weights_sha,
            "payload_sha256": actual_payload_sha,
            "payload_mode": "synthetic_inert_binary_file",
            "support_per_class": job["support_per_class"],
            "X": job["x"],
            "tf_seed": job["tf_seed"],
            "numpy_split_seed": args.seed,
            "train_indices_sha256": job["train_indices_sha256"],
            "benign_support_pool_sha256": job["benign_support_pool_sha256"],
            "attacked_support_pool_sha256": job["attacked_support_pool_sha256"],
            "test_indices_sha256": job["test_indices_sha256"],
            "train_total": 2 * job["support_per_class"],
            "train_benign": job["support_per_class"],
            "train_attacked": job["support_per_class"],
            "test_per_class": args.n_test,
            "mode": args.mode,
            **job["counts"],
        }
        write_json(job_manifest_path, job_manifest)
        manifest["job_manifest_paths"].append(str(job_manifest_path.relative_to(out_dir)))
    write_json(out_dir / "manifest.json", manifest)

    results_path = out_dir / "fsl_osl_classwise.csv"
    checks_path = out_dir / "classwise_balance_checks.csv"
    completed = 0

    try:
        with results_path.open("w", newline="", encoding="utf-8") as results_file, \
             checks_path.open("w", newline="", encoding="utf-8") as checks_file:
            results_writer = csv.DictWriter(results_file, fieldnames=RESULT_FIELDS)
            checks_writer = csv.DictWriter(checks_file, fieldnames=CHECK_FIELDS)
            results_writer.writeheader()
            checks_writer.writeheader()

            for job in jobs:
                job_id = job["job_id"]
                job_manifest_path = job_manifest_dir / (job_id + ".json")
                job_manifest = json.loads(job_manifest_path.read_text(encoding="utf-8"))
                job_manifest["status"] = "running"
                job_manifest["started_utc"] = datetime.now(timezone.utc).isoformat()
                write_json(job_manifest_path, job_manifest)

                task = {
                    "weights": str(weights_path),
                    "payload": str(payload_path),
                    "train_idx": job["train_idx"],
                    "test_idx": job["test_idx"],
                    "support_per_class": job["support_per_class"],
                    "x": job["x"],
                    "tf_seed": job["tf_seed"],
                    "mode": args.mode,
                }
                result = run_worker(task)
                a0, ai, checks = result["a0"], result["ai"], result["checks"]
                results_writer.writerow({
                    "support_per_class": job["support_per_class"],
                    "X_hat": job["x"], "X": 0, "tf_seed": job["tf_seed"],
                    "centroid": a0["centroid"], "nn": a0["nn"],
                })
                results_writer.writerow({
                    "support_per_class": job["support_per_class"],
                    "X_hat": job["x"], "X": job["x"], "tf_seed": job["tf_seed"],
                    "centroid": ai["centroid"], "nn": ai["nn"],
                })
                checks_writer.writerow({
                    "support_per_class": job["support_per_class"],
                    "X_hat": job["x"], "tf_seed": job["tf_seed"],
                    "a0_centroid": checks["centroid"]["a0"],
                    "ai_centroid": checks["centroid"]["ai"],
                    "combined_centroid": checks["centroid"]["combined"],
                    "balanced_mean_centroid": checks["centroid"]["balanced_mean"],
                    "centroid_abs_error": checks["centroid"]["abs_error"],
                    "a0_nn": checks["nn"]["a0"],
                    "ai_nn": checks["nn"]["ai"],
                    "combined_nn": checks["nn"]["combined"],
                    "balanced_mean_nn": checks["nn"]["balanced_mean"],
                    "nn_abs_error": checks["nn"]["abs_error"],
                    "n_test_per_class": result["n_test_per_class"],
                    "worker_elapsed_seconds": result["elapsed_seconds"],
                })
                results_file.flush()
                checks_file.flush()

                job_manifest.update({
                    "status": "complete",
                    "finished_utc": datetime.now(timezone.utc).isoformat(),
                    "worker_elapsed_seconds": result["elapsed_seconds"],
                    "metrics": {
                        "a0": a0, "ai": ai, "balanced_checks": checks,
                    },
                })
                write_json(job_manifest_path, job_manifest)
                completed += 1
                manifest["completed_jobs"].append({
                    "job_id": job_id,
                    "job_manifest": str(job_manifest_path.relative_to(out_dir)),
                    "worker_elapsed_seconds": result["elapsed_seconds"],
                })
                write_json(out_dir / "manifest.json", manifest)

                print(
                    "[E0-A support] {}/{} K={} X={} TF={} "
                    "centroid a0/ai={:.3f}/{:.3f} nn a0/ai={:.3f}/{:.3f}".format(
                        completed, len(jobs), job["support_per_class"], job["x"],
                        job["tf_seed"], a0["centroid"], ai["centroid"],
                        a0["nn"], ai["nn"],
                    ),
                    flush=True,
                )

        if completed != len(jobs):
            raise RuntimeError(
                "Incomplete run: completed {} of {} jobs".format(completed, len(jobs))
            )
        if len(manifest["completed_jobs"]) != len(jobs):
            raise RuntimeError("Top-level manifest job count mismatch")

        manifest["status"] = "complete"
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["outputs"] = {
            "split_indices_json_sha256": sha_file(out_dir / "split_indices.json"),
            "job_manifests_sha256": {
                str(p.relative_to(out_dir)): sha_file(p)
                for p in sorted(job_manifest_dir.glob("*.json"))
            },
            "classwise_csv_sha256": sha_file(results_path),
            "classwise_rows": completed * 2,
            "checks_csv_sha256": sha_file(checks_path),
            "checks_rows": completed,
        }
        write_json(out_dir / "manifest.json", manifest)
    except Exception:
        manifest["status"] = "failed"
        manifest["failure"] = traceback.format_exc()
        manifest["failed_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(out_dir / "manifest.json", manifest)
        raise

    print("COMPLETE: {} jobs, {} class-specific rows".format(completed, completed * 2))
    print("Output: {}".format(out_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
