#!/usr/bin/env python3
"""Build a deterministic host-matched benign/stego permutation-rank manifest.

This is WP4B's compact design-table generator. It does NOT materialize or save
permuted checkpoints, train detectors, or expose payload/rank metadata as
detector features. Every pair points to one canonicalized host and contains
one benign group rank plus one stego group rank encoding an inert random b-bit
integer. The original GHRP split is inherited by both variants.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import random
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import torch

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    ROOT,
    SOURCE_ROOTS,
    exact_state_dict_bytes_equal,
    float32_multiset_sha256,
    inverse_permutations,
    metadata,
    permute_state_dict,
    schema_signature,
)
from audit_d1_canonicalizer_equivariance import (
    canonical_orders,
    load_hosts,
    state_dict_sha256,
    WIDTHS,
)
from audit_d1_native_order_content_prediction import LAYERS, SPLIT_ORDER

# The product-group rank uses this factor order, with the final factor least
# significant: conv1, conv2, conv3, fc1.
GROUP_FACTORS = tuple((name, WIDTHS[name]) for name in LAYERS)
GROUP_ORDER = math.prod(math.factorial(width) for _, width in GROUP_FACTORS)
MAX_INTEGER_BITS = math.floor(math.log2(GROUP_ORDER))

# Public affine permutation of Z_N. gcd(A,N)=1, so it is bijective and its
# restriction to [0,2^b) is injective for every selected b <= floor(log2 N).
AFFINE_MULTIPLIER = 1_000_000_007
AFFINE_OFFSET_RAW = 3141592653589793238462643383279
AFFINE_OFFSET = AFFINE_OFFSET_RAW % GROUP_ORDER
AFFINE_INVERSE = pow(AFFINE_MULTIPLIER, -1, GROUP_ORDER)

DEFAULT_BITS = (16, 32, 64, 90)
DEFAULT_REPEATS = 10
DEFAULT_SEED = 20261220


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_head() -> str | None:
    project_root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def derived_seed(base_seed: int, host_path: str, bits: int,
                 replicate: int, purpose: str) -> int:
    material = "{}|{}|{}|{}|{}".format(
        base_seed, host_path, bits, replicate, purpose
    ).encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:16], "big")


def permutation_rank(permutation: list[int] | tuple[int, ...],
                     width: int) -> int:
    """Rank one permutation in [0,width!) using lexicographic Lehmer code."""
    values = [int(value) for value in permutation]
    if len(values) != width or sorted(values) != list(range(width)):
        raise ValueError("Invalid permutation for width {}".format(width))

    available = list(range(width))
    result = 0
    for index, value in enumerate(values):
        digit = available.index(value)
        result += digit * math.factorial(width - index - 1)
        available.pop(digit)
    return result


def permutation_unrank(rank: int, width: int) -> list[int]:
    """Invert lexicographic Lehmer ranking."""
    total = math.factorial(width)
    if not 0 <= rank < total:
        raise ValueError("Permutation rank outside [0,width!)")

    available = list(range(width))
    result: list[int] = []
    remainder = int(rank)
    for index in range(width):
        factor = math.factorial(width - index - 1)
        digit, remainder = divmod(remainder, factor)
        if digit >= len(available):
            raise RuntimeError("Invalid Lehmer digit")
        result.append(available.pop(digit))
    if remainder != 0:
        raise RuntimeError("Lehmer unrank left a nonzero remainder")
    return result


def group_rank(permutations: dict[str, list[int]]) -> int:
    """Rank an element of S8 x S6 x S4 x S20 in [0,GROUP_ORDER)."""
    result = 0
    for name, width in GROUP_FACTORS:
        result = (
            result * math.factorial(width)
            + permutation_rank(permutations[name], width)
        )
    return result


def group_unrank(rank: int) -> dict[str, list[int]]:
    """Invert mixed-radix ranking of the product of symmetric groups."""
    if not 0 <= rank < GROUP_ORDER:
        raise ValueError("Group rank outside [0,GROUP_ORDER)")

    remainder = int(rank)
    digits: dict[str, int] = {}
    for name, width in reversed(GROUP_FACTORS):
        radix = math.factorial(width)
        digits[name] = remainder % radix
        remainder //= radix
    if remainder != 0:
        raise RuntimeError("Mixed-radix unrank left a nonzero remainder")

    return {
        name: permutation_unrank(digits[name], width)
        for name, width in GROUP_FACTORS
    }


def encode_payload(payload: int) -> int:
    if not 0 <= payload < GROUP_ORDER:
        raise ValueError("Payload integer outside group order")
    return (AFFINE_MULTIPLIER * payload + AFFINE_OFFSET) % GROUP_ORDER


def decode_payload(group_element_rank: int, bits: int) -> int | None:
    if not 0 <= group_element_rank < GROUP_ORDER:
        raise ValueError("Group-element rank outside [0,N)")
    candidate = (
        AFFINE_INVERSE * (group_element_rank - AFFINE_OFFSET)
    ) % GROUP_ORDER
    return candidate if candidate < (1 << bits) else None


def validate_codec(bits: tuple[int, ...], seed: int) -> dict[str, Any]:
    """Boundary and deterministic random round trips before dataset creation."""
    if math.gcd(AFFINE_MULTIPLIER, GROUP_ORDER) != 1:
        raise RuntimeError("Affine multiplier is not invertible modulo N")

    rng = random.Random(seed ^ 0x57403442)
    test_ranks = {0, 1, GROUP_ORDER - 1}
    for _ in range(1000):
        test_ranks.add(rng.randrange(GROUP_ORDER))

    group_roundtrips = 0
    for rank in sorted(test_ranks):
        recovered = group_rank(group_unrank(rank))
        if recovered != rank:
            raise RuntimeError(
                "Product-group rank/unrank failed for rank {}".format(rank)
            )
        group_roundtrips += 1

    payload_roundtrips = 0
    for width in bits:
        test_payloads = {0, 1, (1 << width) - 1}
        for _ in range(250):
            test_payloads.add(rng.getrandbits(width))
        for payload in sorted(test_payloads):
            group_element_rank = encode_payload(payload)
            decoded = decode_payload(group_element_rank, width)
            if decoded != payload:
                raise RuntimeError(
                    "Payload codec failed for {}-bit value {}".format(
                        width, payload
                    )
                )
            if group_rank(group_unrank(group_element_rank)) != group_element_rank:
                raise RuntimeError("Encoded rank did not round-trip through Lehmer code")
            payload_roundtrips += 1

    return {
        "group_rank_unrank_checks": group_roundtrips,
        "payload_encode_decode_checks": payload_roundtrips,
        "affine_multiplier_gcd_with_N": math.gcd(
            AFFINE_MULTIPLIER, GROUP_ORDER
        ),
    }


def canonicalize_host(host: dict[str, Any]) -> tuple[dict[str, torch.Tensor], str, str]:
    """Rebuild and validate this host's deterministic canonical representative."""
    state = host["state"]
    native_order, ties = canonical_orders(state)
    if sum(ties.values()) != 0:
        raise RuntimeError(
            "Duplicate signatures for host {}".format(host["path"])
        )

    canonical = permute_state_dict(state, native_order)
    canonical_order, canonical_ties = canonical_orders(canonical)
    identity = {
        name: torch.arange(WIDTHS[name], dtype=torch.long)
        for name in LAYERS
    }
    if sum(canonical_ties.values()) != 0 or any(
        not torch.equal(canonical_order[name], identity[name])
        for name in LAYERS
    ):
        raise RuntimeError(
            "Canonical form is not an identity fixed point for {}".format(
                host["path"]
            )
        )

    restored = permute_state_dict(
        canonical, inverse_permutations(native_order)
    )
    if not exact_state_dict_bytes_equal(state, restored):
        raise RuntimeError(
            "Native/canonical round trip is not byte-exact for {}".format(
                host["path"]
            )
        )
    if schema_signature(state) != schema_signature(canonical):
        raise RuntimeError("Canonicalization changed tensor schema")
    if float32_multiset_sha256(state) != float32_multiset_sha256(canonical):
        raise RuntimeError("Canonicalization changed float32 bit-pattern multiset")

    return canonical, state_dict_sha256(state), state_dict_sha256(canonical)


def write_csv(path: Path, rows: list[dict[str, Any]],
              fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path.home() / "mlsec-local" / "runs" /
                "wp4b_pair_manifest_20261219",
    )
    parser.add_argument(
        "--repeats-per-host", type=int, default=DEFAULT_REPEATS
    )
    parser.add_argument(
        "--bits", type=int, nargs="+", default=list(DEFAULT_BITS)
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    bits = tuple(sorted(set(args.bits)))
    if args.repeats_per_host < 1:
        parser.error("--repeats-per-host must be positive")
    if not bits or any(value < 1 or value > MAX_INTEGER_BITS for value in bits):
        parser.error(
            "Every payload capacity must be in [1,{}] bits".format(
                MAX_INTEGER_BITS
            )
        )
    if len(bits) != len(args.bits):
        parser.error("Duplicate payload capacities are not allowed")

    if math.gcd(AFFINE_MULTIPLIER, GROUP_ORDER) != 1:
        raise RuntimeError("Public affine map is not a permutation of Z_N")

    candidate = CANDIDATE.expanduser().resolve()
    if not candidate.is_file():
        raise FileNotFoundError(candidate)
    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=False)

    print("WP4B host-matched benign/stego rank-manifest generation")
    print("Candidate: {}".format(candidate))
    print("No checkpoint copies, payload binaries, or detector models are written.")
    print("Group order N={}; log2(N)={:.12f}; max integer payload={} bits".format(
        GROUP_ORDER, math.log2(GROUP_ORDER), MAX_INTEGER_BITS
    ))
    print("Bits: {}; repeats per host/capacity: {}".format(bits, args.repeats_per_host))
    print("Public affine rank map: (A * payload + C) mod N")
    print("A={}; C={}; A_inverse={}".format(
        AFFINE_MULTIPLIER, AFFINE_OFFSET, AFFINE_INVERSE
    ))

    codec_checks = validate_codec(bits, args.seed)
    print("Codec self-tests: {}".format(codec_checks))

    hosts = load_hosts(candidate)
    if len(hosts) != 4693:
        raise RuntimeError(
            "Expected 4693 D1 hosts from the audited cohort, got {}".format(
                len(hosts)
            )
        )

    host_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    path_ids: set[str] = set()
    canonical_to_splits: dict[str, set[str]] = defaultdict(set)
    canonical_metadata: dict[str, dict[str, str]] = {}
    host_id_to_path: dict[str, str] = {}

    expected_split_counts = {
        "trainset": 3286,
        "valset": 704,
        "testset": 703,
    }
    actual_split_counts = Counter(host["split"] for host in hosts)
    if dict(actual_split_counts) != expected_split_counts:
        raise RuntimeError(
            "Unexpected GHRP host split counts: {}".format(
                dict(actual_split_counts)
            )
        )

    seen_pair_ids: set[str] = set()
    benign_support_hits = Counter()
    pairs_per_split = Counter()
    pairs_per_bits = Counter()
    progress_step = max(1, len(hosts) // 10)

    for host_index, host in enumerate(hosts, start=1):
        path_text = str(host["path"])
        host_id = hashlib.sha256(path_text.encode("utf-8")).hexdigest()
        if host_id in path_ids:
            raise RuntimeError("Duplicate host path hash: " + host_id)
        path_ids.add(host_id)
        host_id_to_path[host_id] = path_text

        canonical, raw_hash, canonical_hash = canonicalize_host(host)
        canonical_to_splits[canonical_hash].add(host["split"])
        canonical_metadata.setdefault(canonical_hash, {
            "split": host["split"],
            "root": host["root"],
        })

        host_rows.append({
            "host_id": host_id,
            "canonical_host_id": canonical_hash,
            "trial": Path(path_text).name,
            "split": host["split"],
            "root": host["root"],
            "dropout": host["dropout"],
            "nlin": host["nlin"],
            "state_dict_sha256": raw_hash,
            "canonical_state_sha256": canonical_hash,
            "signature_ties": 0,
            "canonical_fixed_point": True,
            "native_roundtrip_byte_exact": True,
        })

        for width in bits:
            seen_payloads: set[int] = set()
            seen_stego_ranks: set[int] = set()
            seen_benign_ranks: set[int] = set()

            for replicate in range(args.repeats_per_host):
                pair_id = "{}-b{}-r{:02d}".format(host_id, width, replicate)
                if pair_id in seen_pair_ids:
                    raise RuntimeError("Duplicate pair ID: " + pair_id)
                seen_pair_ids.add(pair_id)

                payload_seed = derived_seed(
                    args.seed, path_text, width, replicate, "payload"
                )
                benign_seed = derived_seed(
                    args.seed, path_text, width, replicate, "benign"
                )
                payload_rng = random.Random(payload_seed)
                benign_rng = random.Random(benign_seed)

                payload = payload_rng.getrandbits(width)
                while payload in seen_payloads:
                    payload = payload_rng.getrandbits(width)
                seen_payloads.add(payload)

                stego_rank = encode_payload(payload)
                if stego_rank in seen_stego_ranks:
                    raise RuntimeError("Duplicate stego rank for host/capacity")
                seen_stego_ranks.add(stego_rank)

                benign_rank = benign_rng.randrange(GROUP_ORDER)
                while (
                    benign_rank in seen_benign_ranks
                    or benign_rank == stego_rank
                ):
                    benign_rank = benign_rng.randrange(GROUP_ORDER)
                seen_benign_ranks.add(benign_rank)

                # Explicitly test both generated ranks against the product-group
                # Lehmer codec, and test exact recovery of the inert payload.
                if group_rank(group_unrank(benign_rank)) != benign_rank:
                    raise RuntimeError("Benign group-rank round trip failed")
                if group_rank(group_unrank(stego_rank)) != stego_rank:
                    raise RuntimeError("Stego group-rank round trip failed")
                if decode_payload(stego_rank, width) != payload:
                    raise RuntimeError("Stego payload did not decode exactly")

                benign_decoded = decode_payload(benign_rank, width)
                benign_in_support = benign_decoded is not None
                benign_support_hits[width] += int(benign_in_support)

                payload_hex = payload.to_bytes(
                    (width + 7) // 8, byteorder="big"
                ).hex()
                pair_rows.append({
                    "pair_id": pair_id,
                    "host_id": host_id,
                    "canonical_host_id": canonical_hash,
                    "trial": Path(path_text).name,
                    "split": host["split"],
                    "root": host["root"],
                    "dropout": host["dropout"],
                    "nlin": host["nlin"],
                    "payload_bits": width,
                    "replicate": replicate,
                    "benign_group_rank": str(benign_rank),
                    "stego_group_rank": str(stego_rank),
                    "payload_integer_audit_only": str(payload),
                    "payload_hex_audit_only": payload_hex,
                    "benign_seed": str(benign_seed),
                    "payload_seed": str(payload_seed),
                    "benign_rank_inside_stego_support": benign_in_support,
                    "pair_ranks_distinct": benign_rank != stego_rank,
                })
                pairs_per_split[host["split"]] += 1
                pairs_per_bits[width] += 1

        if (
            host_index % progress_step == 0
            or host_index == len(hosts)
        ):
            print("  processed {}/{} hosts; pairs={}".format(
                host_index, len(hosts), len(pair_rows)
            ))

    cross_split_duplicate_groups = {
        canonical_id: sorted(splits)
        for canonical_id, splits in canonical_to_splits.items()
        if len(splits) > 1
    }
    if cross_split_duplicate_groups:
        preview = list(cross_split_duplicate_groups.items())[:5]
        raise RuntimeError(
            "Canonical-equivalent hosts cross GHRP splits; regroup before use: "
            + repr(preview)
        )

    expected_pairs = len(hosts) * len(bits) * args.repeats_per_host
    if len(host_rows) != len(hosts) or len(pair_rows) != expected_pairs:
        raise RuntimeError(
            "Wrong row counts: hosts={} expected={}, pairs={} expected={}".format(
                len(host_rows), len(hosts), len(pair_rows), expected_pairs
            )
        )
    if len(seen_pair_ids) != len(pair_rows):
        raise RuntimeError("Pair IDs are not unique")
    if any(not row["pair_ranks_distinct"] for row in pair_rows):
        raise RuntimeError("At least one benign/stego pair has identical ranks")

    expected_by_split = {
        name: count * len(bits) * args.repeats_per_host
        for name, count in expected_split_counts.items()
    }
    if dict(pairs_per_split) != expected_by_split:
        raise RuntimeError(
            "Unexpected pair counts by split: {}".format(dict(pairs_per_split))
        )
    expected_by_bits = {
        width: len(hosts) * args.repeats_per_host
        for width in bits
    }
    if dict(pairs_per_bits) != expected_by_bits:
        raise RuntimeError(
            "Unexpected pair counts by bit capacity: {}".format(
                dict(pairs_per_bits)
            )
        )

    host_fields = [
        "host_id", "canonical_host_id", "trial", "split", "root",
        "dropout", "nlin", "state_dict_sha256", "canonical_state_sha256",
        "signature_ties", "canonical_fixed_point",
        "native_roundtrip_byte_exact",
    ]
    pair_fields = [
        "pair_id", "host_id", "canonical_host_id", "trial", "split",
        "root", "dropout", "nlin", "payload_bits", "replicate",
        "benign_group_rank", "stego_group_rank",
        "payload_integer_audit_only", "payload_hex_audit_only",
        "benign_seed", "payload_seed",
        "benign_rank_inside_stego_support", "pair_ranks_distinct",
    ]

    host_csv = out_dir / "wp4b_hosts.csv"
    pair_csv = out_dir / "wp4b_matched_pairs.csv"
    write_csv(host_csv, host_rows, host_fields)
    write_csv(pair_csv, pair_rows, pair_fields)

    support_fraction = {
        str(width): (1 << width) / GROUP_ORDER for width in bits
    }
    fpr_budgets = (0.01, 0.001)
    tpr_bounds = {
        str(width): {
            str(alpha): min(1.0, alpha / support_fraction[str(width)])
            for alpha in fpr_budgets
        }
        for width in bits
    }

    manifest = {
        "run_id": "WP4B-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "MANIFEST_READY",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "candidate_dataset": str(candidate),
        "candidate_dataset_sha256": sha256_file(candidate),
        "weights_cache": str(ROOT / "stl10" / "weights.npy"),
        "weights_cache_sha256": (
            sha256_file(ROOT / "stl10" / "weights.npy")
            if (ROOT / "stl10" / "weights.npy").is_file() else None
        ),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "numpy_version": np.__version__,
        "base_seed": args.seed,
        "repeats_per_host_and_capacity": args.repeats_per_host,
        "payload_bits": list(bits),
        "group": {
            "factors": {name: width for name, width in GROUP_FACTORS},
            "order": GROUP_ORDER,
            "log2_order": math.log2(GROUP_ORDER),
            "max_integer_payload_bits": MAX_INTEGER_BITS,
            "rank_convention": (
                "Lexicographic Lehmer rank per layer; mixed-radix product "
                "order conv1, conv2, conv3, fc1 (fc1 least significant)."
            ),
        },
        "public_payload_rank_codec": {
            "name": "affine_bijection_mod_N_v1",
            "multiplier_A": AFFINE_MULTIPLIER,
            "offset_C": AFFINE_OFFSET,
            "inverse_A": AFFINE_INVERSE,
            "gcd_A_N": math.gcd(AFFINE_MULTIPLIER, GROUP_ORDER),
            "encode": "stego_rank = (A * payload_integer + C) mod N",
            "decode": "payload_integer = (A_inverse * (stego_rank - C)) mod N; accept iff payload_integer < 2^b",
            "key_status": "public; constants are stored in this manifest",
            "injective_on_payload_domain": True,
            "payload_generation": (
                "Uniform inert synthetic b-bit integers from deterministic "
                "SHA256-derived per-host/per-pair PRNG streams."
            ),
        },
        "sampling": {
            "benign": "Uniform randrange(N), deterministic per-host/pair RNG stream.",
            "stego": "Encode a uniform b-bit inert payload through the public affine bijection.",
            "host_matching": "One benign and one stego rank share pair_id, canonical host, bit capacity and replicate.",
            "split_semantics": "Both variants inherit the exact original GHRP split of their host; canonical-equivalent states are checked not to cross splits.",
            "payload_and_rank_columns": "Audit/reconstruction metadata only; never detector features.",
        },
        "counts": {
            "hosts": len(host_rows),
            "unique_canonical_host_groups": len(canonical_to_splits),
            "canonical_duplicate_groups_within_split": (
                len(host_rows) - len(canonical_to_splits)
            ),
            "pairs": len(pair_rows),
            "variants": 2 * len(pair_rows),
            "pairs_by_split": dict(pairs_per_split),
            "pairs_by_bits": {str(k): v for k, v in pairs_per_bits.items()},
            "variants_per_class": len(pair_rows),
            "benign_ranks_inside_stego_support_by_bits": {
                str(k): v for k, v in benign_support_hits.items()
            },
            "expected_pairs": expected_pairs,
        },
        "theory": {
            "support_fraction_q": support_fraction,
            "fpr_budgets": list(fpr_budgets),
            "oracle_tpr_upper_bound": tpr_bounds,
            "formula": "TPR_max(alpha) = min(1, alpha/q), q=2^b/N",
            "assumption": (
                "Public canonicalizer and public affine rank codec known; "
                "benign group elements uniform over all N permutations; "
                "stego group elements uniform over an injective support of size 2^b."
            ),
        },
        "codec_self_tests": codec_checks,
        "outputs": {
            "hosts_csv": str(host_csv),
            "hosts_csv_sha256": sha256_file(host_csv),
            "pairs_csv": str(pair_csv),
            "pairs_csv_sha256": sha256_file(pair_csv),
        },
        "scope_note": (
            "This is a compact rank/pair specification, not materialized model "
            "checkpoints and not a detector dataset of numeric features. WP4C "
            "must materialize/validate representative variants, confirm exact "
            "payload decoding and function preservation, and run invariant "
            "baseline/leakage checks before WP5."
        ),
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nSUMMARY")
    print("hosts={}; canonical_groups={}".format(
        len(host_rows), len(canonical_to_splits)
    ))
    print("pairs={}; variants={}".format(len(pair_rows), 2 * len(pair_rows)))
    print("pairs_by_split={}".format(dict(pairs_per_split)))
    print("pairs_by_bits={}".format(dict(pairs_per_bits)))
    print("benign_inside_stego_support={}".format(dict(benign_support_hits)))
    print("PAIR_MANIFEST=MANIFEST_READY")
    print("HOST_CSV {}".format(host_csv))
    print("HOST_CSV_SHA256 {}".format(manifest["outputs"]["hosts_csv_sha256"]))
    print("PAIR_CSV {}".format(pair_csv))
    print("PAIR_CSV_SHA256 {}".format(manifest["outputs"]["pairs_csv_sha256"]))
    print("MANIFEST {}".format(manifest_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
