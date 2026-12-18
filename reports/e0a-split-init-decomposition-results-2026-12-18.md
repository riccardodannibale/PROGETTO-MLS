# E0-A — controlled split / TensorFlow initialization diagnostic results

Date: 18 December 2026  
Runner: `scripts/diagnostics/run_exp1_fsl_classwise_pilot.py` with optional `--tf-seed`  
Runner commit: `9f12d380a593edf94b313c9564ad69f265a00ff3a477a0039ea9773139928bb9`  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## 1. Execution status

The user executed all five planned configurations and all ten (configuration, X) jobs completed successfully. The console showed `COMPLETE: 2 jobs, 4 class-specific rows` for each output directory.

Output directories:
- `$HOME/mlsec-local/runs/e0a_seed_decomp_split0_tf0_20261218`
- `$HOME/mlsec-local/runs/e0a_seed_decomp_split0_tf1_20261218`
- `$HOME/mlsec-local/runs/e0a_seed_decomp_split0_tf2_20261218`
- `$HOME/mlsec-local/runs/e0a_seed_decomp_split1_tf0_20261218`
- `$HOME/mlsec-local/runs/e0a_seed_decomp_split2_tf0_20261218`

The user has supplied the complete console log but has **not yet supplied the CSVs/manifests** for these five runs. Values below are transcribed from the runner's per-job progress lines and should be checked against raw CSV and manifest before archival of output hashes.

## 2. Design and controlled factors

All runs used the same local D1 and synthetic inert payload A. Five configurations were crossed with X=22 and X=23:
- fixed split seed 0, TensorFlow seeds 0, 1, 2;
- fixed TensorFlow seed 0, split seeds 1, 2;
- shared reference (split 0, TensorFlow seed 0).

Thus there are 5 unique configurations × 2 anchors = 10 training jobs. Each job trains a separate FSL detector. Each anchor has 300 benign and 300 attacked test examples. The runner's TensorFlow seed option calls `tf.keras.utils.set_random_seed(tf_seed)` immediately before `train_fsl`, and records the seed in the manifest.

This is a one-factor-at-a-time diagnostic around a shared reference; it does not estimate split × initialization interactions and is not a full variance-components analysis.

## 3. Inputs

- D1 candidate `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`, expected shape `(4693, 2864)`, dtype `float32`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- E1 payload A `$HOME/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin`, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`. Synthetic, inert; not the paper malware payload.
- CPU execution, two threads, OSL UB.

## 4. Per-job results transcribed from console

Accuracies are given as benign-only `a0` / attacked-only `ai`. Balanced accuracy is `(a0+ai)/2`.

| NumPy split seed | TF seed | X | Centroid a0 / ai | Centroid BA | 1-NN a0 / ai | 1-NN BA |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 22 | 0.810 / 0.540 | 0.6750 | 0.320 / 0.983 | 0.6515 |
| 0 | 0 | 23 | 0.657 / 0.977 | 0.8170 | 0.567 / 0.997 | 0.7820 |
| 0 | 1 | 22 | 0.997 / 1.000 | 0.9985 | 0.383 / 1.000 | 0.6915 |
| 0 | 1 | 23 | 0.987 / 1.000 | 0.9935 | 0.503 / 1.000 | 0.7515 |
| 0 | 2 | 22 | 0.977 / 0.997 | 0.9870 | 0.527 / 1.000 | 0.7635 |
| 0 | 2 | 23 | 0.953 / 1.000 | 0.9765 | 0.693 / 1.000 | 0.8465 |
| 1 | 0 | 22 | 0.730 / 0.933 | 0.8315 | 0.137 / 0.997 | 0.5670 |
| 1 | 0 | 23 | 0.793 / 0.973 | 0.8830 | 0.520 / 0.997 | 0.7585 |
| 2 | 0 | 22 | 0.833 / 0.177 | 0.5050 | 0.820 / 0.203 | 0.5115 |
| 2 | 0 | 23 | 0.833 / 0.177 | 0.5050 | 0.820 / 0.217 | 0.5185 |

Minor rounding in this table is deliberate: console values are shown to three decimals, and BA is calculated from those displayed values. The underlying CSV will provide exact values.

## 5. Interpretation

### TensorFlow initialization sensitivity at fixed split 0

With the host split fixed, changing TF seed modifies metrics substantially:
- Centroid BA at X=22 ranges from 0.6750 to 0.9985; at X=23 from 0.8170 to 0.9935.
- 1-NN BA at X=22 ranges from 0.6515 to 0.7635; at X=23 from 0.7515 to 0.8465.

This is evidence that detector initialization / training RNG materially affects the result under the same split, especially for centroid.

### Host-split sensitivity at fixed TF seed 0

With TF seed fixed, changing host split also modifies metrics:
- Centroid BA at X=22 ranges from 0.5050 to 0.8315; at X=23 from 0.5050 to 0.8830.
- 1-NN BA at X=22 ranges from 0.5115 to 0.6515; at X=23 from 0.5185 to 0.7820.

Split 2 is near chance at both anchors for both methods and shows class-specific output collapse (centroid a0/ai 0.833/0.177; NN 0.820/0.203–0.217). This indicates that support-set composition matters strongly under the selected setup.

Both sources of variation are therefore implicated. This diagnostic cannot determine their relative contribution formally because it is a small one-factor-at-a-time screen with no replicated cells and no split × TF seed interaction estimate.

## 6. Important methodological caveat

The same `--tf-seed` is set separately inside each worker before detector training. It is an explicit random-state control, not a guarantee of bitwise determinism of every TensorFlow backend operation. Full CSV/manifests, split hashes, per-run `tensorflow_seed` fields and output file hashes must still be inspected and checked. Until then, this report is a transcription of successful console job summaries, not an artifact-hash audit.

## 7. Decision

- Do not interpret the high centroid values under TF seeds 1/2 as robust detector performance.
- Do not start the full 23-anchor sweep.
- First inspect all five `fsl_osl_classwise.csv`, `classwise_balance_checks.csv` and `manifest.json` files, validate their recorded split/TF seeds and output hashes.
- Next experiment design should increase balanced training support and/or repeated support-set composition rather than simply expanding X. Six training hosts (3+3) may make the detector especially sensitive to support composition. A controlled follow-up can evaluate whether increasing to a still-small 10 or 20 support hosts per class reduces instability, but only after reviewing the raw current manifests.

All results are diagnostic, using the reconstructed 4,693-row D1 candidate and synthetic inert payload A. They are **not a faithful Model X-Ray reproduction**. WP1 remains **IN PROGRESS — E0 GO/NO-GO NOT PASSED**; WP2 remains **BLOCKED**.


## Raw artifact verification completed — 18 December 2026

The user executed a Python validation over all five decomposition output directories. For every configuration the validator confirmed:
- manifest status is `complete`;
- `numpy_split_seed` and `tensorflow_seed` equal the planned values;
- `tensorflow_init_seeded` is true;
- `x_range == [22,23]`;
- SHA-256 of both CSV files matches the respective values recorded in `manifest.json`.

All five directories printed `VERIFIED`; the script ended with `ALL FIVE RUNS VERIFIED`. The output checks validate the CSV bytes against the run manifests and the configuration metadata. They do not prove bitwise determinism of TensorFlow kernels.

Exact balanced-accuracy values recomputed from CSV:
- split0 / TF0: X22 centroid 0.6750, NN 0.6517; X23 centroid 0.8167, NN 0.7817.
- split0 / TF1: X22 centroid 0.9983, NN 0.6917; X23 centroid 0.9933, NN 0.7517.
- split0 / TF2: X22 centroid 0.9867, NN 0.7633; X23 centroid 0.9767, NN 0.8467.
- split1 / TF0: X22 centroid 0.8317, NN 0.5667; X23 centroid 0.8833, NN 0.7583.
- split2 / TF0: X22 centroid 0.5050, NN 0.5117; X23 centroid 0.5050, NN 0.5183.

The previously recorded console transcriptions are now backed by inspected CSV outputs and manifest hash validation. See `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

Next design choice: fill the four missing cells in a 3×3 NumPy-split × TensorFlow-seed design: (split1,TF1), (split1,TF2), (split2,TF1), (split2,TF2), for X=22,23. This is 8 additional trainings. It enables an initial assessment of split×initialization interaction, though with one training per cell it remains a diagnostic screen rather than a variance-components estimate. Do not expand to the full 23-anchor curve yet.


## Completion of the 3×3 screen — console results from the four remaining cells (18 December 2026)

The user executed the four remaining configurations. All four runner invocations printed `COMPLETE: 2 jobs, 4 class-specific rows`, giving the full 3×3 split × TensorFlow seed matrix and 18 total training jobs over X=22,23.

The first five cells (split/TF: (0,0), (0,1), (0,2), (1,0), (2,0)) already have raw CSV/manifest hashes validated. The four newly completed cells ((1,1), (1,2), (2,1), (2,2)) are currently **console-transcribed; raw CSV and manifest integrity validation is still pending**.

Balanced accuracy calculated from the displayed classwise console values (new cells rounded to three decimals):
| NumPy split | TF seed | X22 centroid BA | X22 1-NN BA | X23 centroid BA | X23 1-NN BA |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 1 | 1 | 0.5050 | 0.5750 | 0.7085 | 0.8215 |
| 1 | 2 | 0.7870 | 0.6300 | 0.8685 | 0.8285 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |
| 2 | 1 | 0.5000 | 0.5000 | 0.5000 | 0.4985 |
| 2 | 2 | 0.5030 | 0.5035 | 0.5000 | 0.5035 |

### Interpretation

- **Split sensitivity:** split 2 produces near-chance BA under every TF seed and at both X anchors. This suggests that the six training support hosts selected by split 2 are poorly informative for the detector under this setup.
- **Initialization sensitivity:** under split 0, changing the TF seed changes centroid BA markedly at X=22 and X=23; 1-NN also changes, though less. Under split 1, TF seeds again produce materially different outcomes.
- **Split × initialization interaction:** the response to TF seed is not uniform across splits. Split 2 remains near chance regardless of TF seed, while split 0 yields high centroid BA for TF seeds 1/2. This suggests an interaction, but one observation per cell is not enough for formal inference.
- **X-boundary behaviour:** X=23 often exceeds X=22, especially for centroid, but the effect is not consistent enough to establish a stable boundary phenomenon. Several combinations are near chance at both anchors.
- **Asymmetric classwise predictions:** high or low BA can conceal very different class-specific behaviour. Preserve a0 and ai in all analyses.

All tests use the local 4,693-row D1 candidate and synthetic inert payload A. This remains a diagnostic deviation, not a faithful paper reproduction. No inference to permutation-based steganalysis is warranted.

Next: validate the four new directories' manifests, seed values, exact X range, input hashes, CSV row counts, balance identities and output SHA-256. Only after validation freeze the 3×3 matrix and plan support-size sensitivity. Do not start the full 23-anchor sweep yet.


## Raw artifact verification of all nine matrix configurations — 18 December 2026

The user ran the validator on the four newly completed directories: `(split,TF)=(1,1),(1,2),(2,1),(2,2)`. All four printed `VERIFIED`, and the script ended with `ALL FOUR NEW RUNS VERIFIED`.

For each directory, the validator checked:
- manifest status `complete`;
- exact NumPy split seed and TensorFlow seed;
- `tensorflow_init_seeded == true`;
- `x_range == [22,23]`;
- D1 weights and synthetic payload A SHA-256 equal the expected input hashes;
- six training hosts and two completed jobs;
- four classwise rows and two balance-check rows;
- SHA-256 of both CSV files equals the hashes recorded in the manifest;
- for X=22 and X=23, the classwise balanced-accuracy identity agrees with both manifest/check fields within 1e-8.

This completes the raw-artifact audit for all nine configurations. The first five had passed the same validator previously; the four new directories now pass too. All 18 training jobs and all nine split×TF configurations are therefore **COMPLETE + ARTIFACT-VERIFIED**. The validator output did not print raw file digests, so the repository records the manifest-backed checks and the local paths, not invented digest values.

Exact balanced accuracy recomputed from CSVs (not rounded console progress lines):

| NumPy split | TF seed | X22 centroid BA | X22 1-NN BA | X23 centroid BA | X23 1-NN BA |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 1 | 1 | 0.5050 | 0.5750 | 0.7083 | 0.8217 |
| 1 | 2 | 0.7867 | 0.6300 | 0.8683 | 0.8283 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |
| 2 | 1 | 0.5000 | 0.5000 | 0.5000 | 0.4983 |
| 2 | 2 | 0.5033 | 0.5033 | 0.5000 | 0.5033 |

The exact CSV values supersede the earlier console-derived three-decimal approximations in the preceding section.

### Interpretation and next bounded experiment

The crossed screen supports a strong descriptive dependence on the selected six-host support set and on TensorFlow initialization. Split 2 remains at chance across all TF seeds; split 0 has very high centroid BA for TF seeds 1/2; split 1 is mixed. Since there is only one realization per cell, this is a sensitivity screen, not a formal variance-components or interaction analysis. It is not evidence of robust detector generalization.

Do not run the full 23-anchor sweep yet. The next useful diagnostic is support-size sensitivity at fixed X=22,23, with nested balanced supports K=3,10,20 hosts per class and exactly the same held-out host indices for every K and X. Reserve the maximum 20+20 support pool once, then draw the test set from the remaining host indices and reuse it across conditions. Before training, inspect the pinned upstream FSL training function to confirm that variable support-set sizes are accepted, then implement a separate auditable runner and protocol. This remains a project-side diagnostic on the local 4,693-row D1 candidate and synthetic inert payload A; it is not a faithful Model X-Ray reproduction. WP1 remains IN PROGRESS; E0 GO/NO-GO has not passed; WP2 remains BLOCKED.


## Upstream FSL support-size behavior — source inspection (18 December 2026)

Before implementing the next diagnostic, the pinned upstream code was inspected at `a880e332f556fc71faf8d3753931005d5d019339`:
- `model_xray/fsl/train.py`: `train_fsl(..., triplets_per_class=10)` passes `size=triplets_per_class` into `Siamese.fit_and_keep_refs`.
- `model_xray/models/siamese.py`: `make_triplets` samples at most `size` examples from each class, then enumerates all positive pairs within each class against all samples in the opposite class. The model subsequently calculates/stores embeddings for the entire `x_train,y_train` supplied to `fit_and_keep_refs`.

Implication for the planned K=3,10,20 support sizes:
- K=3: all three examples per class contribute to triplet generation, producing 18 triplets total (9 per class).
- K=10: all ten per class contribute, producing 900 triplets total.
- K=20: the upstream default still samples only 10 per class for triplet generation (900 triplets); however, all 20 per class are retained for the reference embeddings used by centroid and 1-NN.

Thus K=20 tests a larger reference bank, but it does **not** train the Siamese representation on 20 examples per class under the unchanged upstream default. Training-triplet counts also differ greatly between K=3 and K=10/20, so compute/optimization budget is not held constant. These facts will be explicit in protocol and interpretation; do not silently claim a pure sample-size effect or change upstream code.
