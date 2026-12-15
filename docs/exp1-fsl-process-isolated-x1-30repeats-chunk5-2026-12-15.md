# Exp 1 FSL UB — process-isolation run at X=1, 30 repeats, chunk size 5

Date: 2026-12-15  
Status: **PASS — six sequential workers; 30 rows complete**

## Configuration

The project driver `scripts/diagnostics/run_exp1_fsl_process_isolated.py` was run with:

- `--n-repeats 30`
- `--x-range 1`
- `--chunk-size 5`
- `--mode ub`
- `--imsize 100`
- `--seed 0`
- Candidate STL10 `weights.npy`, SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Pinned upstream Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`

Six workers ran sequentially, each processing five repeats at X=1.

## Observed results

| Worker | Repeat IDs | Rows | Wall time | Peak RSS |
|---|---:|---:|---:|---:|
| `x01_r000_004` | 0–4 | 5 | 1,102.171 s | 3,839,852 KiB |
| `x01_r005_009` | 5–9 | 5 | 1,101.749 s | 3,886,644 KiB |
| `x01_r010_014` | 10–14 | 5 | 1,089.215 s | 3,793,464 KiB |
| `x01_r015_019` | 15–19 | 5 | 1,098.092 s | 3,994,620 KiB |
| `x01_r020_024` | 20–24 | 5 | 1,088.863 s | 3,867,588 KiB |
| `x01_r025_029` | 25–29 | 5 | 1,091.826 s | 3,609,956 KiB |

Sum of worker-reported wall times: 6,571.916 s (about 1 h 49 min 32 s). This is the sum of child-worker times, not an independently measured parent end-to-end wall time.

All six workers reported PASS. The driver ended with `COMPLETE: 30 righe`.

Combined CSV:
`$HOME/data/modelxray/exp1_fsl_process_isolated_x1_30repeats_chunk5/fsl_osl.csv`

CSV SHA256:
`366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6`

Manifest:
`$HOME/data/modelxray/exp1_fsl_process_isolated_x1_30repeats_chunk5/manifest.json`

The process-isolation driver validates worker CSV rows (repeat IDs, X/X_hat and finite metrics) and checks actual train/test selections against precomputed NumPy split hashes. All six worker PASS messages and final COMPLETE indicate the validation path succeeded. The supplied console output did not include centroid/1-NN values; no performance metrics are inferred or reported here. CSV and manifest remain local and are not copied into Git.

## Interpretation and caveats

This is a process-isolated 30-repeat run completed at severity X=1. All repeat IDs 0–29 were processed in six sequential chunks of five, with a maximum reported worker RSS of 3,994,620 KiB (about 3.81 GiB). Together with the already completed 30-repeat X=23 run, the current FSL UB severity grid has 2 of 23 severities covered (X=1 and X=23).

This is **not** the complete original Exp1 severity sweep (X=1…23), not a complete Model X-Ray replication, and not an MLS permutation experiment. Candidate D1 root/epoch provenance is still not author-confirmed.

The driver preserves the original NumPy train/test selections, with split-hash verification. It does not fix upstream TensorFlow model initialization or the default pseudo-payload RNG. `MODELXRAY_PAYLOAD_FILE` was unset, so the upstream random pseudo-payload default was used rather than the paper's actual payload. This is not a bitwise replay of one uninterrupted upstream process. The UB mode's actual epoch counts also remain unverified; a Keras progress line such as `19/19` is not an epoch count.

## Next gate

Continue the FSL UB 30-repeat severity grid with X=2, keeping chunk size 5 and validating each CSV/manifest. Track each X independently. Do not call Exp1 or WP1 complete until all required methods, baselines, provenance checks, and source-version reconciliation are resolved.
