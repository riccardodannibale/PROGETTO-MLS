## 11. WSL installation note (2026-12-14)

The user installed the CPU environment successfully through TensorFlow 2.15.1 and PyTorch 2.4.0+cpu. The first run of the setup script then failed only at installing the vendored GHRP package: its `setup.py` uses `setuptools-scm`, but the vendor subdirectory has no independent Git metadata. The script originally also aborted on a second invocation because the venv already existed.

A fix is committed after this audit: the environment setup script reuses a verified Python 3.11.9 venv and supplies a setuptools-scm pretend version for GHRP packaging metadata. The user's first TensorFlow/PyTorch import check and `uv pip check` passed. The upstream cached plotting scripts generated all five expected PNGs; this is a plot-only check, not an experiment. The upstream GF implementation ran on 10,000 synthetic float32 values and returned a 200×200 uint8 image; this is an implementation smoke test, not an experiment.

No GHRP import, D1 download, D1 compilation, or OSL training has yet been reported as successful.


## 12. D1 STL10 acquisition and dataset-format audit (2026-12-14)

The following outputs were supplied by the user from the WSL CPU environment. They are recorded as user-executed checks; they were not run by the assistant.

### Environment and preliminary checks

- The isolated environment is active as `~/.venvs/modelxray-cpu`.
- PyTorch successfully loaded all three `dataset.pt` files extracted from the raw D1 archives.
- The explicit `import ghrp` verification from the setup guide has not yet been shown in the latest output and remains to be confirmed.
- No D1 weight compilation, no real-data GF generation and no OSL training have been performed.

### Raw D1 archives

Location: `$HOME/data/modelxray/ghrp_zoos`; total extracted size reported as 20 GiB.

SHA-256 supplied by the user:

| Archive | SHA-256 |
|---|---|
| `stl_small_hyp_fix.zip` | `9acb66fb68e373e19940452097c719b1ec3aca8f3e1e5cbf51592aae891fd01b` |
| `stl_small_hyp_rand.zip` | `5fd2dd0f245789b55a482811ea3b05b316a3fa354936cc2af28b2d188f392de4` |
| `stl_small_seed.zip` | `2778bf7edaf7f21b5a2c0c993b9b429aed3ef9ecbf298915aa30cf3a22506939` |

Extracted model-trial inventory:

| Raw zoo directory | Model directories | `result.json` | Checkpoints |
|---|---:|---:|---:|
| `tune_zoo_stl_small_hyperparameter_10_fixed_seeds` | 2,560 | 2,560 | 130,560 |
| `tune_zoo_stl_small_hyperparameter_10_random_seeds` | 2,560 | 2,560 | 130,560 |
| `tune_zoo_stl_small_uniform` | 1,000 | 1,000 | 51,000 |
| **Total** | **6,120** | **6,120** | **312,120** |

Each trial directory has 51 checkpoint files. Do not equate 6,120 trial directories with 312,120 checkpoint states.

The `dataset.pt` file found inside each *raw* extracted directory is an ordinary PyTorch `TensorDataset` of STL10 images and labels, not the preprocessed GHRP model-weight dataset expected by Model X-Ray. The inspected tensors have image shape `(N, 3, 28, 28)`; they do not expose `__get_weights__`. This is not evidence of corrupted archives.

### Preprocessed GHRP artifact identified

The Zenodo API request made to record ID `6634138` redirected to record **6634139**, titled “Model Zoo: A Dataset of Diverse Populations of Neural Network Models - STL10 - Preprocessed Datasets”.

Small-model files in that record:

| File | Size from Zenodo manifest | MD5 from Zenodo manifest |
|---|---:|---|
| `dataset_stl_small_seed.pt` | 1.45 GiB | `afd64c690e8888a10d31dfed4eadda78` |
| `dataset_stl_small_hyp_fix.pt` | 3.29 GiB | `af9a4803bda3e88b2bec2bbfa1353240` |
| `dataset_stl_small_hyp_rand.pt` | 3.30 GiB | `c2bd869abc6a3276ba95d4ade44b5809` |

Large-CNN files in this record are out of scope for D1 and must not be downloaded at this stage.

The Model Zoo project's `load_dataset.ipynb` documents that the preprocessed files contain `trainset`, `valset`, and `testset` objects whose `__get_weights__()` method returns model weights. These files are the next data-format verification target; none has been downloaded or loaded yet.

### Upstream integration discrepancy — blocking D1 compile

At pinned Model X-Ray commit `a880e332f556fc71faf8d3753931005d5d019339`:

- `scripts/data_creation/download_zoos.sh` downloads and extracts the three raw small-STL10 zoos listed above.
- `scripts/data_creation/01_create_scz_stl10.py` defaults to `--mz-name stl10`.
- `model_xray.data.ghrp_zoos.compile_mz_weights()` expects a preprocessed `dataset.pt` at `$MODELXRAY_GHRP_DIR/<mz-name>/dataset.pt`, and calls `__get_weights__()` on its train/val/test sets.
- The raw download layout does not provide that expected `stl10/dataset.pt`; the `dataset.pt` files in the raw folders are image datasets.

Therefore the published download and compile entry points are not directly composable as written for this D1 layout. Do not run `01_create_scz_stl10.py`, invent a `stl10` symlink, rename raw files, or edit the external upstream checkout. Inspect the official preprocessed files first, then implement any required orchestration only inside this MLS project with a complete provenance record.

### Dataset-count discrepancy

The current pinned upstream `REPRODUCING.md` describes D1 as approximately 5,000 models; the current raw inventory contains 6,120 distinct trial directories. The 2024 preprint describes about 50,000 models. The raw uniform subset alone contains 51,000 checkpoint snapshots (1,000 trial directories × 51 checkpoints), so epoch/checkpoint snapshots may explain some of the difference, but this interpretation is not yet confirmed. Keep the 2024 preprint and 2026 artifact/journal protocol distinct; do not silently select one count or one zoo.

### Current D1 state

- [x] Three raw D1 archives downloaded and extracted.
- [x] SHA-256 hashes recorded.
- [x] Raw trial and checkpoint counts inspected.
- [x] Raw embedded `dataset.pt` format identified as image/label `TensorDataset`.
- [x] Correct Zenodo preprocessed record and the three small-STL10 files identified.
- [ ] Verify GHRP import in the CPU environment.
- [ ] Download and inspect one preprocessed small-STL10 file.
- [ ] Establish which preprocessed zoo(s) and epoch/checkpoint units match the current journal artifact's D1 protocol.
- [ ] Resolve the upstream path/aggregation discrepancy without modifying the upstream checkout.
- [ ] Build and validate the benign D1 `weights.npy` cache.
- [ ] Run reduced real-data OSL/FSL check.
- [ ] Run full original Exp 1 protocol and compare with the current journal artifact.


## 13. CPU environment and first preprocessed artifact integrity check (2026-12-14)

User-executed checks from WSL:

- `tensorflow==2.15.1`, `torch==2.4.0+cpu`.
- `import tensorflow as tf, torch, ghrp, model_xray` succeeded.
- `ghrp` resolved to `$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp/__init__.py`.
- `model_xray` resolved to `$HOME/upstream/ModelXRay-a880e33/model_xray/__init__.py`.
- `uv pip check` reported all 113 packages compatible.

The first preprocessed small-STL10 artifact was downloaded from Zenodo record 6634139:

- File: `$HOME/data/modelxray/preprocessed_stl10/dataset_stl_small_seed.pt`
- Exact downloaded size: 1,555,241,577 bytes (reported by wget as 1.45 GiB).
- Published and verified MD5: `afd64c690e8888a10d31dfed4eadda78`.
- The download completed with HTTP 200 and `md5sum -c` returned `OK`.

The artifact has not yet been loaded with `torch.load`; its split structure, cardinalities and `__get_weights__()` behavior remain to be verified. No weights array has been created and no training has run.

### Updated D1 gate

- [x] CPU imports for TensorFlow, PyTorch, GHRP and Model X-Ray verified.
- [x] CPU environment dependency check passed (113 packages).
- [x] Smallest preprocessed STL10 seed artifact downloaded.
- [x] Published MD5 verified.
- [ ] Inspect serialized preprocessed dataset and split metadata.
- [ ] Run `__get_weights__()` on one split as a controlled extraction smoke test; record output shape/dtype and peak RSS.
- [ ] Establish which preprocessed zoo(s) and epoch/checkpoint units match journal 2026 D1.
- [ ] Resolve upstream download/compile layout mismatch in the MLS project only.
- [ ] Build D1 `weights.npy` cache with provenance manifest.
- [ ] Run reduced real-data OSL/FSL check.
- [ ] Run full original Exp 1 protocol and compare with journal artifact.



## 14. First preprocessed-pickle load attempt — legacy GHRP import namespace (2026-12-14)

The user ran the controlled load of `dataset_stl_small_seed.pt` after synchronizing project commit `5539797`. The process failed at `torch.load(..., weights_only=False)` with:

```
ModuleNotFoundError: No module named 'checkpoints_to_datasets'
```

This occurred during pickle global/class resolution, before split inspection or weight extraction. The artifact had already passed its Zenodo MD5 check. The error indicates a Python import-namespace mismatch: the serialized GHRP classes refer to the legacy top-level package `checkpoints_to_datasets`, while the installed source is normally importable as `ghrp.checkpoints_to_datasets`. The Model Zoo notebook uses imports from `checkpoints_to_datasets.dataset_base`, confirming this legacy top-level namespace.

The `/usr/bin/time -v` output reported maximum RSS 733,128 KiB, zero swaps, and exit status 1. This was not an OOM kill; memory behavior during a successful unpickle and weight extraction is still unknown.

### Next safe import-path check

Before retrying `torch.load`, expose the vendored GHRP package directory itself as a Python import root (not merely the `src` directory):

```bash
export UPSTREAM_DIR="$HOME/upstream/ModelXRay-a880e33"
export GHRP_LEGACY_ROOT="$UPSTREAM_DIR/external_code/ghrp/src/ghrp"
export PYTHONPATH="$GHRP_LEGACY_ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
import checkpoints_to_datasets.dataset_base as legacy
import ghrp.checkpoints_to_datasets.dataset_base as packaged
print("legacy module:", legacy.__file__)
print("packaged module:", packaged.__file__)
print("legacy ModelDatasetBase:", legacy.ModelDatasetBase)
PY
```

If this import-only check passes, retry the same one-file pickle inspection under `/usr/bin/time -v`, with only the test split passed to `__get_weights__()`. Do not edit the installed GHRP source, the Model X-Ray checkout, or the Zenodo pickle. If import-only check fails, capture the complete traceback and stop before another unpickle attempt.

### Current gate status

- [x] Environment and dependency imports.
- [x] Preprocessed seed artifact downloaded and MD5 verified.
- [x] Controlled first load attempt executed; failure identified as missing legacy top-level import.
- [ ] Make legacy package namespace importable via environment-only `PYTHONPATH`.
- [ ] Load serialized dataset and inspect split sizes / object types.
- [ ] Extract the test split weights once and record shape, dtype, elapsed time and peak RSS.
- [ ] Decide D1 dataset populations and epoch semantics against the original paper/journal protocol.
- [ ] Build cache, run real-data OSL/FSL, and then full Exp 1.


## 15. Legacy GHRP pickle namespace import check passed (2026-12-14)

The user synchronized project commit `4847f6c` and ran the legacy namespace check in the pinned CPU environment.

Command-level environment:
- `UPSTREAM_DIR=$HOME/upstream/ModelXRay-a880e33`
- `GHRP_LEGACY_ROOT=$UPSTREAM_DIR/external_code/ghrp/src/ghrp`
- `PYTHONPATH` prepended with `GHRP_LEGACY_ROOT`.

Observed successful imports:
- `checkpoints_to_datasets.dataset_base`
- `ghrp.checkpoints_to_datasets.dataset_base`

Both `__file__` values resolve to the same vendored source file:
`$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp/checkpoints_to_datasets/dataset_base.py`.

The legacy class resolves as:
`<class 'checkpoints_to_datasets.dataset_base.ModelDatasetBase'>`.

This confirms the missing top-level import namespace can be resolved through an environment-only `PYTHONPATH` adjustment. No source code in the pinned Model X-Ray/GHRP checkout was changed.

Important: the successful result is an import-only check. The user has **not yet rerun `torch.load`** after this fix. The preprocessed pickle has therefore not yet been successfully unpickled, its split cardinalities are unknown, and `__get_weights__()` has not been called.

### Updated gate status

- [x] CPU imports for TensorFlow, PyTorch, GHRP and Model X-Ray.
- [x] Preprocessed seed artifact downloaded and MD5 verified.
- [x] Legacy top-level GHRP namespace import check passed.
- [ ] Retry `torch.load` with the legacy `PYTHONPATH` active.
- [ ] Inspect serialized split classes, sizes, and checkpoint metadata.
- [ ] Extract the test split weights once; record shape, dtype, elapsed time, and peak RSS.
- [ ] Determine correct D1 population / epoch semantics against the original journal protocol.
- [ ] Resolve the upstream download/compile layout mismatch in the MLS project only.
- [ ] Build and validate the benign D1 `weights.npy` cache.
- [ ] Run reduced real-data OSL/FSL check.
- [ ] Run the full original Exp 1 protocol and compare against the journal artifact.


## 16. Preprocessed STL10 seed dataset successfully loaded and vectorized (2026-12-14)

The user successfully reran `torch.load` on the checksum-verified Zenodo 6634139 artifact after prepending the vendored GHRP package directory to `PYTHONPATH`. The unpickled objects are instances of the original GHRP class `checkpoints_to_datasets.dataset_base.ModelDatasetBase`; no GHRP or Model X-Ray source was modified.

Artifact:
- Path: `$HOME/data/modelxray/preprocessed_stl10/dataset_stl_small_seed.pt`
- Size: 1,555,241,577 bytes.
- MD5: `afd64c690e8888a10d31dfed4eadda78` (verified in the preceding step).
- Serialized keys: `trainset`, `valset`, `testset`.

Observed GHRP metadata (all three use `mode="checkpoint"`, `epoch_lst=[0, ..., 50]`, `layer_lst=[(0,"conv2d"), (3,"conv2d"), (6,"conv2d"), (9,"fc"), (11,"fc")]`, `use_bias=True`):
- trainset: 35,700 checkpoint snapshots.
- valset: 7,650 checkpoint snapshots.
- testset: 7,650 checkpoint snapshots.
- total: 51,000 snapshots.
- Per-snapshot vector: 2,864 float32 parameters.
- The 51 epochs and split sizes are consistent with 700 / 150 / 150 underlying model trials respectively, i.e. 1,000 model trials × 51 states. This matches the raw `stl_small_seed` inventory of 1,000 trial directories with 51 checkpoints each. It establishes the important unit distinction: 51,000 model states/checkpoint snapshots are not 51,000 distinct model trials. The 2022 Model Zoo paper explicitly distinguishes a model (one training run across stages) from a model state at a specific epoch; its STL small-CNN seed configuration uses seeds 1–1000. This supports the interpretation, but the pickled `paths` metadata should still be inspected to verify the exact raw-directory mapping.
- Testset extraction via the original `__get_weights__()` returned shape `(7650, 2864)`, dtype `torch.float32`, CPU, 83.58 MiB.
- `/usr/bin/time -v`: total elapsed wall time 39.79 s; maximum RSS 3,900,664 KiB (about 3.72 GiB); zero swaps; exit status 0.
- The tqdm portion for vectorization showed all 7,650 rows processed. The wall time includes unpickling plus extraction.

Interpretation and scope:
- This is the first successful load and real-checkpoint weight-vector extraction in the project.
- It is a data-format / extraction smoke test, not a trained steganalysis result and not yet the final D1 cache.
- The `seed` artifact corresponds by cardinality to the 1,000-trial seed/uniform STL10 small-CNN zoo. The two hyperparameter zoos remain separately available as raw archives and separately published preprocessed files; do not silently merge the three populations.
- The upstream Model X-Ray `compile_mz_weights()` concatenates trainset, testset and valset weights into one `weights.npy`; the Exp 1 runner then samples rows from that concatenated array. Preserve this exact upstream behaviour for faithful reproduction, but audit host/path overlap across different epochs before interpreting the experiment or designing any MLS split. Do not silently “fix” upstream sampling in the reproduction track.
- The full D1 population and epoch unit must still be reconciled with the 2026 journal article and the pinned reproduction code. The exact 51,000 count explains how a ~50k figure can arise when counting model states, but does not by itself prove which zoo(s) the paper's D1 protocol selects.

### Updated D1 gate status

- [x] CPU imports for TensorFlow, PyTorch, GHRP and Model X-Ray.
- [x] Preprocessed seed STL10 artifact downloaded; published MD5 verified.
- [x] Legacy top-level GHRP pickle namespace resolved using environment-only `PYTHONPATH`.
- [x] Preprocessed pickle loaded successfully.
- [x] GHRP split classes, sizes, checkpoint epochs and selected layer metadata inspected.
- [x] Original `__get_weights__()` ran successfully on the test split and returned `(7650, 2864)` float32.
- [x] Wall time and peak RSS recorded.
- [ ] Inspect `paths`, `epochs`, and `properties` metadata to verify the seed artifact's exact correspondence to the raw zoo and understand host grouping.
- [ ] Inspect the matching hyperparameter preprocessed artifacts' metadata/semantics and establish the paper's D1 population selection.
- [ ] Resolve the upstream `stl10/dataset.pt` path / aggregation discrepancy in the MLS project only; keep upstream checkout unchanged.
- [ ] Build an exact, provenance-manifested benign D1 `weights.npy` cache.
- [ ] Run reduced real-data OSL/FSL check (with the intended payload/configuration documented).
- [ ] Run the full original Exp 1 protocol and compare against the journal article.
- [ ] Continue with Exp 2, Exp 2.5, Exp 4 and the remaining paper baselines.
- [ ] Only after the original baseline is evaluated, begin the separate permutation-only MLS experimental track.

Source note: Schürholt et al., “Model Zoos: A Dataset of Diverse Populations of Neural Network Models,” NeurIPS 2022, defines a model separately from its per-epoch model states and details the STL small-CNN seed population. See the [paper](https://imatge.upc.edu/web/sites/default/files/pub/cSchurholt22a.pdf) and the [STL10 raw Zenodo record](https://zenodo.org/records/6631784).


## 17. GHRP seed split provenance and epoch-group audit (2026-12-14)

The user completed a path/epoch/properties audit of the successfully loaded `dataset_stl_small_seed.pt`. The output is user-supplied from WSL; these commands were not executed by the assistant.

### Model/trial-level split structure

| GHRP split | Checkpoint snapshots | Distinct trial paths | Snapshots per trial | Epochs |
|---|---:|---:|---:|---|
| trainset | 35,700 | 700 | 51 | 0–50 |
| valset | 7,650 | 150 | 51 | 0–50 |
| testset | 7,650 | 150 | 51 | 0–50 |
| **Total** | **51,000** | **1,000** | **51** | **0–50** |

For every split, the minimum and maximum number of snapshots per trial path is exactly 51. Every epoch from 0 to 50 is represented. Each epoch has 700 / 150 / 150 snapshots in the corresponding split.

Set intersections of trial paths are all empty:
- trainset ∩ valset = 0
- trainset ∩ testset = 0
- valset ∩ testset = 0

Thus the preprocessed GHRP artifact itself has a clean trial-path partition: 700 train, 150 validation and 150 test trials. This is stronger evidence than merely inferring the split sizes from the tensor counts.

The serialized paths retain the original absolute source root `/netscratch2/dtaskiran/zoos/STL-10/small/tune_zoo_stl_small_uniform`. This is expected provenance metadata from the original dataset builder; it is not a local filesystem dependency for reading the already preprocessed vectors. A local basename-to-directory mapping against the extracted raw archive is still a pending integrity cross-check.

### Properties

The split objects expose `test_acc`, `training_iteration` and `ggap`, each with one entry per checkpoint snapshot. The first displayed values included:
- `training_iteration`: [0, 1]
- `ggap`: approximately [-999.06825, -0.03553] for train, [-999.10825, -0.02549] for validation, and [-999.10088, -0.02900] for test.

The initial `ggap` value near -999 appears to be a sentinel or an exceptional epoch-0 property; its exact origin has not yet been confirmed. It is not used by the current FSL data path. Do not treat it as a valid generalization gap without inspecting the property-generation code.

### Important upstream row-sampling behaviour / host-overlap risk

The pinned upstream source was inspected at commit `a880e332f556fc71faf8d3753931005d5d019339`:
- `model_xray.data.ghrp_zoos.compile_mz_weights()` concatenates the GHRP trainset, testset and valset weight matrices into one array.
- `scripts/experiments/run_exp1_scz_oml.py::run_fsl()` then samples six individual row indices for few-shot training and up to 300 other row indices for evaluation. It does not sample groups of trial paths.

Consequently, although the original GHRP train/validation/test splits have disjoint trial paths, that separation is discarded when the three matrices are concatenated for Exp 1. Since every trial contributes 51 epoch snapshots, snapshots from the same underlying trial can be selected into both the few-shot train rows and the evaluation rows.

For the 51,000-row seed pool, conditional on the six selected training rows belonging to six distinct trials, there are 300 other epoch snapshots belonging to those same six trials among the remaining 50,994 rows. Sampling 300 evaluation rows uniformly without replacement gives an approximate probability of 83.1% of including at least one of those six training trials. This is a combinatorial estimate based on the observed data shape and the pinned runner's sampling scheme; it is not an empirically measured experiment result. The estimate assumes six distinct trial identities.

Reproduction rule:
- Preserve this row-level sampling behaviour when reproducing the pinned original runner; do not silently patch upstream or alter the experiment under the same label.
- Document the possibility of cross-epoch same-trial overlap when interpreting the reported score.
- A host/trial-disjoint split is a separate robustness/MLS experiment and must use distinct experiment IDs, configuration, outputs and reporting.

### Current D1 status

The successful testset extraction remains a data-format smoke test only. No final combined D1 cache, attack payload, image representation, FSL model, detector metric or Exp 1 CSV has been created.

- [x] Confirm 700/150/150 distinct trial paths and no overlap between the three serialized GHRP splits.
- [x] Confirm exactly 51 checkpoint snapshots per trial over epochs 0–50.
- [x] Record metadata properties and flag the epoch-0 `ggap` sentinel for interpretation.
- [x] Audit original Exp 1 row-level sampling and quantify the potential same-trial cross-epoch overlap risk.
- [ ] Match all 1,000 serialized path basenames to the locally extracted raw `stl_small_seed` trial directories.
- [ ] Inspect/verify `ggap` property-generation semantics if this field is used in analysis.
- [ ] Reconcile the paper's D1 population choice with the seed and two hyperparameter zoos and 2026 journal protocol.
- [ ] Produce the exact original-order combined benign cache and a provenance manifest.
- [ ] Run reduced OSL/FSL with the paper's intended attack payload and record all deviations.
- [ ] Run full original Exp 1 and compare with the 2026 journal results.
- [ ] Proceed to the remaining original Model X-Ray experiments, then the separate permutation-only MLS programme.


## 18. Reproducible local path-mapping check added (2026-12-14)

Added `scripts/diagnostics/audit_d1_trial_path_mapping.py`. It loads only preprocessed pickle metadata, compares all serialized trial path basenames to the local extracted raw `stl_small_seed` directories, verifies each trial has the expected epoch sequence, checks split disjointness, and exits nonzero on any mismatch. It does not call `__get_weights__()`, read raw checkpoint payloads, create a cache, or train a model.

The user's next action is to run the script with the legacy `PYTHONPATH` set. Its result has not yet been observed.


## 19. Local raw/preprocessed seed path-mapping audit PASS (2026-12-14)

The user ran scripts/diagnostics/audit_d1_trial_path_mapping.py from the MLS repository with the legacy GHRP import namespace configured. Result: PASS, exit status 0.

Observed results:
- Preprocessed seed pickle trial paths: 1,000 distinct full paths and 1,000 unique basenames.
- Local raw tune_zoo_stl_small_uniform model directories: 1,000.
- Basename collisions: 0.
- Raw directories missing from preprocessed paths: 0.
- Serialized paths missing from local raw directories: 0.
- Every trial has exactly the expected epochs 0–50 (51 entries); 0 trials have missing, duplicated, or unexpected epochs.
- Trial path overlap: train/validation 0, train/test 0, validation/test 0.
- GHRP split sizes: 700 train trials, 150 validation trials, 150 test trials.
- Metadata properties present in every split: ggap, test_acc, training_iteration.
- Elapsed wall time: 38.64 s; maximum RSS 3,899,648 KiB (about 3.72 GiB); no process swaps; exit status 0.
- No weights were extracted and no cache or training output was created by this audit.

This establishes one-to-one dataset identity between the seed preprocessed artifact and its raw uniform sub-zoo. It does NOT establish that the seed/uniform sub-zoo alone is the complete D1 population.

### D1 population decision: pending journal/reproduction reconciliation

The sources currently contain different counts/units:
- The arXiv v1 preprint (2024), Section IV-C.1, says SCZ has “about 50000 different models”.
- The current pinned 2026 repository's REPRODUCING.md classifies D1 as the SCZ STL10 GHRP zoo with “≈5000 models”.
- Raw D1 assets on Zenodo 6631784, as inventoried locally, contain 2,560 + 2,560 + 1,000 = 6,120 distinct trial directories across hyp_fix, hyp_rand, and uniform; each has 51 checkpoint files, total 312,120 checkpoint snapshots.
- The preprocessed Zenodo 6634139 artefacts are separately published: dataset_stl_small_hyp_fix.pt, dataset_stl_small_hyp_rand.pt, and dataset_stl_small_seed.pt. The latter maps exactly to the 1,000-trial uniform sub-zoo.
- The original Model Zoo paper describes 50,360 unique neural networks across 27 model zoos, and >3.8 million collected model states across the corpus. This is a separate corpus-wide count and must not be conflated with this STL10 D1 sub-zoo.

The 2026 journal article is the primary target; the public arXiv v1 should be treated as a preprint snapshot, not presumed identical to the final article. The exact final-journal D1 population definition is still not established from the metadata available so far. Until verified, keep all three raw/preprocessed sub-zoos separate, do not concatenate them, and do not declare 1,000 or 6,120 trials as the definitive D1 population.

### Updated D1 gate status

- [x] Seed preprocessed pickle loads and original GHRP __get_weights__() works.
- [x] All 1,000 seed/uniform serialized trial path basenames map one-to-one to local raw model directories.
- [x] Every seed trial has 51 unique epoch entries, 0–50.
- [x] GHRP train/validation/test partitions are disjoint by trial path.
- [ ] Inspect and validate the two hyperparameter preprocessed artifacts against their raw archives.
- [ ] Resolve the final journal D1 population definition and snapshot-vs-trial unit.
- [ ] Reproduce the original expected combined-dataset construction, if supported by the journal protocol or authors' code.
- [ ] Only after population selection, materialize the full benign cache with an exact ordering/provenance manifest.
- [ ] Run reduced and full original Exp 1 OSL/FSL and its required baselines.


## 20. D1 population-source reconciliation — three sub-zoos are the working hypothesis (2026-12-14)

A comparison of the pinned journal-era Model X-Ray reproduction materials and the upstream Model Zoo dataset documentation narrows the D1 ambiguity, but does not yet close it.

Evidence from the pinned Model X-Ray rev branch at commit a880e332f556fc71faf8d3753931005d5d019339:
- REPRODUCING.md describes D1 as the SCZ STL10 GHRP zoo with approximately 5,000 models.
- scripts/data_creation/download_zoos.sh downloads all three STL10 small-CNN raw populations: stl_small_hyp_fix, stl_small_hyp_rand, and stl_small_seed.
- scripts/data_creation/01_create_scz_stl10.py expects a single prepared dataset at $MODELXRAY_GHRP_DIR/stl10/dataset.pt and compiles train/test/val snapshots from that dataset.
- The three raw populations in the user's local inventory contain 2,560 + 2,560 + 1,000 = 6,120 distinct trial directories.

Evidence from the official ModelZoos/ModelZooDataset documentation:
- The GHRP collection defines three training-configuration variants: Seed, Hyp-10-fix, and Hyp-10-rand.
- The STL10 small-CNN preprocessed record provides one .pt dataset for each of those variants.
- A model training trajectory has 51 stored states (initialization before training plus epochs 1–50); 51 checkpoints per trial must not be counted as 51 independent training runs.
- The overall corpus-wide count of 50,360 unique models belongs to all 27 model zoos, not to the STL10 SCZ D1 sub-zoo.

Comparison with the paper:
- The public arXiv v1 (2024), Section IV-C.1, says SCZ has about 50,000 different models. Its unit/scope conflicts with the later journal-era REPRODUCING.md value of approximately 5,000 for D1.
- The journal article is published in Journal of Information Security and Applications 101 (September 2026), article 104517, DOI 10.1016/j.jisa.2026.104517. The publisher page currently exposes its abstract/highlights but not the complete D1 methods section in the accessible text. Do not claim the exact final-journal trial count from the abstract alone.

Working hypothesis for the next ingestion step:
- D1 most likely comprises all three STL10 small-CNN sub-zoo configurations, i.e. 6,120 distinct trial directories and 312,120 epoch checkpoint snapshots before filtering.
- This fits the 2026 reproduction guide's "approximately 5,000 models" and the fact the pinned downloader explicitly fetches all three sub-zoos.
- This remains a working hypothesis, not a fully confirmed journal protocol. Keep each preprocessed artifact separate until all three have passed format, metadata and raw-path mapping checks. Do not concatenate or create a final cache yet.
- The 2024 preprint's ≈50,000 count is likely a differing unit/scope (possibly states or a broader collection), but that explanation is not proven. Preserve it as an explicit version discrepancy.

Next:
1. Download the two outstanding preprocessed files dataset_stl_small_hyp_fix.pt (MD5 af9a4803bda3e88b2bec2bbfa1353240) and dataset_stl_small_hyp_rand.pt (MD5 c2bd869abc6a3276ba95d4ade44b5809) from Zenodo record 6634139.
2. Check each checksum and file serialization format before attempting to load; the files are about 3.29 and 3.30 GiB and may have a higher peak memory requirement than the seed artifact.
3. Extend or run the read-only trial-path audit for each corresponding raw directory.
4. Only after all three pass, reconstruct and document how the original single stl10/dataset.pt is expected to be assembled, including ordering/splits; then produce a cache matching the pinned compiler.


## 21. Remaining STL10 preprocessed artefacts downloaded and integrity-checked (2026-12-15)

The user reports both outstanding small-STL10 preprocessed files downloaded locally and passing the published Zenodo MD5 checks. The file headers were inspected and both use PyTorch ZIP serialization (header bytes 504b030400000808, beginning with PK 03 04).

| Preprocessed artifact | Exact size (bytes) | Published / checked MD5 | Serialization |
|---|---:|---|---|
| dataset_stl_small_hyp_fix.pt | 3,535,202,681 | af9a4803bda3e88b2bec2bbfa1353240 — OK | ZIP |
| dataset_stl_small_hyp_rand.pt | 3,548,233,321 | c2bd869abc6a3276ba95d4ade44b5809 — OK | ZIP |

The two files are present under $HOME/data/modelxray/preprocessed_stl10/. This records acquisition and integrity only. Neither has yet been successfully unpickled, inspected, or path-mapped. No vectors were extracted and no cache/training was performed.

Because the headers confirm ZIP serialization, use the project's metadata-only path-mapping script with --mmap, one file per separate process, for the next gate. Do not run both audits concurrently. Expected raw roots:
- fixed: $HOME/data/modelxray/ghrp_zoos/tune_zoo_stl_small_hyperparameter_10_fixed_seeds
- random: $HOME/data/modelxray/ghrp_zoos/tune_zoo_stl_small_hyperparameter_10_random_seeds

Expected trial-directory counts from the raw inventory are 2,560 each, but the path-audit result is pending.


## 22. Fixed-hyperparameter preprocessed dataset audit — path map passes, full-epoch assumption rejected (2026-12-15)

The user's first audit of \`dataset_stl_small_hyp_fix.pt\` used the default strict epoch policy and exited 1. This is not a raw/preprocessed path mismatch and not evidence of file corruption.

Observed:
- MD5 and PyTorch ZIP header had already passed.
- Raw trial directories: 2,560.
- Preprocessed distinct full paths and unique basenames: 2,560.
- Basename collisions: 0.
- Raw directories absent from pickle: 0.
- Pickle paths absent from raw root: 0.
- GHRP split trial paths disjoint: train/validation 0, train/test 0, validation/test 0.
- Retained snapshots: train 82,655; validation 18,390; test 17,829; total 118,874.
- Distinct paths per split: 1,791 / 384 / 385; all 2,560 raw trials appear in exactly one split.
- Exactly 51 snapshots were retained for 1,609 train, 358 validation, and 347 test trials. The other 246 trials retain a subset of epochs.
- Strict epoch equality flagged 182 train + 26 validation + 38 test trials (246 total).
- Peak RSS 4,760,588 KiB (about 4.54 GiB); elapsed 86.02 s; no swap; exit status 1.

Source investigation:
- The official ModelZoos/ModelZooDataset notebook \`code/load_dataset.ipynb\` uses \`ModelDatasetBase(..., weight_threshold=5, epoch_lst=...)\` when building preprocessed datasets.
- Its \`dataset_base.py\` processes each requested checkpoint separately. \`load_checkpoints_remote\` discards a checkpoint if selected layer weights/biases contain NaN or if any selected value exceeds the configured absolute weight threshold; valid checkpoints from the same trial remain in \`data_in/paths/epochs\`.
- Thus a trial can legitimately appear with an incomplete retained epoch sequence. The audit's previous assumption that every trial must retain all 51 snapshots was too strict for hyperparameter zoos. This explanation is source-supported; the next rerun will print the serialized \`weight_threshold\` and \`epoch_lst\` to verify them in this exact file.
- The raw/preprocessed mapping and split disjointness are still valid. The current failed status is specifically the strict full-epoch check.

The audit script is being updated with \`--epoch-policy exact|subset\`:
- \`exact\` remains the default and is suitable for the seed dataset, which retained all 51 epochs per trial.
- \`subset\` accepts missing checkpoints only when each retained epoch is unique and belongs to the requested 0–50 range. It still fails on duplicate epochs, unexpected IDs, path mismatch, basename collisions, or split path overlap.
- The script will print \`weight_threshold\`, requested \`epoch_lst\`, retained snapshots by epoch, full/partial trial counts and omitted snapshot count.

Do not “repair” missing checkpoints, pad or interpolate epochs, or relabel incomplete trials as full trajectories. Preserve the preprocessed GHRP artefact exactly.


## 23. hyp_fix subset-policy audit PASS (2026-12-15)

The user reran the metadata audit on the fixed-hyperparameter preprocessed artifact with \`--mmap --epoch-policy subset\`. Result: PASS, exit status 0.

Artifact:
- File: \`dataset_stl_small_hyp_fix.pt\`
- MD5: \`af9a4803bda3e88b2bec2bbfa1353240\` (previously verified).
- Raw root: \`tune_zoo_stl_small_hyperparameter_10_fixed_seeds\`.
- Serialized \`weight_threshold=5\`.
- Requested \`epoch_lst=[0,1,...,50]\`.

Retained data:
| Split | Distinct trial paths | Retained snapshots | Full 51-epoch trials | Partial-epoch trials | Snapshot omissions vs full grid |
|---|---:|---:|---:|---:|---:|
| Train | 1,791 | 82,655 | 1,609 | 182 | 8,686 |
| Validation | 384 | 18,390 | 358 | 26 | 1,194 |
| Test | 385 | 17,829 | 347 | 38 | 1,806 |
| **Total** | **2,560** | **118,874** | **2,314** | **246** | **11,686** |

All 2,560 raw trial directories map one-to-one to serialized path basenames:
- basename collisions: 0;
- raw directories missing from pickle: 0;
- pickle paths missing from raw root: 0;
- train/validation, train/test, validation/test trial-path intersections: all 0.
- duplicate epoch IDs per trial: 0;
- out-of-range epoch IDs: 0;
- every retained epoch belongs to requested range 0–50.

The previous strict policy exited 1 because it required all 51 epochs for every trial. This assumption was invalid for the hyperparameter preprocessed artifact. The subset policy now passes and preserves the actual GHRP-retained epochs. There are 2,314 complete trajectories and 246 partial trajectories. Total retained snapshots are 118,874 of the theoretical 130,560 (91.05% retained); 11,686 are absent from the preprocessed artifact.

Interpretation caveat:
- The official ModelZooDataset notebook configures \`weight_threshold=5\`; the GHRP loader checks each checkpoint and discards it when the selected layers contain NaNs or absolute values above that threshold.
- The same GHRP loader also catches checkpoint-loading exceptions and returns no sample. The current metadata audit has not inspected each omitted raw checkpoint, so it cannot attribute every omission uniquely to threshold/NaN filtering versus a raw checkpoint load error. The observed partial-trajectory pattern is consistent with the checkpoint-wise preprocessing logic, but the per-epoch exclusion reasons are not yet proven.
- Do not fill, interpolate or synthesize missing epochs; preserve the preprocessed artifact's actual retained rows.

Execution:
- wall time: 72.08 s;
- peak RSS: 4,707,760 KiB (about 4.49 GiB);
- no process swap;
- exit status: 0;
- no weights extracted, no cache created, no detector training.

### Updated hyp_fix gate

- [x] MD5 and PyTorch ZIP format verified.
- [x] Metadata pickle loaded with mmap.
- [x] All 2,560 raw trial paths map one-to-one.
- [x] GHRP train/validation/test trial partitions are disjoint.
- [x] Stored threshold 5 and epoch request 0–50 verified.
- [x] Subset policy passes: unique, in-range retained epochs.
- [x] Retained/full/partial snapshot counts recorded.
- [ ] Determine raw-level reason for omitted checkpoint epochs if required for a deeper integrity claim.
- [ ] Run the same audit on hyp_rand.


## 24. Random-hyperparameter preprocessed dataset audit — one raw trial absent (2026-12-15)

The user ran the metadata-only audit on `dataset_stl_small_hyp_rand.pt` with `--mmap --epoch-policy subset`. The subset epoch checks and GHRP split-disjointness checks passed, but the overall audit correctly exited 1 because one raw trial directory is not represented in the serialized paths.

Artifact and execution:
- Preprocessed file: `dataset_stl_small_hyp_rand.pt`; previously verified MD5 `c2bd869abc6a3276ba95d4ade44b5809` and PyTorch ZIP header `504b030400000808`.
- Raw root: `tune_zoo_stl_small_hyperparameter_10_random_seeds`.
- Stored `weight_threshold=5`; requested epochs are 0–50.
- Wall time 64.46 s; peak RSS 4,773,272 KiB (about 4.55 GiB); no swap; exit status 1.
- The command line began with an accidental `<cd`, so that `cd` invocation failed. The remaining commands nevertheless ran from the already-correct project directory (the subsequent `git pull` and script path succeeded).

Retained GHRP metadata:
| Split | Distinct trial paths | Snapshots retained | Full 51-epoch trials | Partial trials | Omitted slots within retained paths |
|---|---:|---:|---:|---:|---:|
| Train | 1,790 | 82,879 | 1,608 | 182 | 8,411 |
| Validation | 384 | 18,035 | 351 | 33 | 1,549 |
| Test | 385 | 18,390 | 358 | 27 | 1,245 |
| **Total** | **2,559** | **119,304** | **2,317** | **242** | **11,205** |

Metadata checks:
- Duplicate epoch IDs within a trial: 0.
- Retained epoch IDs outside 0–50: 0.
- GHRP trial-path intersections: train/validation 0, train/test 0, validation/test 0.
- Serialized distinct full paths: 2,559; unique basenames: 2,559.
- Raw trial directories: 2,560; basename collisions: 0.
- Raw directories absent from pickle: 1.
- Pickle paths absent from raw root: 0.

The sole raw-only trial is:
`NN_tune_trainable_86a58_00426_426_model::dropout=0,model::init_type=normal,model::nlin=relu,optim::lr=0.0001,optim::optimizer=adam_2021-09-20_12-43-47`.

Source-level interpretation:
- In the pinned GHRP `ModelDatasetBase`, each path is processed independently for every requested epoch. The checkpoint loader returns no sample when loading fails, selected tensors contain NaN, or any selected weight/bias exceeds the absolute threshold.
- After processing, the constructor removes `None` entries from data, paths and epochs. Therefore a trial for which no checkpoint is retained disappears entirely from the serialized path list.
- This is consistent with the one missing raw trial, but the audit output does not establish which of its 51 checkpoints failed, nor prove that all were rejected by these conditions. A raw-level, single-trial forensic check is required before classifying the omission as expected filtering.

Do not fabricate a path row, insert empty weights, lower the threshold, or edit the upstream pickle. Do not mark the hyp_rand path audit PASS yet.

### Next diagnostic gate

Inspect only the missing raw trial's 51 checkpoint files with the same `layer_lst`, `use_bias`, `weight_threshold` and epoch list stored in the preprocessed pickle. Report each epoch as load error, NaN rejection, threshold rejection or retained. This is read-only and must not call `__get_weights__()`, create a cache, or train a detector.

Current result classification:
- Subset epoch validity: PASS.
- GHRP split path disjointness: PASS.
- Raw-to-serialized path coverage: FAIL (one raw trial absent).
- Overall hyp_rand provenance audit: **FAIL / INVESTIGATION REQUIRED**.
- No vector extraction, `weights.npy` cache, attack generation or detector training was performed.


## 25. hyp_rand omitted-trial forensic check — all 51 checkpoints exceed the original threshold (2026-12-15)

The user ran a targeted, read-only inspection of the sole raw-only trial reported in §24, using the exact metadata loaded from `dataset_stl_small_hyp_rand.pt`:
- `layer_lst=[(0,"conv2d"),(3,"conv2d"),(6,"conv2d"),(9,"fc"),(11,"fc")]`;
- `use_bias=True`;
- `weight_threshold=5.0`;
- requested epochs 0–50.

The raw trial directory exists. All 51 expected checkpoint files exist and load successfully. For every checkpoint, the original GHRP checks classify it as `DROP_THRESHOLD`.

| Forensic classification | Count |
|---|---:|
| Dropped for absolute selected weight/bias exceeding 5 | 51 |
| Dropped for NaN | 0 |
| Load errors | 0 |
| Missing checkpoint files | 0 |
| Kept | 0 |
| **Total requested** | **51** |

This establishes why the raw trial is absent from the preprocessed pickle: none of its 51 checkpoint states passes the original GHRP filter. The behavior matches `ModelDatasetBase`, which removes failed/filtered samples and then retains only paths associated with surviving samples. The original preprocessed artifact is therefore consistent with the raw files and its stored filter configuration.

Important distinction:
- The generic path-mapping script still exits 1 because it enforces literal 1:1 coverage of every raw directory by a serialized path. It does not currently have an exception mechanism for a raw trial whose complete epoch trajectory was rejected by the upstream filter.
- The raw-level forensic check resolves that one discrepancy. The provenance reconciliation is **PASS with one documented, expected whole-trial exclusion**; do not describe the original strict script exit code as zero.

### Corrected hyp_rand snapshot arithmetic

The three split snapshot counts sum to **119,304**, not 129,304. The latter was an arithmetic transcription error in the first §24 summary and has been corrected in the manifest and registry.

- Represented trial paths: 2,559 × 51 = 130,509 possible slots.
- Snapshots retained: 119,304.
- Missing slots within represented trials: 11,205.
- One entirely filtered raw trial: 51 additional checkpoint slots.
- Total expected grid: 2,560 × 51 = 130,560.
- Total omitted snapshots: 11,205 + 51 = 11,256.
- Retained fraction of the full raw grid: 119,304 / 130,560 = 91.38%.

The 242 partial trajectories among represented paths remain genuine checkpoint-wise omissions. The additional 51 belong to the single trial fully removed by the threshold filter. No missing checkpoint was reconstructed, and no data was altered.

Execution scope: the forensic check opened only the 51 checkpoint files of the one raw trial and ran the upstream NaN/threshold validation helpers. It did not call `__get_weights__()`, create a cache, generate attacks, or train a detector.

### Updated hyp_rand status

- [x] Preprocessed MD5 and ZIP format verified.
- [x] Pickle metadata loaded using mmap.
- [x] All serialized paths resolve to raw directories.
- [x] All 2,559 represented trial paths are unique; no basename collisions.
- [x] GHRP train/validation/test path partitions are disjoint.
- [x] Retained epochs are unique and within 0–50.
- [x] Sole raw-only trial checked at raw checkpoint level: 51/51 exceed the stored threshold.
- [x] Raw/preprocessed discrepancy explained as an expected original GHRP filter exclusion.
- [ ] Reconcile the exact journal-era D1 population and the construction/order of the combined `stl10/dataset.pt`.
- [ ] Build the final benign weights cache only after population/aggregation semantics are resolved.
- [ ] Run real-data Model X-Ray Exp 1 only after the preceding gates.

No vector extraction, cache, attack generation or detector training has been performed.


## 26. Source audit — D1 population and multi-root split semantics remain unresolved (2026-12-15)

A source-level comparison was performed before attempting to assemble `$MODELXRAY_GHRP_DIR/stl10/dataset.pt`.

### What the pinned Model X-Ray code actually does

- `scripts/data_creation/download_zoos.sh` loops over and extracts all three raw small-STL10 archives in this exact order: `stl_small_hyp_fix`, `stl_small_hyp_rand`, `stl_small_seed`. The script comment labels the collection as the D1 SCZ STL10 small-CNN zoo.
- `REPRODUCING.md` describes D1 as approximately 5,000 models.
- `scripts/data_creation/01_create_scz_stl10.py` does not build a `ModelDatasetBase` dataset. It calls `compile_mz_weights("stl10")`, which expects a pre-existing `$MODELXRAY_GHRP_DIR/stl10/dataset.pt`.
- `compile_mz_weights` simply concatenates `trainset`, `testset`, and `valset` weight matrices in that order. It does not define how the input `dataset.pt` is created.
- No dataset assembly implementation or instructions were found in the pinned reproduction entry point.

### Official GHRP construction semantics

The official ModelZooDataset `code/load_dataset.ipynb` helper creates each preprocessed dataset from one supplied `path` at a time (`path_zoo_root=[path.absolute()]`), and instantiates train, validation and test objects with `ds_split=[0.7,0.15,0.15]`, `weight_threshold=5`, and `shuffle_path=True`.

The underlying `ModelDatasetBase` accepts either one root or a list of roots. It concatenates the directory entries from all roots into one `path_list`, applies one `random.seed(42); random.shuffle(path_list)`, then partitions the shuffled **trial directories** by 70% / 15% / remainder. Only after selecting the split does it iterate the requested epochs and apply checkpoint-level filters.

Consequences:
- A faithful joint dataset from multiple sub-zoos must first select the intended raw roots, then apply one global trial-level shuffle/split across those roots, if that is the protocol intended by the reproduction.
- The three published preprocessed .pt files have been verified separately against their corresponding raw roots. Their saved train/validation/test path memberships were produced per sub-zoo and must not be blindly concatenated under the assumption that they equal a single global multi-root 70/15/15 split.
- Rebuilding a combined pickle from raw checkpoints would reproduce the global split semantics, but exact membership/order also depends on the raw directory enumeration order supplied to `ModelDatasetBase`; its source does not sort the result of `Path.iterdir()`. This ordering detail must be resolved or explicitly documented before calling the result an exact reconstruction.

### Candidate population counts — do not choose yet

| Candidate raw roots | Raw trial directories | Relation to current upstream description |
|---|---:|---|
| hyp_fix + hyp_rand | 5,120 | Closely matches “approximately 5,000” in `REPRODUCING.md` |
| hyp_fix + hyp_rand + seed | 6,120 | Matches the fact that `download_zoos.sh` downloads all three under its D1 section |
| seed only | 1,000 | The separate uniform/seed population; does not match the approximate 5,000 count |

The 5,120 count is a useful clue, not proof that the uniform/seed zoo is excluded. Conversely, downloading all three archives is not proof that all three are included in the final single `stl10/dataset.pt`, because the pinned compile script never assembles that file. Keep both pieces of source evidence in view.

The older 2024 ResearchGate-hosted preprint text says the SCZ zoo contains approximately 50,000 “different models”, whereas the 2026 journal-era reproduction guide says approximately 5,000. The units/scope and version difference are unresolved; do not convert either number into a definitive list of raw roots.

### Gate decision

- Do not concatenate the three serialized split objects as though their splits were a global split.
- Do not move or symlink one sub-zoo into a synthetic `stl10` root and do not run the upstream cache compiler yet.
- Do not rebuild a multi-root preprocessed file until the intended root set and ordering semantics are evidenced.
- The next source-reconciliation task is to verify the D1 population with the authors' final journal protocol / original SCZ data provenance, then design a project-owned builder that records raw root order, enumerated trial order, global shuffle seed, split path lists, checkpoint filtering, and output hashes.

Source files inspected:
- Pinned Model X-Ray `download_zoos.sh`, `REPRODUCING.md`, `scripts/data_creation/01_create_scz_stl10.py`, and `model_xray/data/ghrp_zoos.py`.
- Official ModelZooDataset `README.md`, `code/load_dataset.ipynb`, and `code/checkpoints_to_datasets/dataset_base.py`, repository commit `efccaf3fc2e15dc55788f132d2341861be13312e`.

No data were merged, no weights vectorized, no cache created, and no detector training performed.


## 27. Source audit — D1 population candidate narrowed; epoch selection still open (2026-12-15)

The source audit now supports a more specific working candidate than the prior all-three hypothesis, while preserving the unresolved details.

**Population evidence**
- Pinned journal-era `REPRODUCING.md`: D1 is approximately 5,000 SCZ STL10 small-CNN models.
- Local raw inventory: `hyp_fix` 2,560 trial directories; `hyp_rand` 2,560; `seed/uniform` 1,000.
- `hyp_fix + hyp_rand` therefore gives 5,120 trials and is the strongest count match. All three give 6,120; seed alone gives 1,000.
- Pinned `download_zoos.sh` downloads all three, but its download loop does not establish which roots populate the final `stl10/dataset.pt`.
- The 2024 preprint's approximately 50,000 SCZ "models" is a different version/unit statement from the current pinned guide's approximately 5,000 and is not silently reconciled.

**Construction evidence**
- Pinned `scripts/data_creation/01_create_scz_stl10.py` expects an existing `stl10/dataset.pt`; it does not create it.
- Pinned `model_xray.data.ghrp_zoos.compile_mz_weights` concatenates trainset, testset and valset weights in that order.
- Official GHRP `load_dataset_from_path` handles one root per invocation. The underlying `ModelDatasetBase` can accept a list of roots and performs one global `random.seed(42)` / `random.shuffle` over the enumerated trial directories before 70/15/remainder splitting.
- The three Zenodo preprocessed artifacts were generated/audited as separate per-zoo datasets. Their split objects must not be treated as a joint global split without reproducing the path-selection protocol.
- The retained preprocessed objects request epochs 0–50. The Model X-Ray compilation code consumes all rows presented by the saved object, but the pinned repository does not disclose the construction/epoch arguments for `stl10/dataset.pt`.

**Decision status**
- Leading candidate: `hyp_fix + hyp_rand` (5,120 underlying trials).
- Not final: exact inclusion of `seed`, requested epoch(s), and the precise order used to build the missing `dataset.pt` remain unconfirmed.
- The prior "all three are likely D1" wording is superseded by this better-supported but still provisional two-population candidate.
- A project-owned read-only script now mirrors GHRP's root enumeration, seed-42 shuffle and split arithmetic and writes candidate split manifests from the local WSL directory order. It does not load checkpoints or weights.

No raw roots have been merged, no dataset pickle or `weights.npy` created, and no training has run.


### Code check for the read-only global-root diagnostic

The new project-owned diagnostic passed Python syntax compilation and a synthetic smoke test with 20 temporary trial directories. It reproduced a 14/3/3 split and generated an auditable JSON manifest. This is only a code-level smoke test; the real WSL filesystem enumeration/split manifests have not yet been collected.


## 28. WSL root-order diagnostic results and revised interpretation (2026-12-15)

The read-only candidate split diagnostic ran successfully on the user's actual WSL directories. It reported:

| Root candidate | Total trial directories | Train | Validation | Test |
|---|---:|---:|---:|---:|
| hyp_fix + hyp_rand | 5,120 | 3,584 | 768 | 768 |
| hyp_fix + hyp_rand + seed | 6,120 | 4,284 | 918 | 918 |
| seed only | 1,000 | 700 | 150 | 150 |

For hyp_fix+hyp_rand the per-split source counts are train 1,782/1,802; validation 378/390; test 400/368 (hyp_fix/hyp_rand). For all three they are train 1,784/1,797/703; validation 376/397/145; test 400/366/152 (hyp_fix/hyp_rand/seed). Seed alone yields the known 700/150/150 split.

The local WSL directory-order and shuffled-order SHA256 values are stored in the experiment registry and artifact manifest. The detailed JSON manifests exist locally in `reports/raw/d1_global_root_split_audit/`; they are not yet checked into Git because their absolute path strings should be reviewed/sanitized before public version control.

**What this resolves:** local path enumeration and GHRP seed-42 global split arithmetic are now measured for every candidate root set.

**What this does not resolve:** which candidate root set and which epoch list were used by the final journal pipeline. Split counts are not snapshot counts.

### Public-code-history limitation

The pinned Model X-Ray public repository history shows the end-to-end reproduction guide was rewritten in May 2026 (commit `f6738a3`), and the data-creation entry points/download script were added in May 2026 (commit `ef55439`). The published D1 script only expects an existing `stl10/dataset.pt`; it contains no builder for that file. Therefore neither the pinned compile code nor its public downloader proves the original root aggregation or selected epochs.

The earlier 2024 preprint states about 50,000 SCZ models. The separate seed artifact has 1,000 raw trials × 51 possible epochs = 51,000 state snapshots. This is a useful version/unit-count clue only; the journal-era guide says about 5,000 and the preprint and journal counts must not be silently conflated. The final journal publisher page exposes the abstract in indexed public text but not the D1 construction details needed to settle this point.

No checkpoint was opened by the split diagnostic. No raw roots were merged, no dataset pickle or `weights.npy` created, and no detector training has run.



## 29. Epoch-50 count supports a 4,693-model D1 reconstruction candidate (2026-12-15)

The hyp_fix epoch-50 metadata count is train 1,625 + validation 362 + test 353 = **2,340** retained final checkpoints. The earlier hyp_rand epoch-50 metadata count is 1,635 + 355 + 363 = **2,353**. Combined, the two hyperparameter-varying STL10 roots provide **4,693 epoch-50 checkpoint snapshots** from 5,120 raw trials (91.66% retained at the final epoch). There are 427 raw trial directories without an epoch-50 entry.

The seed/uniform artifact contains 1,000 complete 0–50 trajectories, i.e. 1,000 epoch-50 checkpoints. If included, all three roots would contribute 5,693 final-epoch checkpoints.

This is strong supporting evidence for the working journal-era candidate `hyp_fix + hyp_rand` with `epoch_lst=[50]`: the retained final-state count 4,693 is near the pinned reproduction guide's "approximately 5,000 models". It does not prove that the authors used exactly these roots or epoch 50. The 2024 arXiv preprint's Section IV-C1 says SCZ has about 50,000 different models and discusses a 3 benign + 3 malicious training sample split with remaining models for test. This is a separate publication version and must not be silently substituted for the journal-era guide. The current public journal landing-page/indexed text does not disclose enough D1 construction details to resolve the root/epoch question.

The epoch-50 counts were read from metadata in the per-root preprocessed files, not from a combined global-split dataset. Do not combine their separate train/validation/test splits as the global split. The project candidate global path split remains 3,584/768/768 trial directories for hyp_fix+hyp_rand; the final retained checkpoint counts per those global partitions still need to be established by the joint-root GHRP builder.

No vectors, final cache, attacks or training have been produced.


## 30. Candidate D1 builder prepared; no dataset assembled yet (2026-12-15)

Added `scripts/data_creation/build_d1_candidate_dataset.py`, which invokes the pinned GHRP `ModelDatasetBase` on `[hyp_fix, hyp_rand]` at epoch 50, with the original five-layer selection, bias enabled, threshold 5, one seed-42 global split and 70/15/remainder trial partitions. It checks retained path order against the user-run root-split JSON and verifies the expected total of 4,693 retained epoch-50 checkpoint samples before saving.

The script defaults to two Ray/CPU threads, refuses to overwrite an existing output without `--force`, and writes a local SHA256 provenance manifest. It does not extract weight vectors or create the final `weights.npy`.

The script has been statically reviewed but has not yet been executed against real checkpoints. The selected roots and epoch remain a clearly labeled best-supported journal-era reconstruction, not author-confirmed exact provenance.


## 31. Builder first-run failure: legacy PyTorch namespace (2026-12-15)

The user attempted the candidate D1 builder after syntax compilation. It exited on the first train split before reading checkpoints:
`AttributeError: module 'torch' has no attribute '_six'` in the pinned GHRP `dataset_base.py` at its legacy `torch._six.string_classes` type check. The observed process duration was 2.26 s and peak RSS 245,000 KiB; no swap, no outputs and no checkpoint reads are evidenced.

The candidate builder has been patched with a process-local compatibility shim defining `torch._six.string_classes=(str,)` only when PyTorch does not expose `torch._six`. This preserves the Python 3 string-type check for the `pathlib.Path` roots supplied by our builder, avoids changing the pinned upstream checkout and keeps PyTorch 2.4.0+cpu unchanged.

This is an engineering compatibility adaptation, not a methodological change to the GHRP filter/split/epoch behavior. The builder still has not run successfully; no D1 dataset pickle or `weights.npy` exists yet.


## D1 candidate builder update — GHRP validation selector correction (2026-12-15)

The first runtime retry confirmed that the process-local PyTorch compatibility shim works: the pinned GHRP loader entered the train split and loaded checkpoints with two Ray workers. The train partition reported 3,286 retained epoch-50 checkpoints from 3,584 trial paths. The process peaked at 1,109,076 KiB RSS and used no swap.

The run then stopped before saving any artifact. The builder had passed the project label `"validation"` directly as GHRP's `train_val_test` argument. In the pinned `ModelDatasetBase`, the recognized three-way selectors are exactly `"train"`, `"val"`, and `"test"`; an unrecognized value does not select the validation slice and leaves the full path list intact. The log's 5,120/5,120 validation progress and subsequent manifest mismatch are consistent with this source-level behavior.

The MLS builder now maps project key `validation` to GHRP selector `val`, while retaining `valset` as the serialized object key. No upstream files were modified. The next retry must verify that validation loads only its 768 manifest trial paths, then test loads its 768, and that all three filtered partitions satisfy the path-order checks and the aggregate epoch-50 count check. No `dataset.pt`, `weights.npy`, attacks, or detector-training results were produced by the failed run.


## D1 candidate dataset assembled successfully — 2026-12-15

The user reran the builder after the GHRP selector correction. All three global path splits matched the manifest and completed checkpoint filtering:
- train: 3,286 retained epoch-50 checkpoints from 3,584 trial directories;
- validation: 704 from 768;
- test: 703 from 768;
- total: **4,693** retained epoch-50 checkpoints, matching the pre-established per-root metadata total.

The builder saved `$HOME/data/modelxray/ghrp_zoos/stl10/dataset.pt` and its sidecar `dataset.manifest.json`. Dataset SHA256 reported by the builder: `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.

This is a successful assembly of the best-supported journal-era D1 candidate using the pinned GHRP loader. It is not proof that the original authors used these exact roots/epoch because the public source still lacks the original `stl10/dataset.pt` builder and definitive dataset-construction statement.

The user-provided terminal excerpt is truncated in the `/usr/bin/time -v` section; wall time, peak RSS and swap status for this successful run are therefore not recorded here. The log explicitly states that no weight vectors, `weights.npy`, attacks or detector training were produced.

Next gate: independently verify the saved pickle and sidecar hash, object keys/classes, split lengths, path uniqueness/disjointness and epoch IDs. Only after that verification proceed to the pinned Model X-Ray weight compiler and audit the generated matrix's shape, dtype, order and hash. Original Exp 1 training remains pending; all MLS permutation-only experiments remain deferred until the original reproduction track is completed.


## D1 candidate pickle independently validated — 2026-12-15

The user ran an independent read-only validation against the saved candidate `dataset.pt` and sidecar manifest. Result: **PASS**, exit status 0.

Checks evidenced by the terminal output:
- dataset SHA256 equals `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`;
- `trainset`, `valset`, `testset` contain 3,286 / 704 / 703 retained samples respectively;
- all retained path lists have matching cardinality and no duplicates;
- all epoch IDs are exactly `[50]`;
- trial paths are disjoint across the three splits;
- sidecar manifest total is 4,693;
- no `weights_in` vector cache was present before compilation.

The validation completed in 3.56 s, peak RSS 528,452 KiB, no swap, exit 0. No dataset modifications, weight vectorization, `weights.npy`, attacks or detector training occurred.

The candidate pickle is now independently validated. Next: use the **pinned original** `scripts/data_creation/01_create_scz_stl10.py` with `MODELXRAY_GHRP_DIR=$HOME/data/modelxray/ghrp_zoos`. The pinned `compile_mz_weights` concatenates rows in the exact order `trainset`, `testset`, then `valset`; preserve this upstream behavior. Audit `weights.npy` for expected shape (candidate estimate: 4693 × 2864), float32 dtype, finite values, file hash, and no row/order modifications before starting Exp 1. This shape remains to be confirmed by actual cache creation. Original Exp 1 training and all MLS perturbation experiments remain pending.


## Original D1 weight cache compiled and validated — 2026-12-15

The user ran the pinned upstream `scripts/data_creation/01_create_scz_stl10.py` against the independently validated candidate `stl10/dataset.pt`. The original compiler completed with exit status 0 and wrote `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`.

Compiler output: shape **(4693, 2864)**, dtype **float32**. This confirms the expected number of rows and vector dimension. The pinned `compile_mz_weights` order is trainset, testset, valset; preserve this exact original ordering.

An independent read-only cache validation passed:
- shape `(4693, 2864)`;
- dtype `float32`;
- all values finite;
- SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

Compilation resource record: 6.74 s wall time, peak RSS 692,540 KiB, no swap, exit 0. No detector training was run.

This closes D1 candidate assembly, pickle verification and original weight-vector cache generation. The D1 population remains a best-supported reconstruction rather than author-confirmed exact provenance.

Next: perform a narrowly scoped OSL/FSL pipeline smoke test on CPU with `--methods fsl --n-repeats 1 --x-range 1`. For a minimal operational check use `--mode es` (one training epoch); this is explicitly a smoke test, **not** the paper's upper-bound default (`--mode ub`, up to 100 epochs). The upstream runner uses at most 300 evaluation models and six few-shot training rows per repeat. If no payload file is supplied/configured, the attack path defaults to the random pseudo-payload setting; record that as a payload deviation from a real-payload replication. Do not run B1/B3/threshold baselines in this CPU smoke. After successful pipeline validation, decide CPU feasibility for the original UB protocol; only then scale to the planned Exp 1 run. MLS permutation experiments remain deferred until original reproduction is completed.


## Exp 1 OSL/FSL CPU pipeline smoke passed — 2026-12-15

The user executed the pinned upstream `run_exp1_scz_oml.py` with `--methods fsl --n-repeats 1 --x-range 1 --mode es --imsize 100 --seed 0`, forcing CPU and leaving `MODELXRAY_PAYLOAD_FILE` unset. The runner loaded the D1 candidate cache with shape (4693, 2864), performed GF preprocessing, and completed one OSL Siamese training epoch (19 steps).

The generated `fsl_osl.csv` passed the user's structural/numeric check: exactly one row for X=1, finite centroid and 1-NN accuracies. Values observed: centroid **0.501667**, 1-NN **0.500000**. These are smoke-test outputs only (one repeat, one epoch, one X, pseudo-random payload), not paper-reproduction metrics or evidence of detector quality.

Resource record: 18.00 s wall time, peak RSS 2,088,440 KiB, no swap, exit 0. TensorFlow oneDNN and CPU feature messages were informational. The FSL image preprocessing, model construction, training, inference, CSV output and validation path all completed.

Next gate: make one CPU upper-bound feasibility probe with `--methods fsl --n-repeats 1 --x-range 1 --mode ub` and the same fixed seed and pseudo-random payload setting. This tests the paper-aligned up-to-100-epoch callback path for runtime and stability; it is still a pilot, not the full Exp 1. Capture actual epochs/steps from TensorFlow logs, wall time, peak RSS and CSV. Based on that, plan the full FSL grid (30 repeats, X=1…23) without conflating smoke/pilot/paper-scale results. Keep B1/B3/threshold baselines separate because their code requests 4,000/1,000 benign train/test rows, exceeding the current 4,693-row candidate population when interpreted literally; their sampling/size semantics must be audited before execution. Real malware payload replication remains unavailable in this run: unset payload means the upstream attack pipeline uses a uniform pseudo-random payload. Do not fetch or execute malware; preserve this as an explicit deviation and keep the defensive detector study on inert data. MLS permutation-only experiments remain deferred until original reproduction is completed.


## Exp 1 FSL upper-bound CPU feasibility probe — 2026-12-15

The user ran the pinned upstream Exp 1 runner in CPU mode with `--methods fsl --n-repeats 1 --x-range 1 --mode ub --imsize 100 --seed 0`; `MODELXRAY_GHRP_DIR` pointed to the candidate STL10 cache, `MODELXRAY_PAYLOAD_FILE` was unset, and OMP/TensorFlow thread limits were 2. The runner loaded weights shape (4693, 2864), started FSL repeat 0 at X=1, printed a 19/19 progress line and returned “All requested methods complete”.

Observed result: process exit status 0; wall time 3:36.33; user CPU time 420.53 s; CPU utilization 195%; peak RSS 2,150,288 KiB; no swap. This is a successful one-repeat/X=1 upper-bound-mode CPU feasibility probe. It does not establish a full Exp 1 reproduction. The console excerpt alone does not establish the number of epochs actually executed, and the CSV has not yet been independently inspected; no accuracy metric is recorded here.

The payload remains the upstream uniform pseudo-random default because no payload file was configured, so this is not a real-payload reproduction. The candidate D1 population remains a best-supported reconstruction, not author-confirmed exact provenance. Next: read and validate the probe's `fsl_osl.csv`, record only actual metrics, and determine the actual epoch count before planning the full grid. Original Exp 1, remaining Model X-Ray experiments and all MLS permutation-only experiments are still pending.


## Exp 1 FSL upper-bound CPU probe — output validation — 2026-12-15

The user validated the probe output `$HOME/data/modelxray/exp1_fsl_ub_cpu_probe/fsl_osl.csv`. It has exactly one row and the expected columns `repeat, X_hat, X, centroid, nn`; values: repeat 0, X_hat 1, X 1, centroid 0.500000, 1-NN 0.500000. Required-field, row-count, X and finite-value assertions all passed.

Record these numbers only as technical pilot output (single repeat, X=1, CPU upper-bound mode, payload unset -> upstream uniform pseudo-random payload). They are not a full replication or evidence of useful detection performance. Combined probe resources: wall 3:36.33, peak RSS 2,150,288 KiB, no swap, process exit 0. Do not equate TensorFlow progress 19/19 with 100 epochs; actual epoch count has not been established.

Next: perform a staged CPU cost/fidelity check before committing to the 30-repeat × 23-severity FSL grid; preserve the D1 candidate-provenance and payload deviations. Original full Exp 1, other Model X-Ray experiments, and MLS permutation experiments remain incomplete.


## Exp 1 FSL upper-bound probe — correct interpretation of --x-range — 2026-12-15

A user run passed `--x-range 23` to the pinned upstream `run_exp1_scz_oml.py`. It completed successfully (exit 0; wall 3:34.70; peak RSS 2,249,208 KiB; no swap) and printed only `repeat=0 x=23`. This is a **single X=23 run**, not an X=1…23 sweep.

Source inspection at pinned commit `a880e332f556fc71faf8d3753931005d5d019339` confirms argparse uses `type=int, nargs="+"` for `--x-range`. Passing a single token `23` sets `x_range=[23]`; default `X_RANGE` is `[1,2,...,23]`. The prior instruction saying `--x-range 23` would sweep X=1…23 was incorrect and has been explicitly corrected. A full single-repeat range must omit `--x-range` (use default) or pass all 23 integers, e.g. `--x-range $(seq 1 23)`.

The output CSV is not yet inspected; no accuracy metrics are assigned to this X=23 run. Payload unset means upstream uniform pseudo-random default. Continue to separate technical probes from the original protocol and keep the D1 candidate population provenance caveat visible.


## Exp 1 FSL upper-bound CPU sweep — TensorFlow OOM at X=23 — 2026-12-15

The user ran the pinned Exp 1 FSL runner in UB mode with one repeat and default `X_RANGE=1…23` (no `--x-range`). The output directory is `$HOME/data/modelxray/exp1_fsl_ub_cpu_x1-23_single_repeat_correct`. At X=23 the runner printed `[exp1 FSL] FAILED repeat=0 x=23: ResourceExhaustedError()`; TensorFlow failed to allocate a CPU float tensor shape [6400,4096]. BFC allocator reported 7.59 GiB in use, pool limit 8,172,785,664 bytes, no available bytes and no largest free block. Peak RSS 7,322,904 KiB, no swap. Wall time 1:09:20, user CPU 8,011.07 s, process exit 0.

The runner catches a per-X exception, prints FAILED, continues and can still print “All requested methods complete”/exit 0. Therefore this run is **not** a successful complete X=1…23 sweep. The supplied excerpt does not contain earlier progress lines or the CSV; earlier X successes and their metrics remain unverified. Next: inspect `fsl_osl.csv`, enumerate exactly which X values were recorded and identify omissions. Do not retry the same full sweep or scale to 30 repeats on the current CPU/RAM configuration. Do not silently change upstream architecture/batch settings. D1 is still a best-supported reconstruction, payload unset still means pseudo-random default, full original Exp 1 remains incomplete and MLS permutation-only experiments remain deferred.


## Exp 1 FSL UB CPU partial sweep — exact CSV results and memory failure — 2026-12-15

The user audited the continuous one-repeat UB run CSV. It contains exactly 18 rows, repeat 0 at X=1…18, no duplicate (repeat,X) keys, all numeric metrics finite. X=19…23 are absent. The validation script passed its partial-data checks and correctly reported `Sweep completo: False`.

| X | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|
| 1 | 0.500000 | 0.501667 |
| 2 | 0.500000 | 0.496667 |
| 3 | 0.500000 | 0.498333 |
| 4 | 0.500000 | 0.496667 |
| 5 | 0.500000 | 0.495000 |
| 6 | 0.500000 | 0.498333 |
| 7 | 0.498333 | 0.495000 |
| 8 | 0.503333 | 0.505000 |
| 9 | 0.500000 | 0.518333 |
| 10 | 0.496667 | 0.501667 |
| 11 | 0.501667 | 0.486667 |
| 12 | 0.500000 | 0.501667 |
| 13 | 0.500000 | 0.503333 |
| 14 | 0.503333 | 0.486667 |
| 15 | 0.500000 | 0.488333 |
| 16 | 0.501667 | 0.491667 |
| 17 | 0.496667 | 0.488333 |
| 18 | 0.503333 | 0.511667 |

These are pilot metrics from one repeat, CPU, payload unset (uniform pseudo-random default), and a best-supported reconstructed D1 population; do not compare as if they were paper results or claim detector effectiveness from them. They cluster around 0.5.

At X=23 in the continuous process TensorFlow threw `ResourceExhaustedError` allocating [6400,4096] float CPU tensor. Allocator used 7.59 GiB of its 8,172,785,664-byte pool and reported 0 available. Process peak RSS 7,322,904 KiB, no swap, wall 1:09:20. The upstream runner catches per-X errors, so exit status 0 and the “complete” footer are not sufficient evidence that all X values ran.

Pinned runner source samples the train/test indices once per repeat before its X loop using `np.random.default_rng(seed)`. A fresh invocation for each missing X with the same seed=0 recreates the same repeat-0 data split, though TensorFlow's model initialization/random stream will not necessarily be bit-identical to the former continuous process. A prior isolated X=23 UB process completed in ~3:34 with peak RSS ~2.15 GiB, suggesting separate fresh processes are a promising mitigation for cross-X allocator accumulation.

Next: run only X=19…23 individually in separate processes/output subdirectories and validate one row per X. Do not rerun the 18 successful values or scale to 30 repeats before evaluating feasibility. Full Exp 1, remaining Model X-Ray experiments and MLS permutation-only experiments remain incomplete.


## Exp 1 FSL UB CPU — all X=1…23 now have pilot rows — 2026-12-15

The user completed isolated FSL UB runs for X=19…22 and validated each one-row CSV. The previously isolated X=23 run was revalidated. Combining these with the earlier validated CSV containing X=1…18 gives one valid row for every X=1…23, all repeat 0.

| X | Centroid accuracy | 1-NN accuracy | Wall time | Peak RSS (KiB) |
|---:|---:|---:|---:|---:|
| 1 | 0.500000 | 0.501667 | continuous sweep | aggregate peak 7,322,904 |
| 2 | 0.500000 | 0.496667 | continuous sweep | aggregate peak 7,322,904 |
| 3 | 0.500000 | 0.498333 | continuous sweep | aggregate peak 7,322,904 |
| 4 | 0.500000 | 0.496667 | continuous sweep | aggregate peak 7,322,904 |
| 5 | 0.500000 | 0.495000 | continuous sweep | aggregate peak 7,322,904 |
| 6 | 0.500000 | 0.498333 | continuous sweep | aggregate peak 7,322,904 |
| 7 | 0.498333 | 0.495000 | continuous sweep | aggregate peak 7,322,904 |
| 8 | 0.503333 | 0.505000 | continuous sweep | aggregate peak 7,322,904 |
| 9 | 0.500000 | 0.518333 | continuous sweep | aggregate peak 7,322,904 |
| 10 | 0.496667 | 0.501667 | continuous sweep | aggregate peak 7,322,904 |
| 11 | 0.501667 | 0.486667 | continuous sweep | aggregate peak 7,322,904 |
| 12 | 0.500000 | 0.501667 | continuous sweep | aggregate peak 7,322,904 |
| 13 | 0.500000 | 0.503333 | continuous sweep | aggregate peak 7,322,904 |
| 14 | 0.503333 | 0.486667 | continuous sweep | aggregate peak 7,322,904 |
| 15 | 0.500000 | 0.488333 | continuous sweep | aggregate peak 7,322,904 |
| 16 | 0.501667 | 0.491667 | continuous sweep | aggregate peak 7,322,904 |
| 17 | 0.496667 | 0.488333 | continuous sweep | aggregate peak 7,322,904 |
| 18 | 0.503333 | 0.511667 | continuous sweep | aggregate peak 7,322,904 |
| 19 | 0.496667 | 0.495000 | 3:33.87 | 2,245,304 |
| 20 | 0.498333 | 0.498333 | 3:28.38 | 2,248,600 |
| 21 | 0.498333 | 0.481667 | 3:39.72 | 2,248,628 |
| 22 | 0.485000 | 0.535000 | 3:41.55 | 2,182,792 |
| 23 | 0.716667 | 0.580000 | 3:34.70 | 2,249,208 |

For X=19…22 each isolated run exited 0, CSV validation passed, and no swap was used. X=23 was the earlier isolated one-X UB probe and passed schema/value validation. The continuous X=1…23 process separately OOMed at X=23; its partial CSV includes X=1…18. These records must remain distinct.

Important stochastic/provenance caveat: pinned runner samples train/test indices with local `np.random.default_rng(seed)`, so separate invocations with seed 0 recreate the same row split. It does **not** set TensorFlow's RNG seed: `tf.random.set_seed(seed)` remains commented out in `model_xray/models/siamese.py`. The pseudo-random payload path is also unseeded because `EmbedPayloadConfig.embed_payload_rng_seed` defaults to an NA value and `MalBytes.get_bytes` uses `np.random.default_rng()`. Model initialization and payload byte realizations therefore differ stochastically between processes; process restarts do not constitute a bitwise-identical continuation of the uninterrupted sweep.

Classify this as **repeat-0 all-X pilot coverage assembled from one continuous partial run plus isolated per-X restarts**, not the complete 30-repeat original experiment. Metrics cluster near chance except for the single X=23 observation (0.716667 centroid, 0.58 1-NN), which should be retained and later remeasured across repeats rather than over-interpreted. Original D1 provenance remains candidate reconstruction; payload is pseudo-random, not the paper's real payload. Full replication and other Model X-Ray experiments remain incomplete; MLS permutation-only work remains deferred.


## Exp 1 FSL UB CPU — X=23 three-repeat stress test passed — 2026-12-15

The user executed three consecutive repeats for X=23 in one fresh CPU process. All three progress blocks completed and the generated `fsl_osl.csv` passed independent assertions for row count 3, repeat IDs [0,1,2], X=23 and finite metric values.

| Repeat | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|
| 0 | 0.668333 | 0.711667 |
| 1 | 0.508333 | 0.613333 |
| 2 | 0.490000 | 0.538333 |

Runtime was 11:08.87 wall; user CPU 1,310.15 s; CPU utilization 197%; peak RSS 3,135,060 KiB; no swap; exit 0. The runner's UB configuration permits up to 100 epochs, but no exact epoch count was logged, so actual epochs are unverified.

This demonstrates feasibility of 3 repeats at one severity in a fresh process, not the full 30×23 grid. Earlier continuous X=1…23 one-repeat execution OOMed at X=23 after X=1…18; one-X separate processes and this 3-repeat X=23 process succeeded. This suggests, but does not yet prove across 30 repeats, that restarting between severity values limits TF allocator accumulation.

Stochastic caveats: metrics vary by repeat, TF RNG is not seeded in the pinned code, and random payload generation uses an unseeded NumPy generator. An earlier isolated X=23 single run produced centroid 0.716667 / 1-NN 0.580000, while repeat 0 here is 0.668333 / 0.711667. Do not conflate these or present a deterministic curve. Payload unset -> uniform pseudo-random default; D1 -> best-supported reconstruction. No real-payload paper replication yet.

Next: run the pending local consolidation/validation of the all-X one-repeat results, then a longer high-X per-process memory stability test before launching a 30-repeat per-X schedule. Other original Model X-Ray experiments and WP2-WP6 remain pending.


## Repeat-0 Exp 1 pilot consolidation utility added — 2026-12-15

Added project-owned diagnostic `scripts/diagnostics/consolidate_exp1_fsl_pilot.py` to validate and consolidate the six source CSVs for X=1…23. It checks exact source coverage (X1–18 from the continuous partial CSV, X19–22 from isolated folders, X23 from the earlier isolated run), repeat=0, X_hat=X, finite metrics and duplicate-free coverage. It emits `fsl_osl.csv` plus `manifest.json` with SHA256 hashes, output provenance and caveats, by default under `$HOME/data/modelxray/exp1_fsl_ub_repeat0_allx`. It refuses to overwrite unless `--force` is given. Code committed; not yet executed, so no aggregated artifact is claimed.


## Exp 1 FSL UB X=23 — five-repeat CPU stress test passed — 2026-12-15

The user ran five consecutive repeat IDs 0–4 for X=23 in a single fresh CPU process. All five rows passed independent CSV validation.

| Repeat | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|
| 0 | 0.670000 | 0.748333 |
| 1 | 0.501667 | 0.678333 |
| 2 | 0.511667 | 0.681667 |
| 3 | 0.511667 | 0.621667 |
| 4 | 0.566667 | 0.735000 |

Runtime 18:52.65 wall; user CPU 2,220.08 s; CPU 197%; peak RSS 3,802,184 KiB (~3.63 GiB); no swap; exit 0. TF retracing warning was non-fatal. Actual UB epochs per repeat are not known from the displayed 19/19 progress line; callback config is up to 100 epochs with threshold stop.

This makes five-repeat single-severity X=23 technically feasible on this host. It does not establish feasibility of the complete 30×23 workload. The repeat metrics have dispersion and should not be over-interpreted; model RNG and pseudo-payload RNG are unseeded. Dataset/payload caveats remain.

The same terminal session's first command to run the pilot consolidator stopped because the default output CSV/manifest already existed. The script protected existing files as intended; the user has not shown the prior files' contents or hashes. No newly created/verified consolidated artifact can yet be claimed. Run the helper into a fresh output directory to avoid overwrite.

Next: verify a fresh consolidation artifact and plan the per-X 30-repeat workload with estimated CPU wall time and isolation. No WP2/WP3 work until original WP1 gates are closed.
