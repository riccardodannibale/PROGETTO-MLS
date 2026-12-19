#!/usr/bin/env python3
"""WP4C: validate materialized benign/stego variants reconstructed from WP4B.

Loads the frozen D1 candidate and WP4B CSV manifest. It selects one host from
each GHRP split x source root x dropout stratum (12 hosts), then materializes
selected benign/stego permutations in memory only. It recovers the applied
permutation from the transformed checkpoint itself, ranks it, decodes the
stego payload, and validates function/schema/bit-pattern invariants.

No detector is trained and no modified checkpoint is written to disk.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import torch

from test_d1_function_preserving_permutations import (
    CANDIDATE,
    inverse_permutations,
    permute_state_dict,
    float32_multiset_sha256,
    schema_signature,
    exact_state_dict_bytes_equal,
)
from validate_d1_function_preserving_permutations_expanded import (
    ExpandedCheckpointCNN,
)
from audit_d1_canonicalizer_equivariance import (
    WIDTHS,
    canonical_orders,
    load_hosts,
    state_dict_sha256,
)
from build_d1_paired_permutation_manifest import (
    GROUP_ORDER,
    group_unrank,
    group_rank,
    decode_payload,
)
from audit_d1_native_order_content_prediction import LAYERS, SPLIT_ORDER

EXPECTED_PAIR_CSV_SHA256 = (
    "8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf"
)
EXPECTED_HOST_CSV_SHA256 = (
    "545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c"
)
EXPECTED_SPLITS = {"trainset": 3286, "valset": 704, "testset": 703}
SOURCE_ROOTS = (
    "tune_zoo_stl_small_hyperparameter_10_fixed_seeds",
    "tune_zoo_stl_small_hyperparameter_10_random_seeds",
)
DEFAULT_REPLICATES = (0, 4, 9)
DEFAULT_SEED = 20261221


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_head() -> str | None:
    root = Path(__file__).resolve().parents[2]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root,
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def select_stratified_hosts(hosts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One deterministic lexicographically first host per split/root/dropout."""
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for host in hosts:
        grouped[(host["split"], host["root"], host["dropout"])].append(host)

    selected: list[dict[str, Any]] = []
    for split in SPLIT_ORDER:
        for root in SOURCE_ROOTS:
            for dropout in ("0", "0.5"):
                candidates = sorted(
                    grouped.get((split, root, dropout), []),
                    key=lambda item: item["path"],
                )
                if not candidates:
                    raise RuntimeError(
                        "Missing host stratum: {}".format((split, root, dropout))
                    )
                selected.append(candidates[0])

    if len(selected) != 12 or len({host["path"] for host in selected}) != 12:
        raise RuntimeError("Expected 12 unique stratified hosts")
    return selected


def make_input(host_path: str, seed: int) -> torch.Tensor:
    material = "{}|{}".format(seed, host_path).encode("utf-8")
    local_seed = int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
    generator = torch.Generator(device="cpu")
    generator.manual_seed(local_seed % (2**63 - 1))
    return torch.randn((8, 3, 28, 28), generator=generator, device="cpu")


def tensor_permutations(rank: int) -> dict[str, torch.Tensor]:
    decoded = group_unrank(rank)
    return {
        name: torch.tensor(decoded[name], dtype=torch.long)
        for name in LAYERS
    }


def recovered_group_rank(state: dict[str, torch.Tensor]) -> tuple[int, dict]:
    """Recover the applied p from the checkpoint; canonicalizer yields p^-1."""
    inverse_order, ties = canonical_orders(state)
    if sum(ties.values()) != 0:
        raise RuntimeError("A transformed checkpoint has signature ties")
    applied = inverse_permutations(inverse_order)
    rank = group_rank({
        name: applied[name].detach().cpu().tolist()
        for name in LAYERS
    })
    return rank, inverse_order


def output_summary(model: ExpandedCheckpointCNN, state, x):
    model.load_state_dict(state, strict=True)
    model.eval()
    with torch.inference_mode():
        return model(x).detach().clone()


def validate_variant(
    host: dict[str, Any],
    canonical: dict[str, torch.Tensor],
    original: dict[str, torch.Tensor],
    original_hash: str,
    canonical_hash: str,
    baseline_logits: torch.Tensor,
    model: ExpandedCheckpointCNN,
    pair: dict[str, str],
    label: str,
    rank_value: int,
    expected_payload: int | None,
    expected_inside_support: bool | None,
    x: torch.Tensor,
) -> dict[str, Any]:
    perms = tensor_permutations(rank_value)
    variant = permute_state_dict(canonical, perms)

    observed_rank, inverse_order = recovered_group_rank(variant)
    recovered = permute_state_dict(variant, inverse_order)
    canonical_roundtrip = exact_state_dict_bytes_equal(canonical, recovered)
    canonical_hash_ok = state_dict_sha256(recovered) == canonical_hash

    decoded_payload = decode_payload(observed_rank, int(pair["payload_bits"]))
    inside_support = decoded_payload is not None
    if label == "stego":
        payload_ok = decoded_payload == expected_payload
    else:
        payload_ok = (
            inside_support == bool(expected_inside_support)
        )

    schema_ok = schema_signature(variant) == schema_signature(original)
    multiset_hash = float32_multiset_sha256(variant)
    multiset_ok = multiset_hash == float32_multiset_sha256(original)
    logits = output_summary(model, variant, x)
    diff = (baseline_logits - logits).abs()
    max_abs = float(diff.max().item())
    logits_ok = bool(torch.allclose(
        baseline_logits, logits, atol=1e-5, rtol=1e-4
    ))
    classes_ok = bool(torch.equal(
        baseline_logits.argmax(dim=1), logits.argmax(dim=1)
    ))

    row = {
        "pair_id": pair["pair_id"],
        "host_id": pair["host_id"],
        "canonical_host_id": pair["canonical_host_id"],
        "split": host["split"],
        "root": host["root"],
        "dropout": host["dropout"],
        "nlin": host["nlin"],
        "payload_bits": int(pair["payload_bits"]),
        "replicate": int(pair["replicate"]),
        "class": label,
        "manifest_rank": str(rank_value),
        "recovered_rank": str(observed_rank),
        "rank_recovery_exact": observed_rank == rank_value,
        "payload_decoded_integer": (
            "" if decoded_payload is None else str(decoded_payload)
        ),
        "payload_recovery_or_support_exact": payload_ok,
        "payload_inside_stego_support": inside_support,
        "canonical_roundtrip_byte_exact": canonical_roundtrip,
        "canonical_hash_matches": canonical_hash_ok,
        "schema_unchanged": schema_ok,
        "bitpattern_multiset_unchanged": multiset_ok,
        "multiset_sha256": multiset_hash,
        "logits_max_abs_error": max_abs,
        "logits_allclose": logits_ok,
        "classes_identical": classes_ok,
        "pass": all((
            observed_rank == rank_value,
            payload_ok,
            canonical_roundtrip,
            canonical_hash_ok,
            schema_ok,
            multiset_ok,
            logits_ok,
            classes_ok,
        )),
    }
    return row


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
                "wp4c_materialized_validation_20261219",
    )
    parser.add_argument(
        "--replicates", type=int, nargs="+",
        default=list(DEFAULT_REPLICATES),
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    replicates = tuple(sorted(set(args.replicates)))
    if not replicates or len(replicates) != len(args.replicates):
        parser.error("Replicates must be nonempty and unique")

    pair_dir = args.pair_dir.expanduser().resolve()
    hosts_csv_path = pair_dir / "wp4b_hosts.csv"
    pairs_csv_path = pair_dir / "wp4b_matched_pairs.csv"
    for path in (hosts_csv_path, pairs_csv_path):
        if not path.is_file():
            raise FileNotFoundError(path)

    hosts_sha = sha256_file(hosts_csv_path)
    pairs_sha = sha256_file(pairs_csv_path)
    if hosts_sha != EXPECTED_HOST_CSV_SHA256:
        raise RuntimeError(
            "WP4B host CSV hash mismatch: {}".format(hosts_sha)
        )
    if pairs_sha != EXPECTED_PAIR_CSV_SHA256:
        raise RuntimeError(
            "WP4B pair CSV hash mismatch: {}".format(pairs_sha)
        )

    out_dir = args.out_dir.expanduser().resolve()
    if out_dir.exists():
        raise FileExistsError("Output directory already exists: {}".format(out_dir))

    print("WP4C materialized benign/stego pair validation")
    print("Candidate: {}".format(CANDIDATE))
    print("WP4B pair CSV SHA256: {}".format(pairs_sha))
    print("WP4B host CSV SHA256: {}".format(hosts_sha))
    print("No checkpoint copies are written; variants exist in memory only.")
    print("Replicates selected per host/capacity: {}".format(replicates))

    pair_rows = load_csv(pairs_csv_path)
    pair_index = {row["pair_id"]: row for row in pair_rows}
    if len(pair_index) != len(pair_rows):
        raise RuntimeError("Duplicate pair IDs in WP4B pair CSV")

    all_hosts = load_hosts(CANDIDATE.expanduser().resolve())
    split_counts = Counter(host["split"] for host in all_hosts)
    if dict(split_counts) != EXPECTED_SPLITS or len(all_hosts) != 4693:
        raise RuntimeError(
            "Unexpected D1 candidate population/splits: {}".format(
                dict(split_counts)
            )
        )
    selected = select_stratified_hosts(all_hosts)
    selected_ids = {
        hashlib.sha256(host["path"].encode("utf-8")).hexdigest(): host
        for host in selected
    }
    if len(selected_ids) != 12:
        raise RuntimeError("Selected host IDs are not unique")

    chosen_pairs: dict[str, list[dict[str, str]]] = defaultdict(list)
    for pair in pair_rows:
        if pair["host_id"] in selected_ids:
            if int(pair["replicate"]) in replicates:
                chosen_pairs[pair["host_id"]].append(pair)

    expected_pairs = len(selected) * 4 * len(replicates)
    actual_pairs = sum(len(rows) for rows in chosen_pairs.values())
    if actual_pairs != expected_pairs:
        raise RuntimeError(
            "Selected pair count mismatch: {} != {}".format(
                actual_pairs, expected_pairs
            )
        )

    input_seed = args.seed
    result_rows: list[dict[str, Any]] = []
    pair_collision_count = 0
    expected_variants = expected_pairs * 2
    processed = 0

    for host_index, host in enumerate(selected, start=1):
        path_text = host["path"]
        host_id = hashlib.sha256(path_text.encode("utf-8")).hexdigest()
        if host_id not in selected_ids:
            raise RuntimeError("Selected host identity changed")
        raw_state = host["state"]
        raw_hash = state_dict_sha256(raw_state)

        host_manifest_rows = [
            row for row in load_csv(hosts_csv_path)
            if row["host_id"] == host_id
        ]
        if len(host_manifest_rows) != 1:
            raise RuntimeError("Host CSV missing/nonunique host ID " + host_id)
        host_manifest = host_manifest_rows[0]
        if (
            host_manifest["state_dict_sha256"] != raw_hash
            or host_manifest["split"] != host["split"]
        ):
            raise RuntimeError("WP4B host manifest identity/split mismatch")

        native_order, native_ties = canonical_orders(raw_state)
        if sum(native_ties.values()) != 0:
            raise RuntimeError("Unexpected content signature tie in WP4C host")
        canonical = permute_state_dict(raw_state, native_order)
        canonical_hash = state_dict_sha256(canonical)
        if canonical_hash != host_manifest["canonical_state_sha256"]:
            raise RuntimeError("Canonical host hash differs from WP4B host manifest")

        model = ExpandedCheckpointCNN(nlin=host["nlin"]).to("cpu").eval()
        baseline_logits = output_summary(model, raw_state, make_input(path_text, input_seed))
        canonical_logits = output_summary(model, canonical, make_input(path_text, input_seed))
        if not torch.allclose(baseline_logits, canonical_logits, atol=1e-5, rtol=1e-4):
            raise RuntimeError("Canonicalization changed host logits")
        if not torch.equal(baseline_logits.argmax(1), canonical_logits.argmax(1)):
            raise RuntimeError("Canonicalization changed host classes")

        # The global multiset signature is a deterministic permutation-
        # invariant baseline. It must match every benign and stego variant.
        baseline_multiset = float32_multiset_sha256(raw_state)
        x = make_input(path_text, input_seed)
        print(
            "HOST {}/12 split={} root={} dropout={} nlin={}".format(
                host_index, host["split"], host["root"],
                host["dropout"], host["nlin"]
            )
        )

        for pair in sorted(
            chosen_pairs[host_id],
            key=lambda row: (int(row["payload_bits"]), int(row["replicate"])),
        ):
            if pair["split"] != host["split"]:
                raise RuntimeError("Pair inherited wrong GHRP split")
            if pair["canonical_host_id"] != canonical_hash:
                raise RuntimeError("Pair canonical host hash mismatch")
            bits = int(pair["payload_bits"])
            replicate = int(pair["replicate"])
            if bits not in (16, 32, 64, 90):
                raise RuntimeError("Unexpected payload capacity")
            if replicate not in replicates:
                raise RuntimeError("Unexpected replicate in selected rows")

            payload = int(pair["payload_integer_audit_only"])
            expected_hex = payload.to_bytes((bits + 7) // 8, "big").hex()
            if pair["payload_hex_audit_only"] != expected_hex:
                raise RuntimeError("Payload hex/integer mismatch")
            benign_rank = int(pair["benign_group_rank"])
            stego_rank = int(pair["stego_group_rank"])
            if not (0 <= benign_rank < GROUP_ORDER and 0 <= stego_rank < GROUP_ORDER):
                raise RuntimeError("Manifest rank outside group")
            if benign_rank == stego_rank:
                pair_collision_count += 1

            for label, rank_value in (
                ("benign", benign_rank),
                ("stego", stego_rank),
            ):
                inside_flag = (
                    pair["benign_rank_inside_stego_support"].lower() == "true"
                    if label == "benign" else None
                )
                row = validate_variant(
                    host=host,
                    canonical=canonical,
                    original=raw_state,
                    original_hash=raw_hash,
                    canonical_hash=canonical_hash,
                    baseline_logits=baseline_logits,
                    model=model,
                    pair=pair,
                    label=label,
                    rank_value=rank_value,
                    expected_payload=payload if label == "stego" else None,
                    expected_inside_support=inside_flag,
                    x=x,
                )
                if row["multiset_sha256"] != baseline_multiset:
                    row["pass"] = False
                result_rows.append(row)
                processed += 1

        print("  validated variants: {}".format(processed))

    if processed != expected_variants:
        raise RuntimeError(
            "Variant count mismatch: {} != {}".format(
                processed, expected_variants
            )
        )

    failures = [row for row in result_rows if not row["pass"]]
    class_counts = Counter(row["class"] for row in result_rows)
    by_bits = Counter(str(row["payload_bits"]) for row in result_rows)
    by_split = Counter(row["split"] for row in result_rows)
    invariant_hashes = defaultdict(set)
    for row in result_rows:
        invariant_hashes[row["host_id"]].add(row["multiset_sha256"])
    hosts_with_multiple_invariants = [
        host_id for host_id, hashes in invariant_hashes.items()
        if len(hashes) != 1
    ]

    if hosts_with_multiple_invariants:
        raise RuntimeError("Permutation-invariant multiset changed within host")

    expected_class_count = expected_pairs
    if class_counts != Counter({"benign": expected_class_count, "stego": expected_class_count}):
        raise RuntimeError("Unexpected class balance: {}".format(dict(class_counts)))

    out_dir.mkdir(parents=True, exist_ok=False)
    output_csv = out_dir / "wp4c_variant_validation.csv"
    fields = list(result_rows[0].keys())
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result_rows)

    manifest = {
        "run_id": "WP4C-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "status": "PASS" if not failures else "FAIL",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_commit": project_head(),
        "candidate_dataset": str(CANDIDATE),
        "pair_manifest_dir": str(pair_dir),
        "pair_csv_sha256": pairs_sha,
        "host_csv_sha256": hosts_sha,
        "candidate_dataset_sha256": sha256_file(CANDIDATE),
        "sample": {
            "hosts": len(selected),
            "strata": "one deterministic first host per GHRP split x source root x dropout",
            "replicates": list(replicates),
            "payload_bits": [16, 32, 64, 90],
            "matched_pairs": expected_pairs,
            "variants": processed,
            "class_counts": dict(class_counts),
        },
        "checks": {
            "rank_recovery_exact": sum(bool(r["rank_recovery_exact"]) for r in result_rows),
            "payload_recovery_or_support_exact": sum(bool(r["payload_recovery_or_support_exact"]) for r in result_rows),
            "canonical_roundtrip_byte_exact": sum(bool(r["canonical_roundtrip_byte_exact"]) for r in result_rows),
            "canonical_hash_matches": sum(bool(r["canonical_hash_matches"]) for r in result_rows),
            "schema_unchanged": sum(bool(r["schema_unchanged"]) for r in result_rows),
            "bitpattern_multiset_unchanged": sum(bool(r["bitpattern_multiset_unchanged"]) for r in result_rows),
            "logits_allclose": sum(bool(r["logits_allclose"]) for r in result_rows),
            "classes_identical": sum(bool(r["classes_identical"]) for r in result_rows),
            "failures": len(failures),
            "exact_benign_stego_rank_collisions": pair_collision_count,
            "permutation_invariant_hashes_per_host": "exactly one",
        },
        "scope": (
            "Representative WP4C sample, not all 4693 hosts or all 375440 variants. "
            "Synthetic inputs in CPU FP32 eval mode. The global float32 multiset "
            "hash is an exact invariant, so any detector using only that invariant "
            "must assign identical values to both classes. No detector trained."
        ),
        "outputs": {
            "variant_csv": str(output_csv),
            "variant_csv_sha256": sha256_file(output_csv),
        },
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nSUMMARY")
    print("hosts={}; pairs={}; variants={}".format(
        len(selected), expected_pairs, processed
    ))
    print("class_counts={}".format(dict(class_counts)))
    print("rank_recovery={}/{}".format(
        manifest["checks"]["rank_recovery_exact"], processed
    ))
    print("payload_recovery_or_support={}/{}".format(
        manifest["checks"]["payload_recovery_or_support_exact"], processed
    ))
    print("canonical_roundtrip={}/{}".format(
        manifest["checks"]["canonical_roundtrip_byte_exact"], processed
    ))
    print("schema={}/{}; bitpattern_multiset={}/{}".format(
        manifest["checks"]["schema_unchanged"], processed,
        manifest["checks"]["bitpattern_multiset_unchanged"], processed
    ))
    print("logits={}/{}; classes={}/{}".format(
        manifest["checks"]["logits_allclose"], processed,
        manifest["checks"]["classes_identical"], processed
    ))
    print("failures={}; rank_collisions={}".format(
        len(failures), pair_collision_count
    ))
    print("WP4C_VARIANT_VALIDATION={}".format(manifest["status"]))
    print("VARIANT_CSV {}".format(output_csv))
    print("VARIANT_CSV_SHA256 {}".format(manifest["outputs"]["variant_csv_sha256"]))
    print("MANIFEST {}".format(manifest_path))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
