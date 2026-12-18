#!/usr/bin/env python3
"""Process-isolated E0-A FSL pilot that writes historical classwise metrics.

One detector is trained per (repeat,X), then tested on benign-only, attacked-only,
and combined sets. No upstream source is modified; no detector checkpoint saved.
NumPy split is seeded like the pinned runner; optional --tf-seed controls Python/NumPy/TensorFlow RNGs before detector training.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import os
import subprocess
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

UPSTREAM = "a880e332f556fc71faf8d3753931005d5d019339"
FIELDS = ["repeat", "X_hat", "X", "centroid", "nn"]
CHECKS = ["repeat", "X_hat", "a0_centroid", "ai_centroid", "combined_centroid",
          "balanced_mean_centroid", "centroid_abs_error", "a0_nn", "ai_nn",
          "combined_nn", "balanced_mean_nn", "nn_abs_error", "n_test_per_class",
          "worker_elapsed_seconds"]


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
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def project_head() -> str | None:
    root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def worker(conn, job: dict) -> None:
    model = None
    try:
        import numpy as np
        from model_xray.data.attack_pipeline import img_pp_xlsb_attack
        from model_xray.fsl.train import train_fsl
        from model_xray.fsl.evaluate import evaluate_model

        t0 = time.monotonic()
        weights = np.load(job["weights"], mmap_mode="r")
        tr = np.asarray(job["train_idx"], dtype=np.int64)
        te = np.asarray(job["test_idx"], dtype=np.int64)
        x, payload = int(job["x"]), job["payload"]

        xb_tr = img_pp_xlsb_attack(np.asarray(weights[tr[:3]]), imsize=100, x=0,
                                   payload_filepath=payload)
        xm_tr = img_pp_xlsb_attack(np.asarray(weights[tr[3:]]), imsize=100, x=x,
                                   payload_filepath=payload)
        Xtr = np.concatenate([xb_tr, xm_tr])
        ytr = np.asarray([0, 0, 0, 1, 1, 1], dtype=np.int64)

        xb_te = img_pp_xlsb_attack(np.asarray(weights[te]), imsize=100, x=0,
                                   payload_filepath=payload)
        xm_te = img_pp_xlsb_attack(np.asarray(weights[te]), imsize=100, x=x,
                                   payload_filepath=payload)
        yb = np.zeros(len(xb_te), dtype=np.int64)
        ym = np.ones(len(xm_te), dtype=np.int64)

        tf_seed = job.get("tf_seed")
        if tf_seed is not None:
            import tensorflow as tf
            tf.keras.utils.set_random_seed(int(tf_seed))

        model = train_fsl(Xtr, ytr, model_arch="osl_siamese_cnn",
                          imsize=100, mode=job["mode"])
        a0 = evaluate_model(model, xb_te, yb)
        ai = evaluate_model(model, xm_te, ym)
        combined = evaluate_model(model, np.concatenate([xb_te, xm_te]),
                                  np.concatenate([yb, ym]))
        checks = {}
        for k in ("centroid", "nn"):
            mean = (float(a0[k]) + float(ai[k])) / 2
            err = abs(float(combined[k]) - mean)
            if err > 1e-8:
                raise RuntimeError("{} balanced identity failed: {}".format(k, err))
            checks[k] = {"a0": float(a0[k]), "ai": float(ai[k]),
                         "combined": float(combined[k]), "mean": mean, "error": err}
        conn.send({"status": "ok", "a0": a0, "ai": ai, "checks": checks,
                   "n_test": len(xb_te), "elapsed": time.monotonic() - t0})
    except BaseException as e:
        try:
            conn.send({"status": "error", "error": type(e).__name__ + ": " + str(e),
                       "traceback": traceback.format_exc()})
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


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights", type=Path, default=None)
    p.add_argument("--payload-file", type=Path, default=None)
    p.add_argument("--allow-default-random-payload", action="store_true")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--n-repeats", type=int, default=1)
    p.add_argument("--x-range", type=int, nargs="+", default=list(range(1, 24)))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--tf-seed", type=int, default=None,
                   help="Optional seed for Python, NumPy and TensorFlow before FSL detector training")
    p.add_argument("--mode", choices=("ub", "es", "st"), default="ub")
    p.add_argument("--n-test", type=int, default=300)
    p.add_argument("--num-threads", type=int, default=2)
    a = p.parse_args()
    if a.n_repeats < 1 or a.n_test < 1 or a.num_threads < 1:
        p.error("repeat/test/thread counts must be positive")
    if not a.x_range or any(x < 1 or x > 23 for x in a.x_range) or len(set(a.x_range)) != len(a.x_range):
        p.error("--x-range must contain unique values from 1 to 23")
    if a.payload_file is None and not a.allow_default_random_payload:
        p.error("Provide --payload-file or explicitly opt in to --allow-default-random-payload")
    if a.payload_file is not None and not a.payload_file.expanduser().is_file():
        p.error("payload file not found")
    env = os.environ.get("MODELXRAY_GHRP_DIR")
    weights_path = a.weights.expanduser() if a.weights else (
        Path(env).expanduser() / "stl10" / "weights.npy" if env else None)
    if weights_path is None or not weights_path.is_file():
        p.error("Provide --weights or set MODELXRAY_GHRP_DIR with stl10/weights.npy")
    weights_path = weights_path.resolve()
    out = a.out_dir.expanduser().resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        p.error("Refusing to overwrite existing output directory: {}".format(out))

    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    for key in ("OMP_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
        os.environ.setdefault(key, str(a.num_threads))
    import numpy as np
    w = np.load(weights_path, mmap_mode="r")
    if w.ndim != 2 or w.dtype != np.float32 or w.shape[0] <= 6:
        p.error("Expected 2D float32 D1 weights with >6 rows; got {}".format(w.shape))
    payload = str(a.payload_file.expanduser().resolve()) if a.payload_file else None
    payload_sha = sha_file(Path(payload)) if payload else None
    n = int(w.shape[0])
    rng = np.random.default_rng(a.seed)
    splits = []
    for r in range(a.n_repeats):
        tr = rng.choice(n, 6, replace=False)
        rem = np.setdiff1d(np.arange(n), tr)
        te = rng.choice(rem, min(a.n_test, n - 6), replace=False)
        splits.append({"repeat": r, "train_idx": tr.tolist(), "test_idx": te.tolist(),
                       "train_sha256": sha_ids(tr), "test_sha256": sha_ids(te)})
    write_json(out / "split_indices.json", {"seed_numpy_only": a.seed, "splits": splits})
    manifest = {
        "run_id": "E0A-CLASSWISE-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "running", "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(), "upstream_commit": UPSTREAM,
        "weights_path": str(weights_path), "weights_sha256": sha_file(weights_path),
        "weights_shape": list(w.shape), "payload_path": payload, "payload_sha256": payload_sha,
        "payload_mode": "binary_file" if payload else "random_unseeded",
        "mode": a.mode, "n_repeats": a.n_repeats, "x_range": a.x_range,
        "numpy_split_seed": a.seed, "tensorflow_seed": a.tf_seed,
        "tensorflow_init_seeded": a.tf_seed is not None,
        "train_total": 6, "train_benign": 3, "train_attacked": 3,
        "test_per_class": min(a.n_test, n - 6), "completed_jobs": [],
    }
    write_json(out / "manifest.json", manifest)
    csv_path, chk_path = out / "fsl_osl_classwise.csv", out / "classwise_balance_checks.csv"
    ctx = mp.get_context("spawn")
    jobs = 0
    try:
        with csv_path.open("w", newline="", encoding="utf-8") as fc, chk_path.open("w", newline="", encoding="utf-8") as fk:
            cw, kw = csv.DictWriter(fc, FIELDS), csv.DictWriter(fk, CHECKS)
            cw.writeheader(); kw.writeheader()
            for s in splits:
                for x in a.x_range:
                    parent, child = ctx.Pipe(duplex=False)
                    task = {"weights": str(weights_path), "payload": payload, "train_idx": s["train_idx"],
                            "test_idx": s["test_idx"], "x": x, "mode": a.mode,
                            "tf_seed": a.tf_seed}
                    proc = ctx.Process(target=worker, args=(child, task))
                    proc.start(); child.close()
                    result = None
                    last = time.monotonic()
                    while proc.is_alive():
                        if parent.poll(10):
                            result = parent.recv()
                            break
                        if time.monotonic() - last > 60:
                            print("[monitor] repeat={} X={} ancora attivo".format(s["repeat"], x), flush=True)
                            last = time.monotonic()
                    proc.join()
                    if result is None and parent.poll():
                        result = parent.recv()
                    parent.close()
                    if proc.exitcode != 0 or not result or result.get("status") != "ok":
                        raise RuntimeError("worker failed at repeat={} X={}: {}".format(s["repeat"], x, result))
                    a0, ai, ck = result["a0"], result["ai"], result["checks"]
                    cw.writerow({"repeat": s["repeat"], "X_hat": x, "X": 0,
                                 "centroid": a0["centroid"], "nn": a0["nn"]})
                    cw.writerow({"repeat": s["repeat"], "X_hat": x, "X": x,
                                 "centroid": ai["centroid"], "nn": ai["nn"]})
                    kw.writerow({
                        "repeat": s["repeat"], "X_hat": x,
                        "a0_centroid": ck["centroid"]["a0"], "ai_centroid": ck["centroid"]["ai"],
                        "combined_centroid": ck["centroid"]["combined"],
                        "balanced_mean_centroid": ck["centroid"]["mean"],
                        "centroid_abs_error": ck["centroid"]["error"],
                        "a0_nn": ck["nn"]["a0"], "ai_nn": ck["nn"]["ai"],
                        "combined_nn": ck["nn"]["combined"], "balanced_mean_nn": ck["nn"]["mean"],
                        "nn_abs_error": ck["nn"]["error"], "n_test_per_class": result["n_test"],
                        "worker_elapsed_seconds": result["elapsed"],
                    })
                    fc.flush(); fk.flush()
                    jobs += 1
                    manifest["completed_jobs"].append({"repeat": s["repeat"], "X": x,
                        "train_idx_sha256": s["train_sha256"], "test_idx_sha256": s["test_sha256"],
                        "elapsed_seconds": result["elapsed"]})
                    write_json(out / "manifest.json", manifest)
                    print("[E0-A] {}/{} repeat={} X={} a0/ai centroid={:.3f}/{:.3f} nn={:.3f}/{:.3f}".format(
                        jobs, a.n_repeats * len(a.x_range), s["repeat"], x,
                        a0["centroid"], ai["centroid"], a0["nn"], ai["nn"]), flush=True)
    except Exception:
        manifest["status"] = "failed"
        manifest["failure"] = traceback.format_exc()
        write_json(out / "manifest.json", manifest)
        raise
    manifest["status"] = "complete"
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    manifest["outputs"] = {
        "classwise_csv_sha256": sha_file(csv_path),
        "classwise_rows": jobs * 2,
        "checks_csv_sha256": sha_file(chk_path),
        "checks_rows": jobs,
    }
    write_json(out / "manifest.json", manifest)
    print("COMPLETE: {} jobs, {} class-specific rows".format(jobs, jobs * 2))
    print("Output: {}".format(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
