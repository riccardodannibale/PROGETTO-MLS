# E0-A — classwise boundary diagnostic pilot results

Date: 18 December 2026  
Run ID: `E0A-CLASSWISE-20261218T103442Z`  
Project commit used by runner: `54702d95dec08d1bb9256ad58f450a05f6d04cefe73a4fa2b907b524263ebb5c`  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## 1. Execution status

**COMPLETE — 3/3 training jobs, 6 class-specific score rows, 3 balance checks passed.**

The user executed `scripts/diagnostics/run_exp1_fsl_classwise_pilot.py` in CPU mode with:
- `--n-repeats 1`
- `--x-range 1 22 23`
- `--seed 0`
- `--mode ub`
- `--n-test 300`
- `--num-threads 2`

The run lasted approximately 11 minutes 21 seconds wall-clock (manifest created 10:34:42 UTC and finished 10:46:03 UTC). Per-job elapsed times were 221.669 s (X=1), 236.445 s (X=22), and 226.528 s (X=23).

## 2. Inputs and provenance

- D1 candidate: `/home/ricca/data/modelxray/ghrp_zoos/stl10/weights.npy`
- D1 shape/dtype: `(4693, 2864)`, `float32`
- D1 SHA-256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Payload: `/home/ricca/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin`
- Payload SHA-256: `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`
- Payload type: deterministic synthetic inert E1 surrogate, explicitly **not** the Model X-Ray malware payload.
- Attack mode: upstream FSL OSL, `ub`.
- Train population: six hosts, 3 benign + 3 attacked.
- Test population: 300 benign and 300 attacked examples per X.
- NumPy split seed: 0.
- TensorFlow initialization: unseeded.

The same training and test indices were reused for all three X anchors:
- train index SHA-256: `5edf8c0771f290a10dd16bd69897d072bca124d34badd383aab872ec1b56ffb3`
- test index SHA-256: `29712bb398ef89e99ae966640c14e71aa5d669f2b52dc8ad8ab11b8c3fd2b663`

## 3. Class-specific metrics

All values are accuracies over 300 examples per class.

| X | Centroid benign a0 | Centroid attacked ai | Centroid balanced | 1-NN benign a0 | 1-NN attacked ai | 1-NN balanced |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.7767 | 0.2200 | 0.4983 | 0.5100 | 0.4900 | 0.5000 |
| 22 | 0.7833 | 0.5267 | 0.6550 | 0.2767 | 0.9600 | 0.6183 |
| 23 | 0.4000 | 0.9367 | 0.6683 | 0.6667 | 0.9000 | 0.7833 |

Balanced accuracy was independently computed from the class-specific scores and compared to the runner's combined-set evaluation.

Maximum absolute identity error:
- centroid: `5.551115123125783e-17`
- 1-NN: `0.0`

All three per-X checks passed the configured tolerance `1e-8`.

## 4. Output integrity

Output directory (local, not committed):  
`/home/ricca/mlsec-local/runs/e0a_classwise_synthA_boundary_20261218`

Manifest:
- status: `complete`
- rows in classwise CSV: 6
- rows in balance-check CSV: 3
- classwise CSV SHA-256: `46a82df56a0f514e9e9dc0d0e715fe7cbdf3c260ebb9b582c9707778d016adec`
- balance-check CSV SHA-256: `8a29e40fc54d2ed3ca649876ea4f5612117e949c19f5827cfa100abf01909e50`

Raw outputs and manifest remain in the local run directory; this repository stores the provenance and result summary only.

## 5. Interpretation

1. At X=1, combined balanced accuracy is essentially chance for both methods (centroid 0.4983; 1-NN 0.5000), although centroid class-specific results are strongly asymmetric (benign 0.7767 vs attacked 0.2200).
2. At X=22, both combined accuracies are above chance (centroid 0.6550; 1-NN 0.6183), but 1-NN is highly asymmetric (0.2767 benign vs 0.9600 attacked).
3. At X=23, centroid balanced accuracy is 0.6683 and 1-NN is 0.7833. Class-specific balance shifts substantially compared with X=22.

These are descriptive observations from one split and one unseeded TensorFlow initialization per X. A separate detector is trained at each anchor; therefore cross-X changes cannot yet be attributed solely to X rather than model-initialization variability. The selected E1 payload is synthetic and inert, not the paper payload. The dataset is the 4,693-row local candidate, not an author-confirmed journal D1 snapshot.

## 6. What this pilot establishes — and does not establish

Established:
- the classwise wrapper ran end-to-end for three anchors;
- it used the same deterministic NumPy split across anchors;
- the separate benign-only, attacked-only and combined evaluations are internally consistent;
- the run manifest records exact input hashes and outputs.

Not established:
- paper-faithful payload or journal-version equivalence;
- exact journal D1 population provenance;
- the full X=1…23 weighted metric curve;
- robustness across repeats / TensorFlow initializations;
- the paper's headline performance or baseline advantage;
- the WP1 go/no-go.

## 7. Recommended next experiment

Before a 23-anchor sweep, repeat the same three targeted anchors under two additional NumPy split seeds (for example 1 and 2), with one repeat each and the same synthetic payload. This adds six trainings and tests whether the classwise patterns and X=22→23 behaviour persist across data splits and unseeded model initializations. If the qualitative result remains, then consider the full 23-anchor diagnostic curve; continue to label it synthetic-surrogate and keep it separate from faithful reproduction.

**WP1: IN PROGRESS — E0 GO/NO-GO NOT PASSED. WP2: BLOCKED.**  
No malware was downloaded or executed.
