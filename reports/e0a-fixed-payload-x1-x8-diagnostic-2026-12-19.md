# E0-A fixed-payload X=1 / X=8 diagnostic

Date: 2026-12-19  
Run directory: `$HOME/mlsec-local/runs/e0a_fixed_payload_x1_x8_20261219`  
Status from console: **2/2 jobs complete; raw manifest/CSV hash audit pending**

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

## Validation still required

Before treating these results as artifact-verified, check:
- `manifest.json` status and completed job count;
- D1 and payload SHA-256 recorded in the manifest;
- classwise CSV and balance-check CSV hashes against the manifest;
- balanced-accuracy identity errors within tolerance.

## Decision

The fixed-payload surrogate probe does not explain away the E0-A historical gap. Do not repeat the 690-job sweep. Next, complete raw artifact validation; then make a controlled decision about the original paper-payload reproduction route. WP1 remains OPEN; E0-A remains NOT PASSED; WP2 remains BLOCKED.
