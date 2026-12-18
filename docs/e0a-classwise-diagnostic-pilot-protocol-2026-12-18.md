# E0-A classwise diagnostic pilot — protocol

Date: 18 December 2026  
Status at registration: **PLANNED — NOT RUN**  
Project HEAD at planning: `728d948`  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Why this pilot

The paper-faithful E0-A reproduction is currently blocked by unresolved provenance:
- the locally searched roots contained no file matching the SCZ payload fingerprint reported by arXiv v1;
- the exact equivalence between the arXiv-v1 payload and the 2026 journal payload is not yet independently verified from the accessible publisher page;
- the local D1 population has 4,693 retained vectors, while the pinned reproduction guide describes approximately 5,000 and arXiv v1 describes approximately 50,000.

Do not let those blockers prevent useful, explicitly bounded pipeline diagnostics. This pilot uses a previously verified **synthetic inert E1 payload A**, not malware and not a paper payload. It tests the project-side classwise evaluation path and the X=22→23 boundary behaviour on the existing local D1 candidate. The outcome must never be labelled a faithful Model X-Ray reproduction.

## Fixed design

- Dataset: local candidate `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`, expected shape `(4693, 2864)`, dtype `float32`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Payload: `$HOME/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin`, expected SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`. Documentation identifies it as deterministic synthetic inert bytes; it is not the original Model X-Ray payload.
- Split: one repeat, NumPy `default_rng(seed=0)`, six training hosts (3 benign + 3 attacked), 300 held-out test hosts per class where available; same split across tested X values.
- X anchors: `1 22 23`. X=1 samples a low-bit anchor; X=22 and X=23 straddle the observed mantissa/representation boundary in the prior aggregate diagnostic. They are targeted probes, not a full curve.
- Detector: upstream FSL OSL Siamese CNN, `mode=ub`, same single trained detector per (repeat,X) for benign-only, attacked-only and combined evaluation.
- Runtime: CPU-only, 2 threads; TensorFlow initialization is not seeded by the current upstream runner or this pilot.
- Jobs: 3 detector trainings. No full 23-anchor sweep in this stage.

## Required outputs and checks

The runner must produce:
- `manifest.json` with project/upstream commits, D1 and payload hashes, split metadata, completed jobs and output hashes;
- `split_indices.json`;
- `fsl_osl_classwise.csv` with 6 class-specific rows;
- `classwise_balance_checks.csv` with 3 rows.

For each tested X, report:
- `a0`: benign-only accuracy;
- `ai`: attacked-only accuracy;
- combined balanced accuracy;
- the check `combined = (a0 + ai) / 2` within absolute error `1e-8`.

A successful run validates the wrapper/evaluation bookkeeping for these three diagnostic anchors only. It does not validate paper payload provenance, exact journal population, the full weighted metric, or the paper's headline results.

## Decision rule after the pilot

1. If all three jobs complete, all three balance identities pass, and the manifest hashes match the expected files, inspect the classwise results and decide whether the remaining 20 anchors are justified.
2. If the run fails, diagnose the first error; do not silently rerun the full grid.
3. Only after a complete 23-anchor classwise dataset exists may the corresponding one-repeat weighted metric curve be calculated. A single repeat remains a pilot, not a robust estimate of variability.
4. Keep this synthetic-surrogate result separate from the 690 historical runs, which used the unseeded upstream random-payload default, and separate from any future payload-faithful replication.

## Reproducibility / scope

This is a bounded diagnostic deviation under WP1. It does **not** close WP1's go/no-go, does not authorize WP2, does not alter the pinned upstream, and does not download, inspect as code, or execute malware.

The run should use a new output directory and refuse overwrite. Keep raw outputs local; record hashes and a summary in the repository after the user returns the run results.
