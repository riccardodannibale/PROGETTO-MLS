# Exp 1 FSL UB — process-isolation pilot at X=23

Date: 2026-12-15  
Status: **PASS — two isolated workers; split audit and CSV validation passed**

## Configuration

The project driver `scripts/diagnostics/run_exp1_fsl_process_isolated.py` was run with:

- `--n-repeats 2`
- `--x-range 23`
- `--chunk-size 1`
- `--mode ub`
- `--imsize 100`
- `--seed 0`
- Candidate STL10 `weights.npy`, SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Pinned upstream Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`

The two worker processes ran sequentially, each handling one repeat at X=23.

## Observed results

| Worker | Repeat | Wall time | Peak RSS |
|---|---:|---:|---:|
| `x23_r000_000` | 0 | 213.735 s | 2,179,100 KiB (about 2.08 GiB) |
| `x23_r001_001` | 1 | 218.398 s | 2,249,156 KiB (about 2.15 GiB) |

Sum of the two child-worker wall times: 432.133 s. This is the sum reported inside workers, not an independently measured parent end-to-end wall time.

Console result: both workers reported PASS; final driver output was `COMPLETE: 2 righe`.

Combined CSV:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_2repeats/fsl_osl.csv`

Combined CSV SHA256:
`d82721ca0a7d097d7b79ec84c3fc450a7bd7dc5e9d8168a9835999d2af085cfa`

Manifest:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_2repeats/manifest.json`

The driver validates every worker CSV for exact repeat IDs, X/X_hat and finite metrics. It also checks the actual train/test index arrays generated inside the upstream `run_fsl` against precomputed split hashes. A mismatch raises an error and prevents a PASS/COMPLETE result. Thus this pilot provides evidence that repeat 0 and repeat 1 use the expected NumPy split selections. The user console did not print the centroid/1-NN values; they are not reported here.

The CSV and manifest are local user artifacts and are not copied into Git.

## Interpretation and caveats

This pilot confirms that the process-isolated driver executes two sequential jobs, validates the NumPy train/test split selections, saves both per-job outputs, and consolidates two valid rows. Each fresh worker peaked at approximately 2.08–2.15 GiB RSS, lower than the cumulative 5.68 GiB peak observed in the previous one-process ten-repeat X=23 run. This supports process isolation as a practical memory-control strategy, but the pilot is small and does not prove memory will remain constant at larger chunk sizes.

The upstream TensorFlow model initialization and default random pseudo-payload generation remain unseeded. The driver preserves the original NumPy train/test splits, not bitwise-identical TensorFlow weights, payload bytes, or accuracy values versus a single uninterrupted process. Payload remains the upstream random default because `MODELXRAY_PAYLOAD_FILE` was unset; it is not a real malware payload.

This is a technical feasibility pilot, not the original 30-repeat × 23-severity paper reproduction, and it does not close WP1.

## Next gate

Review the local combined CSV and manifest values, including the recorded split hashes. If they agree with the intended repeat schedule, perform a small X=23 chunk-size 2 or 3 pilot and inspect worker peak RSS before scaling to more severities. Do not start the full 30 × 23 grid yet.
