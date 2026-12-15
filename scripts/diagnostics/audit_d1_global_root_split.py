#!/usr/bin/env python3
"""Audit candidate joint GHRP STL10 root orders and 70/15/15 trial splits.

This is a read-only, stdlib-only diagnostic. It mirrors the relevant
ModelDatasetBase path logic from the pinned GHRP source:
  * enumerate child directories with Path.iterdir() (no sort);
  * append roots in the supplied order;
  * random.seed(42); random.shuffle(path_list);
  * split trial directories at int(0.70*N) and
    int(0.70*N) + int(0.15*N).

It does not open checkpoint files, import torch, load pickle files, vectorize
weights, create weights.npy, generate attacks, or train detectors.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
from collections import Counter
from pathlib import Path
from typing import Iterable


def sha256_lines(values: Iterable[str]) -> str:
    payload = "\n".join(values).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def enumerate_roots(specs: list[tuple[str, Path]]) -> tuple[list[dict], list[tuple[str, Path]]]:
    root_summary: list[dict] = []
    combined: list[tuple[str, Path]] = []

    for label, root in specs:
        root = root.expanduser().resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"{label} root is not a directory: {root}")

        # Preserve Path.iterdir() order exactly as GHRP does; do not sort.
        children = [child for child in root.iterdir() if child.is_dir()]
        root_summary.append({
            "label": label,
            "root": str(root),
            "trial_directory_count": len(children),
            "enumeration_sha256": sha256_lines(str(p) for p in children),
        })
        combined.extend((label, child.resolve()) for child in children)

    full_paths = [str(path) for _, path in combined]
    if len(full_paths) != len(set(full_paths)):
        raise ValueError("The same resolved trial path was enumerated more than once.")

    basename_to_roots: dict[str, set[str]] = {}
    for label, path in combined:
        basename_to_roots.setdefault(path.name, set()).add(label)
    collisions = {
        name: sorted(labels)
        for name, labels in basename_to_roots.items()
        if len(labels) > 1
    }

    return root_summary, combined


def make_split(
    combined: list[tuple[str, Path]],
) -> tuple[list[tuple[str, Path]], list[tuple[str, Path]], list[tuple[str, Path]], int, int]:
    shuffled = list(combined)
    # Equivalent to random.seed(42); random.shuffle(shuffled) in GHRP.
    random.Random(42).shuffle(shuffled)

    n = len(shuffled)
    train_end = int(0.70 * n)
    val_end = train_end + int(0.15 * n)
    return (
        shuffled[:train_end],
        shuffled[train_end:val_end],
        shuffled[val_end:],
        train_end,
        val_end,
    )


def summarize_split(items: list[tuple[str, Path]], labels: list[str]) -> dict:
    by_root = Counter(label for label, _ in items)
    return {
        "trial_count": len(items),
        "trials_by_root": {label: by_root.get(label, 0) for label in labels},
        "paths_sha256": sha256_lines(str(path) for _, path in items),
        "paths": [str(path) for _, path in items],
    }


def audit_candidate(
    name: str,
    specs: list[tuple[str, Path]],
    output_dir: Path,
    system: str,
) -> dict:
    roots, combined = enumerate_roots(specs)
    labels = [label for label, _ in specs]
    train, val, test, train_end, val_end = make_split(combined)
    shuffled = list(combined)
    random.Random(42).shuffle(shuffled)

    root_order = [str(path) for _, path in combined]
    shuffled_order = [str(path) for _, path in shuffled]
    doc = {
        "schema_version": 1,
        "diagnostic": "audit_d1_global_root_split",
        "candidate": name,
        "source_protocol": {
            "upstream_repository": "https://github.com/danigil/ModelXRay",
            "upstream_commit": "a880e332f556fc71faf8d3753931005d5d019339",
            "ghrp_repository": "https://github.com/ModelZoos/ModelZooDataset",
            "ghrp_commit": "efccaf3fc2e15dc55788f132d2341861be13312e",
            "path_enumeration": "Path.iterdir() child directories; no sort",
            "root_order": labels,
            "shuffle": "Python random.Random(42).shuffle; equivalent to random.seed(42)+random.shuffle",
            "split": [0.70, 0.15, 0.15],
            "split_arithmetic": "train=int(0.70*N); val_end=train+int(0.15*N); test=remainder",
            "unit": "trial directory; epochs/checkpoints are expanded after split",
        },
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "roots": roots,
        "total_trial_directories": len(combined),
        "basename_collisions_across_roots": {
            "count": len({
                path.name
                for _, path in combined
                if sum(1 for other_label, other_path in combined if other_path.name == path.name and other_label != _ ) > 0
            }),
        },
        "enumerated_path_order_sha256": sha256_lines(root_order),
        "shuffled_path_order_sha256": sha256_lines(shuffled_order),
        "split_boundaries": {
            "train_end_exclusive": train_end,
            "validation_end_exclusive": val_end,
        },
        "splits": {
            "train": summarize_split(train, labels),
            "validation": summarize_split(val, labels),
            "test": summarize_split(test, labels),
        },
        "limitations": [
            "This records the local filesystem Path.iterdir() order; another extraction/filesystem order may differ.",
            "The population candidate and requested epoch list are not decided by this script.",
            "No checkpoint contents or preprocessed pickle split memberships are inspected.",
        ],
    }

    # Store basename-collision examples without O(N^2) search.
    basename_roots: dict[str, set[str]] = {}
    for label, path in combined:
        basename_roots.setdefault(path.name, set()).add(label)
    collisions = {k: sorted(v) for k, v in basename_roots.items() if len(v) > 1}
    doc["basename_collisions_across_roots"] = {
        "count": len(collisions),
        "examples": dict(list(sorted(collisions.items()))[:20]),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{name}.json"
    output_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

    print(f"\n=== {name} ===")
    print(f"Roots: {', '.join(labels)}")
    for root in roots:
        print(f"  {root['label']}: {root['trial_directory_count']} trials")
    print(f"Total trials: {len(combined)}")
    print(
        "Split sizes: "
        f"train={len(train)}, validation={len(val)}, test={len(test)}"
    )
    for split_name, items in (("train", train), ("validation", val), ("test", test)):
        counts = Counter(label for label, _ in items)
        print(
            f"  {split_name} by root: "
            + ", ".join(f"{label}={counts.get(label, 0)}" for label in labels)
        )
    print(f"Enumeration SHA256: {doc['enumerated_path_order_sha256']}")
    print(f"Shuffled SHA256:    {doc['shuffled_path_order_sha256']}")
    print(f"Manifest: {output_path}")

    return doc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hyp-fix-root", required=True, type=Path)
    parser.add_argument("--hyp-rand-root", required=True, type=Path)
    parser.add_argument("--seed-root", required=True, type=Path)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports/raw/d1_global_root_split_audit"),
    )
    args = parser.parse_args()

    roots = {
        "hyp_fix": args.hyp_fix_root,
        "hyp_rand": args.hyp_rand_root,
        "seed": args.seed_root,
    }
    out = args.output_dir
    audit_candidate(
        "candidate_hyp_fix_plus_hyp_rand",
        [("hyp_fix", roots["hyp_fix"]), ("hyp_rand", roots["hyp_rand"])],
        out,
        platform.platform(),
    )
    audit_candidate(
        "candidate_all_three",
        [
            ("hyp_fix", roots["hyp_fix"]),
            ("hyp_rand", roots["hyp_rand"]),
            ("seed", roots["seed"]),
        ],
        out,
        platform.platform(),
    )
    audit_candidate(
        "candidate_seed_only",
        [("seed", roots["seed"])],
        out,
        platform.platform(),
    )

    print("\nNo checkpoints read; no tensors loaded; no weights or training produced.")


if __name__ == "__main__":
    main()
