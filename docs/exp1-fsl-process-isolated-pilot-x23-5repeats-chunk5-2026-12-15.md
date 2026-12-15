# Exp 1 FSL UB — process-isolation pilot at X=23, five repeats, chunk size 5

Date: 2026-12-15  
Status: **PASS — one isolated worker; five CSV rows validated**

## Configuration

The project driver `scripts/diagnostics/run_exp1_fsl_process_isolated.py` was run with:

- `--n-repeats 5`
- `--x-range 23`
- `--chunk-size 5`
- `--mode ub`
- `--imsize 100`
- `--seed 0`
- Candidate STL10 `weights.npy`, SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Pinned upstream Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`

A single worker process handled repeats 0–4 at X=23.

## Observed results

| Worker | Repeat IDs | Rows | Wall time | Peak RSS |
|---|---:|---:|---:|---:|
| `x23_r000_004` | 0–4 | 5 | 1,162.152 s | 3,696,044 KiB (about 3.52 GiB) |

Console result: `PASS x23_r000_004: 5 righe` and `COMPLETE: 5 righe`.

Combined CSV:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_5repeats_chunk5/fsl_osl.csv`

CSV SHA256:
`00d410ae26a32263061f98990564d614f7c065c491e13fc66dc5a877ae948f79`

Manifest:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_5repeats_chunk5/manifest.json`

The driver's PASS/COMPLETE output indicates that the worker's split-hash audit and the five-row CSV validation succeeded. The supplied console output did not include centroid/1-NN values; no performance metrics are inferred or reported here. CSV and manifest remain local and are not copied into Git.

## Interpretation and caveats

This shows that a single worker can complete five consecutive UB repeats at the maximum tested severity X=23, at a peak RSS of about 3.52 GiB. This is higher than the two chunk-size-3 workers (about 2.97–2.99 GiB each), but comfortably below the previous one-process ten-repeat pilot's peak RSS of about 5.68 GiB. It supports chunk size 5 as a viable candidate for further staged tests on this WSL CPU setup; it does not prove memory behavior is identical across all X or across longer runs.

The driver restores and audits original NumPy train/test selections. TensorFlow model initialization and the upstream default pseudo-payload RNG remain unseeded. `MODELXRAY_PAYLOAD_FILE` was unset, so the upstream random pseudo-payload default was used; this is not a real malware payload. The run is not bitwise replay-equivalent to an uninterrupted upstream process.

This remains a technical feasibility pilot at one X value. It is not the original 30-repeat × 23-severity Exp1 reproduction, does not resolve the candidate D1 root/epoch provenance, and does not close WP1.

## Next gate

Keep the full grid gated. A useful next test is to validate the 30-repeat schedule at X=23 using sequential chunks of five, then inspect all six worker records, split hashes, row coverage, and RAM before expanding to additional severities. Baselines and the other original Model X-Ray experiments remain pending.
