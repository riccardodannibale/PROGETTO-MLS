# E0-A fixed-payload X=1 / X=8 diagnostic

Date: 2026-12-19  
Run directory: `$HOME/mlsec-local/runs/e0a_fixed_payload_x1_x8_20261219`  
Status: **2/2 jobs complete; raw manifest/CSV hash audit PASS**

## Design

- Pinned upstream: `a880e332f556fc71faf8d3753931005d5d019339`.
- D1: local candidate `weights.npy`, expected SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Payload: synthetic inert E1 payload A, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`; fixed binary payload path supplied explicitly.
- One repeat; NumPy split seed 0; TensorFlow seed 0; 3 benign + 3 attacked support identities; 300 test identities per class; OSL UB; CPU, 2 threads.
- X anchors: 1 and 8; two training jobs.

## Console-transcribed class-specific results

| X | a0 centroid | ai centroid | BA centroid | a0 1-NN | ai 1-NN | BA 1-NN |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.823 | 0.177 | 0.5000 | 0.293 | 0.700 | 0.4965 |
| 8 | 0.823 | 0.190 | 0.5065 | 0.243 | 0.940 | 0.5915 |

Balanced accuracy is calculated as `(a0+ai)/2`; console values are rounded to three decimals, so derived BA is approximate at the fourth decimal place.

## Interpretation

- At X=1 both methods are approximately at chance in balanced accuracy.
- At X=8 centroid remains approximately at chance; 1-NN shows a modest signal (BA approximately 0.592), but not a recovery of the high historical cached performance.
- Class-specific asymmetry is substantial: benign-only accuracy is high for centroid while attacked-only accuracy is low. 1-NN is also highly asymmetric at X=8.
- This is one repeat on one host split and one TensorFlow seed. No inferential or generalization claim is justified.
- The test demonstrates a fixed, shared synthetic payload condition, not the paper's original malware payload. It cannot pass E0-A or be labelled a faithful paper reproduction. The previous random-payload 690-run and this two-job fixed-payload diagnostic are separate experimental conditions.

## Decision

The fixed-payload surrogate probe does not explain away the E0-A historical gap. Do not repeat the 690-job sweep. The run is a valid, raw-artifact-verified surrogate diagnostic; it is not a paper-faithful reproduction. WP1 remains OPEN; E0-A remains NOT PASSED; WP2 remains BLOCKED.


## Raw artifact validation — PASS (19 December 2026)

The user ran the post-run validator. All assertions passed:

- Manifest status: `complete`.
- Completed jobs: 2.
- D1 SHA-256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Payload A SHA-256: `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`.
- `fsl_osl_classwise.csv` SHA-256 matches manifest.
- `classwise_balance_checks.csv` SHA-256 matches manifest.
- Four classwise CSV rows and two balanced-accuracy checks.
- Maximum absolute error in `combined = (a0+ai)/2`: exactly 0.0.

Exact metrics from the validated CSV (not rounded console output):

| X | a0 centroid | ai centroid | centroid BA | a0 1-NN | ai 1-NN | 1-NN BA |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.823333 | 0.176667 | 0.500000 | 0.293333 | 0.700000 | 0.496667 |
| 8 | 0.823333 | 0.190000 | 0.506667 | 0.243333 | 0.940000 | 0.591667 |

The raw artifact audit is now complete. This verifies the diagnostic run's integrity, not a paper-faithful reproduction. One repeat and one split are insufficient for inference. The fixed synthetic payload does not recover the high cached performance; E0-A remains NOT PASSED.
