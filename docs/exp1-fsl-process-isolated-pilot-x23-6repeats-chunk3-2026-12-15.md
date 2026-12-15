# Exp 1 FSL UB — process-isolation pilot at X=23, six repeats, chunk size 3

Date: 2026-12-15  
Status: **PASS — two isolated workers; split audit and CSV validation passed**

## Configuration

The project driver `scripts/diagnostics/run_exp1_fsl_process_isolated.py` was run with:

- `--n-repeats 6`
- `--x-range 23`
- `--chunk-size 3`
- `--mode ub`
- `--imsize 100`
- `--seed 0`
- Candidate STL10 `weights.npy`, SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- Pinned upstream Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`

The driver launched two sequential worker processes, each handling three repeats at X=23.

## Observed results

| Worker | Repeat IDs | Rows | Wall time | Peak RSS |
|---|---:|---:|---:|---:|
| `x23_r000_002` | 0–2 | 3 | 644.860 s | 3,140,412 KiB (about 2.99 GiB) |
| `x23_r003_005` | 3–5 | 3 | 686.579 s | 3,117,484 KiB (about 2.97 GiB) |

Sum of child-worker wall times: 1,331.439 s (about 22 min 11 s). This is the sum of the worker-reported times, not an independently measured parent end-to-end wall time.

Both workers reported PASS and the driver ended with `COMPLETE: 6 righe`.

Combined CSV:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_6repeats_chunk3/fsl_osl.csv`

Combined CSV SHA256:
`68cf17b32a124495e0a9e0c11eb5cf1a1cbc0f7d113f5ec5e5a64145896fc306`

Manifest:
`$HOME/data/modelxray/exp1_fsl_process_isolated_pilot_x23_6repeats_chunk3/manifest.json`

The driver validates each worker's CSV (expected repeat IDs, X/X_hat, and finite metrics) and audits the actual train/test index selections against the precomputed NumPy split hashes. The PASS/COMPLETE output indicates that both worker-level validations and the combined six-row validation succeeded. The console output supplied for this run did not include centroid/1-NN values; no performance metrics are inferred or reported here.

The CSV and manifest remain local user artifacts and are not copied into Git.

## Interpretation and caveats

This extends the previous X=23 process-isolation pilot from two repeats with chunk size 1 to six repeats split across two workers with chunk size 3. Both chunks completed, each using about 3 GiB peak RSS. It is evidence that chunk size 3 is operationally viable on the current CPU/WSL environment for this single severity. It does not establish that memory is constant for larger chunks or other severities.

The driver preserves the original NumPy train/test selections through PCG64 state restoration and in-worker split-hash checks. It does not seed upstream TensorFlow model initialization or the default pseudo-payload RNG. Since `MODELXRAY_PAYLOAD_FILE` was unset, the run used the upstream random pseudo-payload default, not a real malware payload. Results are not bitwise replay-equivalent to one uninterrupted upstream process.

This remains a technical feasibility pilot at one X value. It is not the original 30-repeat × 23-severity Exp1 reproduction, does not resolve the candidate D1 root/epoch provenance, and does not close WP1.

## Next gate

Test one five-repeat worker at X=23 using `--n-repeats 5 --chunk-size 5`. Inspect its peak RSS and CSV/manifest validation before deciding whether chunk size 5 is safe to use in a broader staged run. Do not start the full 30 × 23 grid yet.
