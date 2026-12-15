# Exp 1 FSL UB — process-isolation run at X=23, 30 repeats, chunk size 5

Date: 2026-12-15  
Status: **PASS — six sequential workers; 30 rows complete**

## Configuration

The project driver `scripts/diagnostics/run_exp1_fsl_process_isolated.py` was run with:

- `--n-repeats 30`
- `--x-range 23`
- `--chunk-size 5`
- `--mode ub`
- `--imsize 100`
- `--seed 0`
- Candidate STL10 `weights.npy`, SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Pinned upstream Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`

Six workers ran sequentially, each processing five repeats at X=23.

## Observed results

| Worker | Repeat IDs | Rows | Wall time | Peak RSS |
|---|---:|---:|---:|---:|
| `x23_r000_004` | 0–4 | 5 | 1,129.204 s | 3,952,464 KiB (about 3.77 GiB) |
| `x23_r005_009` | 5–9 | 5 | 1,134.020 s | 3,906,316 KiB (about 3.73 GiB) |
| `x23_r010_014` | 10–14 | 5 | 1,113.804 s | 3,928,416 KiB (about 3.75 GiB) |
| `x23_r015_019` | 15–19 | 5 | 1,131.502 s | 3,741,352 KiB (about 3.57 GiB) |
| `x23_r020_024` | 20–24 | 5 | 1,163.846 s | 3,819,624 KiB (about 3.64 GiB) |
| `x23_r025_029` | 25–29 | 5 | 1,137.611 s | 3,755,548 KiB (about 3.58 GiB) |

Sum of worker-reported wall times: 6,809.987 s, about 1 h 53 min 30 s. This is the sum of child-worker times, not an independently measured parent end-to-end wall time.

All six workers reported PASS. The driver ended with `COMPLETE: 30 righe`.

Combined CSV:
`$HOME/data/modelxray/exp1_fsl_process_isolated_x23_30repeats_chunk5/fsl_osl.csv`

CSV SHA256:
`178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d`

Manifest:
`$HOME/data/modelxray/exp1_fsl_process_isolated_x23_30repeats_chunk5/manifest.json`

The process-isolation driver validates worker CSV rows (repeat IDs, X/X_hat and finite metrics) and checks actual train/test selections against precomputed NumPy split hashes. All six worker PASS messages and final COMPLETE indicate the validation path succeeded. The supplied console output did not include centroid/1-NN values; no performance metrics are inferred or reported here. CSV and manifest remain local and are not copied into Git.

## Interpretation and caveats

This is the first process-isolated 30-repeat run completed at one severity, X=23. All repeat IDs 0–29 were processed in six sequential chunks of five, with the highest worker peak RSS about 3.77 GiB. It validates the memory-management approach for this one X value and this environment.

It is **not** the complete original Exp1 severity sweep (X=1…23), not a complete Model X-Ray replication, and not an MLS permutation experiment. The candidate D1 root/epoch provenance is still not author-confirmed.

The driver preserves the original NumPy train/test selections, with split-hash verification. It does not fix upstream TensorFlow model initialization or the default pseudo-payload RNG. `MODELXRAY_PAYLOAD_FILE` was unset, so the upstream random pseudo-payload default was used rather than the paper's actual payload. This is not a bitwise replay of one uninterrupted upstream process. The UB mode's actual epoch counts also remain unverified; a Keras progress line such as `19/19` is not an epoch count.

## Next gate

Validate the local CSV and manifest as retained artifacts, then extend the process-isolated run to the remaining X severities with the same 30-repeat schedule only after reviewing the runtime budget. Track each X independently and do not call Exp1 complete until all required methods, baselines, provenance checks, and source-version reconciliation are resolved.
