#!/usr/bin/env python3
"""WP5A: evaluate the public rank-support oracle and exact invariant baseline.

This is not a learned detector. It validates every WP4B pair row by decoding
its group rank with the public affine codec, reports support-membership
operating points by GHRP split and payload size, and derives the analytic
familywise upper-bound ROC point. It also documents the exact permutation-
invariant baseline implied by the global float32 bit-pattern multiset.

No checkpoint is loaded, materialized, or written. WP4C independently
validated checkpoint-derived rank and payload recovery on 288 variants.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

EXPECTED_PAIR_CSV_SHA256 = (
    "8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf"
)
EXPECTED_HOST_CSV_SHA256 = (
    "545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c"
)

GROUP_ORDER = 1_695_074_842_996_107_116_544_000_000
AFFINE_MULTIPLIER = 1_000_000_007
AFFINE_OFFSET = 618_969_518_006_751_506_611_383_279
AFFINE_INVERSE = pow(AFFINE_MULTIPLIER, -1, GROUP_ORDER)

BITS = (16, 32, 64, 90)
SPLITS = ("trainset", "valset", "testset")
EXPECTED_HOSTS = {"trainset": 3286, "valset": 704, "testset": 703}
REPEATS = 10
BASE_SEED = 20261220
DEFAULT_BOOTSTRAP = 2000


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decode_payload(group_rank: int, bits: int) -> int | None:
    if not 0 <= group_rank < GROUP_ORDER:
        raise ValueError("Group rank outside [0,N)")
    value = (
        AFFINE_INVERSE * (group_rank - AFFINE_OFFSET)
    ) % GROUP_ORDER
    return value if value < (1 << bits) else None


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def bootstrap_ci(values_by_host: dict[str, list[int]], repeats: int,
                 seed: int) -> tuple[float, float]:
    """Cluster bootstrap of per-host benign support hit rate."""
    host_ids = sorted(values_by_host)
    if not host_ids:
        raise ValueError("No hosts for bootstrap")
    per_host = np.asarray([
        np.mean(values_by_host[host_id]) for host_id in host_ids
    ], dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(per_host), size=(repeats, len(per_host)))
    draws = per_host[indices].mean(axis=1)
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return float(lo), float(hi)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pair-dir", type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "wp4b_pair_manifest_20261219",
    )
    parser.add_argument(
        "--out-dir", type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "wp5a_oracle_baselines_20261219",
    )
    parser.add_argument(
        "--bootstrap-repeats", type=int, default=DEFAULT_BOOTSTRAP
    )
    parser.add_argument("--seed", type=int, default=20261222)
    args = parser.parse_args()
    if args.bootstrap_repeats < 100:
        parser.error("Use at least 100 bootstrap repeats")

    pair_dir = args.pair_dir.expanduser().resolve()
    pair_path = pair_dir / "wp4b_matched_pairs.csv"
    hosts_path = pair_dir / "wp4b_hosts.csv"
    if not pair_path.is_file() or not hosts_path.is_file():
        raise FileNotFoundError("WP4B pair/host CSV not found in {}".format(pair_dir))

    pair_sha = sha256_file(pair_path)
    hosts_sha = sha256_file(hosts_path)
    if pair_sha != EXPECTED_PAIR_CSV_SHA256:
        raise RuntimeError("WP4B pair CSV hash mismatch: {}".format(pair_sha))
    if hosts_sha != EXPECTED_HOST_CSV_SHA256:
        raise RuntimeError("WP4B host CSV hash mismatch: {}".format(hosts_sha))

    out_dir = args.out_dir.expanduser().resolve()
    if out_dir.exists():
        raise FileExistsError("Output directory already exists: {}".format(out_dir))

    rows = load_csv(pair_path)
    if len(rows) != 187_720:
        raise RuntimeError("Expected 187720 pairs, got {}".format(len(rows)))

    pair_ids: set[str] = set()
    canonical_splits: dict[str, set[str]] = defaultdict(set)
    host_splits: dict[str, set[str]] = defaultdict(set)
    by_split_bits: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    by_host_benign_hits: dict[tuple[str, int], dict[str, list[int]]] = defaultdict(
        lambda: defaultdict(list)
    )

    payload_decode_checks = 0
    benign_support_checks = 0
    split_host_sets: dict[str, set[str]] = {
        split: set() for split in SPLITS
    }
    pairs_per_host_bits: Counter[tuple[str, int]] = Counter()

    for row in rows:
        pair_id = row["pair_id"]
        if pair_id in pair_ids:
            raise RuntimeError("Duplicate pair ID: " + pair_id)
        pair_ids.add(pair_id)

        split = row["split"]
        bits = int(row["payload_bits"])
        if split not in SPLITS or bits not in BITS:
            raise RuntimeError("Unexpected split or bit capacity")
        host_id = row["host_id"]
        canonical_id = row["canonical_host_id"]
        host_splits[host_id].add(split)
        canonical_splits[canonical_id].add(split)
        split_host_sets[split].add(host_id)

        benign_rank = int(row["benign_group_rank"])
        stego_rank = int(row["stego_group_rank"])
        payload = int(row["payload_integer_audit_only"])
        payload_hex = row["payload_hex_audit_only"]
        expected_hex = payload.to_bytes((bits + 7) // 8, "big").hex()
        if payload_hex != expected_hex:
            raise RuntimeError("Payload integer/hex disagreement for " + pair_id)

        benign_decoded = decode_payload(benign_rank, bits)
        benign_inside = benign_decoded is not None
        recorded_inside = row["benign_rank_inside_stego_support"].lower() == "true"
        if benign_inside != recorded_inside:
            raise RuntimeError("Benign support metadata mismatch for " + pair_id)
        benign_support_checks += 1

        stego_decoded = decode_payload(stego_rank, bits)
        if stego_decoded != payload:
            raise RuntimeError("Stego payload decode mismatch for " + pair_id)
        payload_decode_checks += 1

        pairs_per_host_bits[(host_id, bits)] += 1
        by_split_bits[(split, bits)].append({
            "host_id": host_id,
            "benign_inside": benign_inside,
            "stego_inside": stego_decoded is not None,
        })
        by_host_benign_hits[(split, bits)][host_id].append(int(benign_inside))

    if len(pair_ids) != len(rows):
        raise RuntimeError("Pair IDs are not unique")
    if any(len(splits) != 1 for splits in host_splits.values()):
        raise RuntimeError("One host appears in multiple GHRP splits")
    if any(len(splits) != 1 for splits in canonical_splits.values()):
        raise RuntimeError("Canonical-equivalent hosts cross GHRP splits")
    if len(host_splits) != sum(EXPECTED_HOSTS.values()):
        raise RuntimeError("Unexpected total number of unique hosts")
    if any(count != REPEATS for count in pairs_per_host_bits.values()):
        raise RuntimeError("A host does not have exactly 10 pairs per bit capacity")
    expected_host_bit_keys = len(host_splits) * len(BITS)
    if len(pairs_per_host_bits) != expected_host_bit_keys:
        raise RuntimeError("Missing host x payload-capacity pair groups")
    if {split: len(ids) for split, ids in split_host_sets.items()} != EXPECTED_HOSTS:
        raise RuntimeError("Unexpected unique host counts by split")

    result_rows: list[dict[str, Any]] = []
    for split_index, split in enumerate(SPLITS):
        for bit_index, bits in enumerate(BITS):
            items = by_split_bits[(split, bits)]
            expected_pairs = EXPECTED_HOSTS[split] * REPEATS
            if len(items) != expected_pairs:
                raise RuntimeError(
                    "Unexpected pair count for {} bit / {}: {} != {}".format(
                        bits, split, len(items), expected_pairs
                    )
                )

            benign_n = len(items)
            stego_n = len(items)
            benign_fp = sum(int(item["benign_inside"]) for item in items)
            stego_tp = sum(int(item["stego_inside"]) for item in items)
            fpr = benign_fp / benign_n
            tpr = stego_tp / stego_n

            # Two-valued support membership score: positives are stego ranks
            # inside S_b. This is the exact public-support oracle score.
            auroc = 0.5 * (tpr + (1.0 - fpr))
            precision_at_support = (
                stego_tp / (stego_tp + benign_fp)
                if (stego_tp + benign_fp) else 0.0
            )
            # With only score levels {0,1}, AP is this precision multiplied
            # by the recall gained at the positive-score threshold.
            ap = precision_at_support * tpr

            host_ci = bootstrap_ci(
                by_host_benign_hits[(split, bits)],
                repeats=args.bootstrap_repeats,
                seed=args.seed + 100 * split_index + bit_index,
            )

            q = (1 << bits) / GROUP_ORDER
            randomized_tpr = {
                "0.01": min(1.0, 0.01 / q),
                "0.001": min(1.0, 0.001 / q),
            }

            result_rows.append({
                "split": split,
                "payload_bits": bits,
                "hosts": EXPECTED_HOSTS[split],
                "pairs_per_class": expected_pairs,
                "benign_inside_support": benign_fp,
                "stego_inside_support": stego_tp,
                "empirical_support_fpr": fpr,
                "empirical_support_tpr": tpr,
                "support_oracle_auroc": auroc,
                "support_oracle_auprc_average_precision": ap,
                "benign_fpr_host_bootstrap95_low": host_ci[0],
                "benign_fpr_host_bootstrap95_high": host_ci[1],
                "support_fraction_q": q,
                "oracle_tpr_max_at_fpr_1pct": randomized_tpr["0.01"],
                "oracle_tpr_max_at_fpr_0_1pct": randomized_tpr["0.001"],
                "invariant_baseline_auroc": 0.5,
                "invariant_baseline_auprc": 0.5,
                "invariant_baseline_tpr_at_fpr_alpha": "alpha (random tie-breaking)",
            })

    output_dir = out_dir
    output_dir.mkdir(parents=True, exist_ok=False)
    summary_path = output_dir / "wp5a_oracle_baseline_metrics.csv"
    fieldnames = list(result_rows[0].keys())
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(result_rows)

    manifest = {
        "run_id": "WP5A-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "PASS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "seed": args.seed,
        "bootstrap_repeats": args.bootstrap_repeats,
        "group_order_N": GROUP_ORDER,
        "log2_group_order": math.log2(GROUP_ORDER),
        "payload_bits": list(BITS),
        "affine_codec": {
            "multiplier_A": AFFINE_MULTIPLIER,
            "offset_C": AFFINE_OFFSET,
            "inverse_A": AFFINE_INVERSE,
            "gcd_A_N": math.gcd(AFFINE_MULTIPLIER, GROUP_ORDER),
        },
        "input_hashes": {
            "pair_csv_sha256": pair_sha,
            "host_csv_sha256": hosts_sha,
        },
        "counts": {
            "pairs": len(rows),
            "pairs_by_split": {
                split: sum(1 for row in rows if row["split"] == split)
                for split in SPLITS
            },
            "unique_hosts_by_split": {
                split: len(split_host_sets[split]) for split in SPLITS
            },
            "benign_support_metadata_checks": benign_support_checks,
            "stego_payload_decode_checks": payload_decode_checks,
        },
        "interpretation": {
            "support_oracle": (
                "Exact public canonicalizer/codec support-membership score. "
                "The full pair manifest ranks are used here; WP4C validated "
                "checkpoint-derived rank recovery and payload decoding on "
                "288 materialized variants."
            ),
            "permutation_invariant_baseline": (
                "Global float32 bit-pattern multiset is exactly preserved by "
                "every group permutation. WP4C confirmed the hash on its "
                "sample; a score depending only on this invariant is identical "
                "within each host-matched benign/stego pair."
            ),
            "limitations": (
                "This is an oracle/reference and a deterministic invariant "
                "control, not a learned detector. Empirical support FPR for "
                "tiny q is resolution-limited by the finite benign sample; "
                "use the analytic q and randomized upper bound for very small "
                "FPR claims. Benign is synthetic uniform over the permutation "
                "group, not an empirical distribution of natural reorders."
            ),
        },
        "outputs": {
            "metrics_csv": str(summary_path),
            "metrics_csv_sha256": sha256_file(summary_path),
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("WP5A public support oracle and invariant baseline")
    print("pairs={}; benign support checks={}; stego decode checks={}".format(
        len(rows), benign_support_checks, payload_decode_checks
    ))
    print("metrics CSV {}".format(summary_path))
    print("metrics SHA256 {}".format(manifest["outputs"]["metrics_csv_sha256"]))
    print("manifest {}".format(manifest_path))
    print("\nTESTSET")
    for row in result_rows:
        if row["split"] == "testset":
            print(
                "  b={}: pairs/class={}; support TPR={:.6f}; support FPR={:.6f}; "
                "AUROC={:.6f}; AUPRC={:.6f}; q={:.9g}; oracle TPR@1%={:.6f}; "
                "TPR@0.1%={:.6f}".format(
                    row["payload_bits"], row["pairs_per_class"],
                    row["empirical_support_tpr"], row["empirical_support_fpr"],
                    row["support_oracle_auroc"],
                    row["support_oracle_auprc_average_precision"],
                    row["support_fraction_q"],
                    row["oracle_tpr_max_at_fpr_1pct"],
                    row["oracle_tpr_max_at_fpr_0_1pct"],
                )
            )
    print("WP5A_BASELINES=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
