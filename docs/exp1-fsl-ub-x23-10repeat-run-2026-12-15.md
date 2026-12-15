# Exp 1 FSL UB — X=23 ten-repeat CPU stability run

Date: 2026-12-15  
Status: **process completed; CSV validation pending**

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

## Console and resource evidence

The console shows each requested repeat from 0 through 9, followed by `All requested methods complete`. The process exit status was 0.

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

TensorFlow emitted retracing warnings during repeats 3 and 4. They were followed by successful completion of the remaining repeats and are recorded as non-fatal warnings for this run.

Keras printed `19/19` for the progress output associated with each repeat. This is not sufficient evidence of the number of training epochs completed. The actual UB epoch count remains unverified.

## Validation still pending

The local output CSV has not yet been inspected in this evidence record. Therefore no claim is made here about:
- exactly ten CSV rows and repeat IDs 0–9;
- `X_hat=X=23` on every row;
- finite centroid / 1-NN metrics;
- metric values, descriptive statistics, or CSV SHA256.

The console completion establishes that the ten requested repeat iterations reached the end of the runner, but CSV validation is still required before treating the run artifact as fully validated.

## Reproducibility caveats

`MODELXRAY_PAYLOAD_FILE` was unset, so the pinned upstream uniform pseudo-random payload path was used; this is not the paper's real payload. The CLI seed 0 controls the NumPy train/test row selection, but the pinned code does not seed TensorFlow model initialization, and the pseudo-payload RNG is also unseeded. Thus model/payload randomness is not guaranteed to be bitwise reproducible.

This is a one-severity, ten-repeat CPU stability/feasibility test. It is not the original 30-repeat × 23-severity Exp 1 reproduction, does not validate the exact journal-era D1 provenance, and does not close WP1.

## Next gate

Validate the local `fsl_osl.csv` for its header, exact row count, repeat IDs, X fields, finite metrics, and SHA256. Only after that, compare the ten observations with the previously validated 3- and 5-repeat X=23 runs and decide how to stage any larger repeat count without approaching the machine's memory limit.
