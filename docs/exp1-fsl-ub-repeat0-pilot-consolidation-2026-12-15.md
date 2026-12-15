# Exp 1 FSL UB — repeat-0 all-severity pilot consolidation

Date: 2026-12-15  
Status: **validated pilot artifact; not a paper-scale replication**

## User-validated local artifact

The project-owned helper `scripts/diagnostics/consolidate_exp1_fsl_pilot.py` was run from the MLS repository into a fresh output directory:

```text
$HOME/data/modelxray/exp1_fsl_ub_repeat0_allx_verified/
├── fsl_osl.csv
└── manifest.json
```

The helper reported PASS for all six source fragments:

- `continuous_partial_X1_18`: 18 rows, X=1…18
- `isolated_X19`: 1 row, X=19
- `isolated_X20`: 1 row, X=20
- `isolated_X21`: 1 row, X=21
- `isolated_X22`: 1 row, X=22
- `isolated_X23`: 1 row, X=23

Final checks: 23 rows; exact coverage X=1…23; no missing severity reported by the helper. Consolidated CSV SHA256:

`986b6753776bb19219cb94858672c113a4747a0baa9991f654c307e042de5521`

The CSV and JSON manifest remain local under the user's `$HOME/data/modelxray`; they are not copied into Git. This document records the console validation and hash, not the underlying local files.

## Interpretation and limitations

This artifact combines one repeat (repeat 0) per severity. X=1…18 came from a continuous CPU process that later exhausted TensorFlow's CPU allocator at X=23; X=19…23 were recovered by separate one-X processes. Thus this is a complete **coverage table** for repeat 0, not one uninterrupted run and not the original 30-repeat grid.

All runs used CPU, seed 0 for the upstream NumPy row split, and left `MODELXRAY_PAYLOAD_FILE` unset. The unset payload activates the upstream uniform pseudo-random payload path; it is not the paper's real payload. The pinned code does not seed TensorFlow model initialization, and the pseudo-payload RNG is also unseeded. Separate process restarts therefore do not imply bitwise-identical model/payload randomness even though the NumPy row split is recreated.

The D1 dataset remains the best-supported candidate reconstruction (hyp_fix+hyp_rand, epoch 50), not author-confirmed exact journal provenance. UB mode allows up to 100 epochs with callback stopping; the available progress output does not establish actual epochs executed. Do not equate Keras `19/19` with epoch count.

Consequently, do not report the pilot curve as the original paper's reproduction, and do not infer detector quality from the repeat-0 values. The separately recorded X=23 three- and five-repeat CPU stress tests remain distinct experiments.

## Next gate

Before attempting the full 30-repeat × 23-severity grid, perform a longer single-severity X=23 process stability test and record all repeat rows, wall time, peak RSS, swap and exit status. Continue to keep original Model X-Ray WP1 separate from the permutation-only MLS work (WP2 onward).
