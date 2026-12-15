# Exp 1 FSL UB — X=23 ten-repeat CPU stability run

Date: 2026-12-15  
Status: **CSV and ten-repeat run validated; feasibility/stability result, not paper-scale reproduction**

## Run configuration

The pinned Model X-Ray Exp 1 runner was executed from the local WSL2 CPU environment:

- Method: FSL / OSL Siamese CNN
- Mode: UB
- Severity: X=23 only (`--x-range 23`)
- Repeats: 10 (`repeat=0…9`)
- Input image size: 100
- CLI seed: 0
- CUDA disabled; `MODELXRAY_PAYLOAD_FILE` unset
- Loaded cache: SCZ STL10, shape `(4693, 2864)`
- Candidate `weights.npy` SHA256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Upstream commit: `a880e332f556fc71faf8d3753931005d5d019339`

Output directory: `$HOME/data/modelxray/exp1_fsl_ub_cpu_x23_10repeats`.

## Console, CSV validation and resources

The console shows each requested repeat from 0 through 9, followed by `All requested methods complete`. The process exit status was 0. The user-run CSV validation passed all assertions:

- exactly 10 data rows;
- repeat IDs exactly 0…9;
- `X_hat=X=23` on every row;
- finite centroid and 1-NN values.

| Measure | Observed |
|---|---:|
| Wall time | 38:23.72 |
| User CPU time | 4518.16 s |
| System CPU time | 29.60 s |
| CPU utilization | 197% |
| Maximum RSS | 5,958,968 KiB (about 5.68 GiB) |
| Swap | 0 |
| Major page faults | 0 |
| Exit status | 0 |
| CSV SHA256 | `c1c502868fd839764b782bbe299bece322615da55a45e2f346efc38ef5ce6448` |

TensorFlow emitted retracing warnings during repeats 3 and 4. They were followed by successful completion of the remaining repeats and are recorded as non-fatal warnings for this run.

Keras printed `19/19` for the progress output associated with each repeat. This is not sufficient evidence of the number of training epochs completed. The actual UB epoch count remains unverified.

## Per-repeat metrics

| Repeat | Centroid | 1-NN |
|---:|---:|---:|
| 0 | 0.795000 | 0.720000 |
| 1 | 0.510000 | 0.536667 |
| 2 | 0.598333 | 0.678333 |
| 3 | 0.521667 | 0.680000 |
| 4 | 0.518333 | 0.658333 |
| 5 | 0.525000 | 0.606667 |
| 6 | 0.500000 | 0.533333 |
| 7 | 0.500000 | 0.578333 |
| 8 | 0.506667 | 0.636667 |
| 9 | 0.513333 | 0.483333 |
| **Mean** | **0.548833** | **0.611167** |
| **Sample SD** | **0.091044** | **0.076751** |

Mean and sample standard deviation are descriptive summaries of this ten-repeat run. They are not confidence intervals and should not be presented as population estimates. The first repeat is visibly higher for centroid than most later repeats; retain it and report the full distribution rather than excluding it without a pre-specified rule.

## Reproducibility caveats

`MODELXRAY_PAYLOAD_FILE` was unset, so the pinned upstream uniform pseudo-random payload path was used; this is not the paper's real payload. The CLI seed 0 controls the NumPy train/test row selection, but the pinned code does not seed TensorFlow model initialization, and the pseudo-payload RNG is also unseeded. Thus model/payload randomness is not guaranteed to be bitwise reproducible.

This is a one-severity, ten-repeat CPU stability/feasibility test. It is not the original 30-repeat × 23-severity Exp 1 reproduction, does not validate the exact journal-era D1 provenance, and does not close WP1. Do not equate its accuracy values with published paper results.

## Next gate

Do not immediately extrapolate the ten-repeat memory profile to a 30-repeat run. The observed peak RSS was about 5.68 GiB on a host with limited RAM, while the earlier all-severity process approached its TensorFlow allocator limit. Before scaling, inspect the runner's per-repeat cleanup and TensorFlow session lifecycle, and plan any continuation so each output chunk has unambiguous repeat IDs, seed/split provenance, and non-overwriting CSV paths. WP2 and later permutation-only work remain gated on completion of WP1.
