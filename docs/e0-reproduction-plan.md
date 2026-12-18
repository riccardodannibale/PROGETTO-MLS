# E0 — Piano tecnico di replica Model X-Ray

## Obiettivo

Stabilire una baseline verificabile prima di sviluppare le estensioni sulle permutazioni. Il clone upstream deve restare separato dal repository MLS.

Riferimento fissato: [danigil/ModelXRay](https://github.com/danigil/ModelXRay), branch `rev`, commit `a880e332f556fc71faf8d3753931005d5d019339`.

## Stato WSL (2026-12-14)

Diagnostica fornita dall'utente: Ubuntu 24.04.5, CPython 3.12.3 risolto dal venv non correlato `~/.venvs/volatility3`, CPU i7-12650H (16 logical CPUs), 7.6 GiB RAM, nessun `nvidia-smi`. Snapshot completo in `docs/wsl-environment-2026-12-14.md`.

Conseguenze: environment separato CPython 3.11.9; TensorFlow CPU 2.15.1 e PyTorch CPU 2.4.0; iniziare da plot-only/GF e singolo run OSL ridotto; non pianificare SRNet 256×256 come primo tentativo. La scelta `tensorflow-cpu` al posto del pacchetto upstream `tensorflow` mantiene la versione TensorFlow ma costituisce una deviazione di packaging da annotare.

## Fasi

### E0-0 — Ambiente e provenienza

1. Verificare il checkout con `bash scripts/diagnostics/verify_modelxray_checkout.sh`.
2. Seguire `docs/wsl-cpu-setup.md` per installare uv, CPython 3.11.9 e l'environment isolato in `~/.venvs/modelxray-cpu`.
3. Non alterare `~/.venvs/volatility3` né il Python di sistema.
4. Eseguire il plot-only e il GF synthetic smoke test.
5. Acquisire solo D1 STL10 quando il software e la memoria hanno superato i controlli preliminari.

### E0-1 — Smoke plot-only e GF (controlli preliminari, non replica)

Dal clone upstream:
```bash
python scripts/plots/plot_all.py
```

Poi, dal repository MLS:
```bash
python scripts/diagnostics/run_modelxray_gf_smoke.py \
  --upstream-root "$HOME/upstream/ModelXRay-a880e33" \
  --output reports/figures/gf_synthetic_smoke.png
```

Il primo comando rigenera figure dai CSV inclusi upstream. Il secondo esegue il codice GF pinned su pesi sintetici inerti. Nessuno dei due costituisce un risultato scientifico della replica.

### E0-2 — D1 / Exp 1 SCZ STL10

Entry point:
`scripts/experiments/run_exp1_scz_oml.py`.

Protocollo del runner:
- X in 1…23 per float32;
- OSL CNN 100×100;
- training few-shot di 6 file per ripetizione (3 benigni, 3 attaccati);
- evaluation centroid e 1-NN;
- default 30 ripetizioni;
- test host estratti dal pool rimanente (il runner corrente usa fino a 300 modelli per il test per ripetizione);
- baseline B1/B3/B4–B7, se richieste.

Il download upstream `scripts/data_creation/download_zoos.sh` scarica sia D1 che D5. Per iniziare non usarlo: seguire i comandi mirati D1 in `docs/wsl-cpu-setup.md` e scaricare soltanto i tre archivi STL10.

Sequenza suggerita:
1. compilare i pesi D1 con `01_create_scz_stl10.py`;
2. fare un singolo run ridotto OSL, `--methods fsl --n-repeats 1 --x-range 1`, su CPU;
3. misurare tempo e memoria e verificare il CSV;
4. soltanto se sostenibile, fare 30 ripetizioni e X=1…23;
5. ripetere le baseline con budget documentato, dopo aver validato FSL.

Il run ridotto è uno smoke test e non sostituisce la configurazione completa.

### E0-3 — D2/D3 / Exp 2 Famous CNNs

Entry point:
`scripts/experiments/run_exp2_famous_cnns.py`.

Dataset:
- train piccolo: MobileNet, NASNetMobile, MobileNetV3Large;
- test ID: DenseNet121, EfficientNetV2B0/B1, MobileNetV2, MobileNetV3Small;
- test OOD grande: architetture fino a 100M parametri, secondo gli elenchi nel runner.

Esperimenti da distinguere:
- OSL CNN 100×100;
- SRNet 256×256;
- valutazione ID small;
- valutazione OOD large;
- OML (training e test alla stessa severità X);
- AL/cross-X per il Weighted Metric.

Il codice corrente usa default 30 ripetizioni, mentre il preprint 2024 riporta 50. Prima di fissare il numero di ripetizioni per la replica journal, confrontare con la versione pubblicata. Per SRNet verificare prima la VRAM: la guida upstream indica circa 16 GB GPU a 256×256.

### E0-4 — D4 / Exp 2.5 MaleficNet OOD

Entry point:
`scripts/experiments/run_exp2_5_maleficnet_ood.py`.

Scopo: valutare detector addestrati con X-LSB su dati MaleficNet spread-spectrum non visti durante il training.

La versione software corrente usa default 10 ripetizioni e ricrea l'addestramento X-LSB perché il pipeline pubblico non salva il checkpoint Keras. Il preprint 2024 riporta una selezione fra run con numerazione almeno fino a 48. Non sono configurazioni da trattare come equivalenti senza riscontro sulla versione journal.

Valutare risultati per architettura e payload, oltre all'aggregato: i conteggi benign/stego del dataset non sono bilanciati. Non usare soltanto accuracy aggregata per sostenere il trasferimento.

La rigenerazione dell'attacco MaleficNet richiede l'environment separata indicata in upstream `SETUP.md`. Il caricamento di cache già create può richiedere soltanto l'environment primaria. Il percorso e la provenienza delle cache vanno registrati.

## Metriche e artefatti

Registrare almeno:
- accuracy centroid e 1-NN per X e per split;
- Weighted Metric e ogni componente usata per calcolarlo;
- media e intervallo di confidenza secondo la procedura del paper;
- risultati separati per architettura e payload per MaleficNet;
- confusion matrix e metriche per classe quando i dati lo consentono;
- wall time, peak RAM/VRAM se misurabile;
- log integrale, comando, config, seed, manifest, commit.

Le metriche ROC/AUROC, AUPRC, TPR@FPR 1% saranno parte dei detector e benchmark MLS; non vanno confuse con i risultati accuracy/WM della replica originale.

## Payload e sicurezza operativa

Non archiviare payload potenzialmente malevoli nel repository. Per i primi controlli di funzionamento usare dati binari sintetici/inerti e dichiarare la deviazione dal payload originale. Un confronto strettamente identico al paper richiede disponibilità verificabile del payload originale previsto dal protocollo e un ambiente di ricerca isolato approvato; non scaricare né eseguire campioni sconosciuti sulla normale installazione WSL.

## Criteri di accettazione E0

E0 non è “completato” quando gli script terminano. Per ogni esperimento si richiedono:
1. configurazione e dataset ricostruibili;
2. split e payload documentati;
3. metriche e plot generati dai CSV prodotti;
4. confronto quantitativo con le tabelle/figure della versione journal (e, separatamente, del preprint);
5. spiegazione delle discrepanze e dei limiti;
6. commit che registra script MLS di supporto e report di replica, senza copiare codice upstream.

Una replica può essere dichiarata parziale se una condizione non è riproducibile, purché la deviazione sia esplicita.


## D1 progress update — 2026-12-14 17:27 Europe/Rome

Environment checks now confirmed by the user:
- TensorFlow 2.15.1; PyTorch 2.4.0+cpu.
- GHRP and Model X-Ray both import from the pinned external checkout.
- `uv pip check`: all 113 packages compatible.

Zenodo preprocessed STL10 record 6634139:
- `dataset_stl_small_seed.pt` downloaded to `$HOME/data/modelxray/preprocessed_stl10/`.
- Exact file size 1,555,241,577 bytes.
- MD5 `afd64c690e8888a10d31dfed4eadda78` verified successfully.

Next gate: inspect the preprocessed pickle one split at a time and invoke `__get_weights__()` only for a controlled single-split test. Capture output dimensions/dtype and peak RSS. Do not yet create a full merged cache, download the other large preprocessed files, or launch any Exp 1 training. The seed zoo is a compatibility probe, not yet the declared full D1 population.


## D1 update — legacy GHRP pickle import (2026-12-14)

The first `torch.load` attempt on the checksum-verified `dataset_stl_small_seed.pt` failed before extraction with `ModuleNotFoundError: No module named 'checkpoints_to_datasets'`. The serialized objects use the legacy top-level module name documented in Model Zoo's loader notebook; the vendored source is also installed under `ghrp.checkpoints_to_datasets`. This is an import-root issue, not evidence of archive corruption or memory exhaustion (max RSS 733,128 KiB; no swap; Python exited normally with status 1).

Next: add `$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp` to `PYTHONPATH`, test the top-level import without loading a pickle, then rerun the one-file / one-split extraction test. No upstream source modification.


## D1 update — legacy pickle namespace check passed (2026-12-14 17:40 Europe/Rome)

The user verified that both the pickle's legacy import name and the installed package name resolve:
`checkpoints_to_datasets.dataset_base` and `ghrp.checkpoints_to_datasets.dataset_base`. Both point to the same vendored GHRP source file under the pinned external Model X-Ray checkout. The command used only an environment-level `PYTHONPATH` setting; neither upstream source nor the pickle was modified.

This is an import-only PASS. The next step is to retry loading the checksum-verified `dataset_stl_small_seed.pt` with `weights_only=False` while that `PYTHONPATH` remains set. Inspect split objects and cardinalities before invoking `__get_weights__()` on the test split. Continue to treat this seed zoo as a compatibility probe, not the final D1 population, until the 2026 journal protocol and zoo selection are reconciled.


## D1 update — first successful real-checkpoint weight extraction (2026-12-14 17:40+ Europe/Rome)

The legacy GHRP import namespace fix was confirmed to work. The checksum-verified `dataset_stl_small_seed.pt` unpickled into three `ModelDatasetBase` objects. Each split uses `mode="checkpoint"`, epochs 0–50, layers `[(0,conv2d),(3,conv2d),(6,conv2d),(9,fc),(11,fc)]`, and `use_bias=True`.

Observed sizes: train 35,700; validation 7,650; test 7,650; total 51,000 model-state snapshots. Calling the original testset `__get_weights__()` returned a CPU float32 tensor of shape `(7650, 2864)` (83.58 MiB). Total elapsed load + extraction was 39.79 s; peak RSS 3,900,664 KiB; no swap; exit status 0.

The 51 states per model across epochs 0–50 make the 51,000 count consistent with 1,000 underlying STL10 seed trials, rather than 51,000 independent models. The raw `stl_small_seed` inventory also contains 1,000 trial directories with 51 checkpoint files apiece. Keep the distinction between trials/hosts and checkpoint snapshots explicit.

This is a successful data-format/extraction smoke test only. It does not create the final D1 cache or train/evaluate a detector. Next inspect GHRP `paths`, `epochs`, `properties` and cross-epoch host grouping; then reconcile the exact D1 population and epoch semantics with the 2026 journal article. Keep the three STL10 populations separate until the protocol is established. Do not modify upstream code.

The pinned upstream `compile_mz_weights()` concatenates the train, test and validation snapshots, while the Exp 1 runner samples individual rows from the resulting matrix. Reproduction should first preserve that upstream behaviour; any host-grouped or leakage-controlled alternative belongs in a clearly separated MLS analysis, not a silent reproduction change.


## D1 update — serialized trial paths are disjoint, Exp 1 sampling is row-level (2026-12-14)

The user's path/epoch audit of `dataset_stl_small_seed.pt` confirms:
- trainset: 700 unique trial paths × 51 epochs = 35,700 rows;
- validation: 150 unique trial paths × 51 epochs = 7,650 rows;
- testset: 150 unique trial paths × 51 epochs = 7,650 rows;
- all epoch IDs 0–50 are present in each split;
- all three trial-path intersections are empty.

This confirms the pickle's internal split is trial-disjoint. However, the pinned Model X-Ray compiler concatenates trainset, testset and valset snapshots, and Exp 1 then samples individual rows rather than trial groups. Thus distinct epoch snapshots from one trial can appear in the few-shot rows and evaluation rows. For 51,000 rows, 51 per trial and six selected train rows, the conditional combinatorial chance that 300 sampled evaluation rows include at least one of the six train trials is approximately 83.1% if those six selected rows are from distinct trials. This is a protocol characteristic/risk to report, not a justification to silently modify the original runner.

Next: compare serialized path basenames with local raw archive trial directories; reconcile the exact D1 zoo selection and the 2026 journal protocol; then build the cache using the exact pinned upstream concatenation and row order. A trial-grouped evaluation can be added later as a separate MLS robustness experiment.

No cache, attack or detector training has been produced yet.


## Next D1 metadata check — local raw/preprocessed basename mapping

Run the project-owned read-only metadata audit after enabling the legacy GHRP import namespace:

```bash
cd "$HOME/PROGETTO-MLS"
git pull --ff-only origin main
source "$HOME/.venvs/modelxray-cpu/bin/activate"
export UPSTREAM_DIR="$HOME/upstream/ModelXRay-a880e33"
export GHRP_LEGACY_ROOT="$UPSTREAM_DIR/external_code/ghrp/src/ghrp"
export PYTHONPATH="$GHRP_LEGACY_ROOT${PYTHONPATH:+:$PYTHONPATH}"
python scripts/diagnostics/audit_d1_trial_path_mapping.py
```

The script compares the 1,000 serialized path basenames with local raw `stl_small_seed` model directories, verifies one-to-one basename mapping, verifies 51 epoch IDs per trial, and rechecks trial-path disjointness. It does not vectorize weights, read raw checkpoint files, create `weights.npy`, or train a detector. A PASS is required before building the seed provenance manifest/cache.


## D1 update — seed sub-zoo path mapping passed; D1 population remains unresolved (2026-12-14)

The new read-only audit script passed against local raw tune_zoo_stl_small_uniform: all 1,000 serialized preprocessed trial basenames match exactly 1,000 raw model directories; no collisions, no omissions, and all 51 epochs (0–50) are present once per trial. GHRP split trial paths are disjoint (700/150/150). Audit wall time was 38.64 s; peak RSS 3,899,648 KiB; no process swap.

This validates the seed sub-zoo artifact and its raw counterpart. It does not settle the population to use for D1. The preprint (arXiv v1, 2024) says about 50,000 SCZ models; current journal-era REPRODUCING.md says D1 has approximately 5,000; local raw files contain 6,120 distinct trials across three sub-zoos (fixed hyperparameter, random hyperparameter, uniform), or 312,120 epoch checkpoints. The Model Zoo paper's 50,360 unique networks is a corpus-wide count across 27 zoos, not an STL10 D1 count. Therefore keep the three sub-zoos separate until the exact journal D1 selection/aggregation is verified. Do not start cache compilation or training yet.

Next work:
1. Inspect preprocessed hyperparameter files and verify their metadata against raw directories.
2. Reconcile the current journal-era reproduction docs with the article's dataset section.
3. Identify the exact expected stl10/dataset.pt construction and ordering before implementing orchestration only in the MLS repo.


## D1 update — likely full population identified; two preprocessed artefacts still to audit

The journal-era pinned REPRODUCING.md describes D1 as approximately 5,000 SCZ STL10 models. The pinned download_zoos.sh explicitly downloads all three small-STL10 sub-zoos (fixed hyperparameter, random hyperparameter, seed). The official ModelZoos/ModelZooDataset project documents exactly these three configurations and publishes separate preprocessed .pt files. The local raw inventory totals 6,120 distinct trial directories / 312,120 saved checkpoint snapshots.

Working hypothesis: the journal-era D1 uses all three sub-zoos (about six thousand independent training trials), not only the 1,000-trial seed/uniform subset. The preprint's “about 50,000” figure is inconsistent and must be preserved as a version/unit discrepancy; the public journal page does not expose enough full-text D1 details to assert the exact count conclusively.

Next:
- Download the two remaining preprocessed STL10 files (fixed and random hyperparameter configurations), verify MD5, and inspect serialization header before loading.
- Audit each artifact against the corresponding raw root, using memory mapping only if its torch serialization format supports it.
- Then inspect how to construct the single stl10/dataset.pt expected by the pinned Model X-Ray compiler. Do not merge the three splits or build final weights.npy until ordering and partition semantics are understood.


## Memory-safe metadata audit option

The D1 path audit now accepts --mmap for preprocessed artifacts saved in PyTorch's newer ZIP serialization format. First inspect the first four bytes of a downloaded file; ZIP-format files begin with PK followed by ZIP signature bytes. Do not pass --mmap to legacy-format PyTorch checkpoint files, because torch.load will reject mmap for those.

Example:
```bash
python scripts/diagnostics/audit_d1_trial_path_mapping.py \
  --dataset "$HOME/data/modelxray/preprocessed_stl10/dataset_stl_small_hyp_fix.pt" \
  --raw-root "$HOME/data/modelxray/ghrp_zoos/tune_zoo_stl_small_hyperparameter_10_fixed_seeds" \
  --mmap
```

This option memory-maps tensor storages and is intended for path/epoch metadata checks that do not access the full tensor contents. It does not guarantee low peak memory for subsequent vectorization.


## D1 update — remaining preprocessed files downloaded and verified (2026-12-15)

The user confirms both additional artifacts passed MD5 and have PyTorch ZIP-format headers:
- fixed: 3,535,202,681 bytes; MD5 af9a4803bda3e88b2bec2bbfa1353240.
- random: 3,548,233,321 bytes; MD5 c2bd869abc6a3276ba95d4ade44b5809.

Next, run the metadata/path audit separately for each file using --mmap, matching each preprocessed file to its exact raw zoo directory. This is safe for ZIP-format tensor storage metadata; do not run the two audits in parallel. No successful unpickle/path audit is established yet, and no vectors, combined cache or detector training have been produced.


## D1 update — hyp_fix strict epoch audit explained by GHRP filtering (2026-12-15)

The hyp_fix artifact maps all 2,560 trial paths to the 2,560 raw directories with no collisions/missing paths and has disjoint GHRP train/validation/test trial partitions. It retains 118,874 snapshots: 82,655 train, 18,390 validation, 17,829 test. Of 2,560 trials, 2,314 retain all 51 requested snapshots and 246 retain only a subset (182 train, 26 val, 38 test). The strict all-epochs audit exited 1 only because 246 trajectories are incomplete in the preprocessed data.

The official ModelZooDataset loader notebook specifies weight_threshold=5. The GHRP loader tests each checkpoint independently and drops a checkpoint if selected parameters contain NaN or exceed the absolute threshold; other checkpoints for the same trial remain. Therefore missing epochs are consistent with intentional preprocessing filters, not necessarily missing/corrupt raw files. The audit script is being updated to distinguish exact trajectories from valid retained subsets. Re-run hyp_fix with --epoch-policy subset and check the serialized weight_threshold / epoch_lst values before treating it as PASS.

Do not pad missing epochs or infer their vectors. The preprocessed artifact is authoritative for the original filter policy.


## D1 update — hyp_fix subset audit passed (2026-12-15)

The hyp_fix artifact passes its metadata/path audit with \`--mmap --epoch-policy subset\`. All 2,560 raw trial directories map one-to-one to serialized paths, the GHRP split path sets are disjoint, all retained epoch IDs are unique and within 0–50, and the serialized threshold is 5.

Retained snapshots: train 82,655; val 18,390; test 17,829; total 118,874. There are 2,314 complete 51-epoch trajectories and 246 partial trajectories (182/26/38 by split); 11,686 of the theoretical 130,560 snapshot slots are absent. Time 72.08 s, peak RSS 4,707,760 KiB, no swap, exit 0.

GHRP source indicates checkpoints can be rejected for NaN/threshold conditions and load exceptions are also skipped. We have not individually checked each omitted raw checkpoint, so record the exclusion mechanism as consistent with preprocessing, not proven for every missing epoch. Preserve the actual preprocessed rows; do not pad/interpolate.

Next: perform the same mmap subset audit on hyp_rand. No weights/cache/training yet.


## D1 update — hyp_rand metadata audit found one unrepresented raw trial (2026-12-15)

The user-run `--mmap --epoch-policy subset` audit of the random-hyperparameter preprocessed file verified threshold 5, requested epochs 0–50, unique/in-range retained epoch IDs, and disjoint train/validation/test path sets. It did **not** pass overall: 2,559 serialized paths correspond to 2,559 raw directories, while the raw root contains 2,560 directories. One raw-only directory is:

`NN_tune_trainable_86a58_00426_426_model::dropout=0,model::init_type=normal,model::nlin=relu,optim::lr=0.0001,optim::optimizer=adam_2021-09-20_12-43-47`.

Retained metadata:
- Train: 1,790 trial paths, 82,879 snapshots, 1,608 complete and 182 partial trajectories; 8,411 missing epoch slots within retained paths.
- Validation: 384 paths, 18,035 snapshots, 351 complete and 33 partial trajectories; 1,549 missing slots.
- Test: 385 paths, 18,390 snapshots, 358 complete and 27 partial trajectories; 1,245 missing slots.
- Total: 2,559 represented trial paths, 119,304 retained snapshots, 2,317 complete and 242 partial trajectories. Duplicate and out-of-range epoch IDs are both zero. Split path intersections are all zero.
- Raw mapping: 2,559 serialized basenames vs 2,560 raw directories; no collisions, no serialized path missing from raw, one raw directory missing from the pickle.
- Elapsed 64.46 s; peak RSS 4,773,272 KiB; no swap; exit 1.

The pinned GHRP source shows that samples are dropped checkpoint-by-checkpoint on load exceptions, NaNs or selected weights/biases above the configured threshold; paths are filtered to those with retained samples. Thus a trial absent in its entirety may have had all requested checkpoints rejected, but this is not yet demonstrated for the named directory.

Next action: run a targeted read-only forensic check of the named raw trial using the exact `layer_lst`, `use_bias`, `weight_threshold` and requested epoch list stored in `dataset_stl_small_hyp_rand.pt`. Classify every checkpoint as load error / NaN / threshold / retained. Do not edit the pickle, reconstruct a missing path, lower filters, build the D1 cache, or start training before this is resolved.

The one-character `<` before `cd` in the user's pasted shell command caused only the `cd` line to fail; subsequent commands ran from the already-correct working directory and the audit executed. No weight vectorization, cache, attacks or training occurred.


## D1 update — hyp_rand whole-trial omission confirmed as expected threshold filtering (2026-12-15)

A targeted check against the sole raw-only random-hyperparameter trial loaded the exact layer list, bias setting, threshold and epoch range from the preprocessed artifact. The directory exists and all 51 checkpoint files exist and load. All 51 are rejected by the original GHRP threshold check (`weight_threshold=5`); zero are rejected for NaN, zero produce load errors, zero are missing and zero are retained.

Thus the single raw directory omitted from the serialized `paths` is an expected whole-trial exclusion under the same upstream preprocessing policy. The generic mapping script's exit 1 is still accurately recorded: it requires every raw directory to be represented literally and has no rule for trials whose entire trajectory is filtered. After the forensic verification, the semantic raw/preprocessed reconciliation is PASS with one explicitly documented filter exclusion. Do not edit the pickle or lower the threshold to force inclusion.

Arithmetic correction to the first hyp_rand audit summary:
- train 82,879 + validation 18,035 + test 18,390 = **119,304** retained snapshots (not 129,304; the earlier total was an arithmetic transcription error).
- 2,559 represented trials × 51 = 130,509 possible slots; 11,205 slots are absent within those represented trials.
- The fully filtered raw trial contributes another 51 omitted slots.
- 2,560 × 51 = 130,560 possible raw checkpoint slots; 119,304 retained, 11,256 omitted, 91.38% retained.

Hyp_rand now has an explained provenance path: 2,559 represented raw trials pass path resolution, plus one raw trial excluded in full by the original threshold rule. Epoch/split checks remain valid. No vector extraction/cache/training has occurred.

Next remains unchanged: reconcile the journal D1 zoo population and original combined-dataset construction, then build the cache and reproduce original Model X-Ray Exp 1. Do not begin the separate permutation-only MLS track before the original baseline.


## D1 update — do not concatenate per-zoo pickle splits into a presumed global dataset (2026-12-15)

The official GHRP helper notebook creates a preprocessed file from one zoo root at a time. In contrast, the underlying GHRP `ModelDatasetBase` accepts a list of raw roots, concatenates their trial directories, shuffles the combined list once with Python seed 42, and splits that global trial list 70/15/15 before expanding trials into epoch checkpoints.

Therefore, if Model X-Ray's D1 is a joint multi-root population, its correct semantics are a single global split over the selected raw roots. Concatenating the already-separated train/validation/test objects from the three individual GHRP preprocessed files would retain each zoo's independently created split memberships, not recreate one global split.

The exact D1 roots are still not proven:
- hyp_fix + hyp_rand = 5,120 raw trials, closely matching the pinned `REPRODUCING.md` description of D1 as approximately 5,000 models;
- all three roots = 6,120 trials, matching the three archives downloaded by the pinned `download_zoos.sh` D1 loop;
- seed alone = 1,000 trials.

This is an unresolved source discrepancy, not a basis for a guess. The pinned compile script expects an already-created `stl10/dataset.pt` and only concatenates its train/test/validation weights; it does not construct the file or tell us how the roots are combined. Also, GHRP obtains child directories using `Path.iterdir()` without sorting before applying `random.shuffle`, so reproducing exact split membership requires documenting the initial enumeration order as well.

Next: resolve the intended D1 root set and path order from the final journal protocol / author provenance. Only then add a project-owned, auditable builder. No cache or training until this gate passes.


## D1 update — journal-era source audit narrows the population candidate (2026-12-15)

The pinned Model X-Ray `REPRODUCING.md` labels D1 as the SCZ STL10 small-CNN zoo with approximately 5,000 models. The verified raw inventory contains 2,560 fixed-hyperparameter trials, 2,560 random-hyperparameter trials and 1,000 uniform/seed trials:
- hyp_fix + hyp_rand = 5,120 trial directories;
- hyp_fix + hyp_rand + seed = 6,120 trial directories;
- seed alone = 1,000 trial directories.

This makes `hyp_fix + hyp_rand` the strongest current candidate for the journal-era D1 population. It is a reasoned working selection, not yet a definitive author-confirmed fact: the pinned downloader downloads all three archives, but downloading an archive does not prove that its models enter the single compiled D1 pool. The older 2024 preprint describes approximately 50,000 SCZ "models", while the pinned 2026 reproduction guide says approximately 5,000; those version/unit descriptions must remain separate.

The assembly gap is now explicit:
- The pinned `01_create_scz_stl10.py` only invokes `compile_mz_weights("stl10")`; it expects an existing `stl10/dataset.pt`.
- `compile_mz_weights` concatenates the GHRP trainset, testset and valset weights in that order. It does not create or populate `dataset.pt`.
- The official GHRP notebook helper `load_dataset_from_path` constructs one population root per call. The lower-level `ModelDatasetBase` can accept multiple roots; if used jointly, it concatenates each root's directory entries, calls `random.seed(42)` and `random.shuffle` once, then applies 70/15/remainder splits to trial directories before checkpoint/epoch filtering.
- The published preprocessed pickle files were audited separately, each against one raw root. Their per-zoo train/validation/test membership is not the same protocol as a single joint multi-root split and must not be blindly concatenated as if it were.
- The existing preprocessed objects request epochs 0–50. The pinned Model X-Ray compiler consumes every retained row in those objects. The pinned data-creation entry point does not state the intended epoch selection for the missing `dataset.pt`; therefore the trial-vs-snapshot count and the correct checkpoint epoch selection remain open.

A project-owned, read-only diagnostic `scripts/diagnostics/audit_d1_global_root_split.py` has been added. It mirrors the pinned GHRP root enumeration, shuffle seed and split arithmetic for three candidate root sets and writes the actual local enumeration order and split path lists. It reads directory names only: no checkpoints, tensor storage, weight vectorization, cache, attacks or training.

Next gates:
1. Run the new root-order diagnostic on WSL to capture the real `Path.iterdir()` order and candidate split manifests.
2. Resolve epoch selection and the exact population from the final journal-era D1 provenance before building the single dataset object.
3. Only then add a separate MLS-owned builder and verify its path/epoch list against the accepted manifest.

Current conclusion: `hyp_fix + hyp_rand` is the leading D1 population candidate (5,120 trials), but the final dataset assembly is not yet authorized as exact. No D1 cache or detector training exists.


The new global-root diagnostic has passed a syntax check and a synthetic smoke test over 20 temporary trial directories (70/15/15 produced 14/3/3). This validates the implementation mechanics only; it is not a result on the user's actual raw STL10 directories. The script is stdlib-only and does not touch checkpoint contents.


## D1 update — candidate root-order/split audit run on WSL (2026-12-15)

The user ran `scripts/diagnostics/audit_d1_global_root_split.py` against all three locally extracted raw STL10 roots. The script enumerates child trial directories with unsorted `Path.iterdir()`, appends roots in the supplied order, applies the GHRP seed-42 shuffle and calculates trial-level 70/15/remainder splits. No checkpoint files or tensors were opened.

Observed candidate results:

| Candidate roots | Trial directories | Train | Validation | Test |
|---|---:|---:|---:|---:|
| hyp_fix + hyp_rand | 5,120 | 3,584 | 768 | 768 |
| hyp_fix + hyp_rand + seed | 6,120 | 4,284 | 918 | 918 |
| seed only | 1,000 | 700 | 150 | 150 |

For the leading `hyp_fix + hyp_rand` candidate, split composition is:
- Train: hyp_fix 1,782; hyp_rand 1,802.
- Validation: hyp_fix 378; hyp_rand 390.
- Test: hyp_fix 400; hyp_rand 368.

For all three roots:
- Train: hyp_fix 1,784; hyp_rand 1,797; seed 703.
- Validation: hyp_fix 376; hyp_rand 397; seed 145.
- Test: hyp_fix 400; hyp_rand 366; seed 152.

The seed-only candidate reproduces the already audited 700/150/150 path split.

Path-order hashes from the user's WSL filesystem:
- hyp_fix + hyp_rand: enumeration `aca26b6a6443d004adf5bd4d61b1c24b3a04ddf40b052c36443445bd0e92a8c5`; shuffled `847238b91116d633eadbcc66dff74bb4ee251fb15719a6adbe3416ef9634c5af`.
- all three: enumeration `647c530dd5e8719168fd1bf57ceb6a341c882880390a291c889cd3322859b4db`; shuffled `328056a6567c19fa52eca63340ce61744803df38b3a11be0922ad4494fd08727`.
- seed only: enumeration `65b4a6af9a2c52a0339798df22c45774f6d327772e5bee99a4ee7d1185aa4489`; shuffled `2e0fda1e549ebe979bdab84730d3d25e6c8ec06d41b220bda8cbe3aa90efb159`.

These are candidate global split manifests derived from the current local filesystem enumeration. They demonstrate that the GHRP split mechanics can be reproduced and show the result for each root set; they do not decide which root set the original paper used or which epochs it selected. The JSON files are present locally under `reports/raw/d1_global_root_split_audit/`; they have not yet been committed to Git because their manifest contents have not been independently reviewed for absolute local path strings.

### Additional source provenance clarification

The pinned public Model X-Ray GitHub history shows that the public `REPRODUCING.md` rewrite was introduced in May 2026 (commit `f6738a3`), while the public data-creation entry points and `download_zoos.sh` were added in May 2026 (commit `ef55439`). The D1 entry point compiles an already-existing `stl10/dataset.pt`; it does not contain the code that creates that dataset object. Thus the public reproduction repository is not, by itself, provenance for the original D1 assembly or epoch selection.

The 2024 preprint states approximately 50,000 SCZ models. The verified seed/uniform artifact has exactly 1,000 trial directories with 51 requested snapshots each (51,000 possible state snapshots before filtering). This numerical correspondence may reflect a different population or counting unit in the earlier version, but it does not prove that the journal-era D1 uses seed. The 2026 journal article landing page is open access but its publicly indexed page exposes only the abstract, not enough dataset-construction detail to settle this.

Next gate: determine the journal-era D1 snapshot/epoch selection and root population from an authoritative final-version method or author-supplied provenance. Do not equate 5,120 trial directories with 5,120 model-state snapshots unless the selected epoch list is confirmed.


## D1 update — epoch-50 checkpoint counts measured for hyp_fix (2026-12-15)

The user inspected the fixed-hyperparameter preprocessed artifact using `torch.load(..., mmap=True)` and counted retained paths per epoch without vectorizing weights.

Observed `hyp_fix` epoch-50 rows:
- train: 1,625;
- validation: 362;
- test: 353;
- total: **2,340 distinct trial paths with a retained epoch-50 checkpoint**.

The earlier `hyp_rand` metadata audit recorded epoch-50 rows train 1,635, validation 355, test 363, total **2,353**. Therefore the two hyperparameter-varying roots together have 4,693 retained epoch-50 checkpoints from 5,120 raw trial directories. This is 91.66% of the raw trial count; 427 trials do not have a retained epoch-50 row. The separately audited seed/uniform artifact has 1,000 complete 51-epoch trajectories, hence 1,000 epoch-50 rows; including it would raise the combined epoch-50 candidate to 5,693.

This strengthens the working candidate `hyp_fix + hyp_rand`, epoch 50 only: 4,693 final-state checkpoints is close to the pinned journal-era reproduction guide's approximate 5,000 D1 models. It is still a reconstruction hypothesis, not a proven statement from the final journal methods. The published 2024 preprint says SCZ has about 50,000 different models and describes a 3-benign/3-malicious train set with the rest used for testing; that older count must not be conflated with the journal-era guide or assumed to identify the epoch/root selection. The publicly accessible journal landing-page text exposes abstract/metadata, not the D1 dataset-construction details.

Important: the 2,340 and 2,353 totals come from the separate per-root preprocessed files. They establish the aggregate number of retained epoch-50 checkpoints but do not determine their counts under the candidate global 70/15/15 split. The global split manifest remains the source for path membership, and a raw joint-root builder must reapply the exact GHRP split then checkpoint filtering.

No weight vectors, `weights.npy`, attacks or detector training were produced by this metadata count.

Next: implement a project-owned builder that calls the pinned GHRP `ModelDatasetBase` with roots `[hyp_fix, hyp_rand]`, `epoch_lst=[50]`, small-CNN layer list, bias enabled, threshold 5, seed-42 joint path shuffle and 70/15/15 trial split. Label this output as the best-supported journal-era reconstruction (not author-confirmed exact) unless additional authoritative paper provenance is obtained.


## D1 update — candidate builder prepared (2026-12-15)

A project-owned builder has been added at `scripts/data_creation/build_d1_candidate_dataset.py`. It calls the pinned legacy GHRP `ModelDatasetBase` rather than reimplementing checkpoint filtering/vectorization. It is intentionally limited to the best-supported journal-era candidate:
- roots in order: `hyp_fix`, then `hyp_rand`;
- `epoch_lst=[50]`;
- small-CNN layers `[(0,conv2d),(3,conv2d),(6,conv2d),(9,fc),(11,fc)]`;
- `use_bias=True`, `weight_threshold=5`;
- one global GHRP seed-42 shuffle over raw trial paths, followed by 70/15/remainder splits;
- `num_threads=2` by default for the WSL CPU/RAM environment.

Before building, the script requires the user's WSL candidate split JSON generated by `audit_d1_global_root_split.py`. It verifies the root paths and ensures GHRP's post-filter retained paths form an ordered subsequence of the global split manifest. It also checks that the total epoch-50 retained count is 4,693 (2,340 hyp_fix + 2,353 hyp_rand) before saving. It writes the dataset to a user-specified path plus a local JSON manifest with SHA256. Existing output is not overwritten unless `--force` is given.

This builder produces a **best-supported journal-era reconstruction**, not an author-confirmed exact copy of the missing original `stl10/dataset.pt`. The paper-version and source gap remains explicit. It does not vectorize weights or create `weights.npy`; after this dataset pickle is verified, the next separate step is to invoke the pinned Model X-Ray compiler and audit the resulting matrix shape, dtype, order and hash.


## D1 candidate-builder compatibility fix — PyTorch 2.4 vs legacy GHRP (2026-12-15)

The first real builder invocation stopped at the first GHRP `ModelDatasetBase` constructor with `AttributeError: module 'torch' has no attribute '_six'`. This is a compatibility issue in the pinned GHRP implementation: its path conversion checks `torch._six.string_classes`, an internal PyTorch namespace removed in modern releases. The process exited after 2.26 s at 245,000 KiB peak RSS; no checkpoint loading, dataset save, weight vectorization, cache, attacks or training occurred.

A project-owned, process-local compatibility bridge has been added to `build_d1_candidate_dataset.py`: when `torch._six` is absent, it defines `torch._six.string_classes=(str,)` before importing/calling the GHRP loader. The roots passed by this script are already `pathlib.Path` objects, so the legacy string-type check remains semantically correct. No upstream file is modified and no package version is changed.

The exact pinned-source search found the `torch._six` reference in GHRP `dataset_base.py` and `dataset_properties.py`; the current candidate builder invokes `dataset_base.py`. The process-local shim is therefore narrowly scoped to the called code path.

Next: rerun the same builder command after pulling the compatibility-fix commit. Stop and report if another exception occurs; do not lower threshold or alter root/epoch/split settings.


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

The user ran the pinned upstream command `scripts/data_creation/01_create_scz_stl10.py` against the independently validated candidate `stl10/dataset.pt`. The original compiler completed with exit status 0 and wrote `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`.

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

The user executed the pinned upstream `run_exp1_scz_oml.py` with `--methods fsl --n-repeats 1 --x-range 1 --mode ub --imsize 100 --seed 0`, forcing CPU, leaving `MODELXRAY_PAYLOAD_FILE` unset, and setting OMP/TensorFlow thread limits to 2. The runner loaded the D1 candidate cache with shape (4693, 2864), entered FSL repeat 0 at X=1, emitted a 19/19 progress line, and reported that all requested methods completed with CSVs under `$HOME/data/modelxray/exp1_fsl_ub_cpu_probe`.

The command exited 0. Resource record: 3:36.33 wall time, 420.53 s user CPU, 195% CPU utilization, peak RSS 2,150,288 KiB, no swap. This establishes that the pinned FSL `ub` path completes as a one-repeat/X=1 CPU feasibility probe. The supplied console excerpt does not independently establish the number of training epochs actually run (the single 19/19 line is not enough to assert that 100 epochs were executed), and the generated CSV has not yet been inspected. No accuracy value is recorded from this run.

This is not the full Exp 1 grid, not a 30-repeat evaluation, and not a completed scientific reproduction. The unset payload setting activates the upstream uniform pseudo-random payload path; this remains a documented deviation from real-payload replication. The D1 roots/epoch are still a best-supported reconstruction rather than author-confirmed provenance.

Next: inspect `fsl_osl.csv` in the UB probe output directory for its exact row count, fields and finite centroid/1-NN values; do not infer missing metrics from the progress log. Where possible, also determine the actual epoch count from the generated training artifacts/logs before scheduling the full 30-repeat, X=1…23 grid. Preserve CPU resource limits and continue to separate technical probes from the original protocol. Other original experiments and all MLS permutation-only experiments remain pending.


## Exp 1 FSL upper-bound CPU probe — CSV validation — 2026-12-15

The user independently inspected `$HOME/data/modelxray/exp1_fsl_ub_cpu_probe/fsl_osl.csv`. The CSV contains exactly one row with columns `repeat, X_hat, X, centroid, nn`: repeat 0, `X_hat=1`, `X=1`, centroid accuracy **0.500000**, and 1-NN accuracy **0.500000**. Assertions for required columns, one row, X=1 and finite centroid/1-NN values passed.

These metrics belong only to the technical UB-mode feasibility probe (one repeat, one X, CPU, payload unset and therefore upstream uniform pseudo-random default). They are not paper-reproduction metrics and do not establish detector quality. Combined with the preceding runner log: exit 0, wall time 3:36.33, peak RSS 2,150,288 KiB, no swap. The console progress line 19/19 is a step counter; it does not independently establish the number of training epochs. Actual epoch count remains unverified.

Next planning gate: estimate and measure CPU cost across additional X values/repeats before launching the full 30-repeat, X=1…23 FSL grid. Keep payload and D1 provenance deviations explicit. Full Exp 1, remaining Model X-Ray experiments and MLS permutation-only experiments remain pending.


## Exp 1 FSL upper-bound CPU run — X-range CLI correction — 2026-12-15

The user invoked the pinned runner with `--x-range 23`, one repeat, UB mode and FSL only. The command completed with exit 0, and the sole progress line was `[exp1 FSL] repeat=0 x=23`. Resource record: wall 3:34.70, user CPU 417.15 s, CPU utilization 195%, peak RSS 2,249,208 KiB, no swap. This must be classified as a **single-X=23 feasibility probe**, not a sweep over X=1…23.

Inspection of the pinned runner at commit `a880e332f556fc71faf8d3753931005d5d019339` shows argparse declares `--x-range` with `type=int, nargs="+"`. Thus `--x-range 23` produces the one-element list `[23]`. The runner's default, `X_RANGE=list(range(1,24))`, is the full 1…23 range. To request all severities explicitly, pass 23 integers (e.g. `--x-range $(seq 1 23)`) or omit `--x-range` and use the pinned default. The previous assistant instruction incorrectly described `--x-range 23` as a maximum/end point; this has been corrected.

The new output directory is `$HOME/data/modelxray/exp1_fsl_ub_cpu_x1-23_single_repeat`; its CSV has not yet been inspected, so no metrics are recorded for this X=23 run. Payload remains unset, invoking the upstream uniform pseudo-random default. This is a technical probe, not the full original Exp 1 reproduction. Next: inspect the CSV and then, if proceeding with a real sweep, invoke a fresh output directory with the actual 23-value list or default X_RANGE.


## Exp 1 FSL upper-bound CPU sweep — memory exhaustion at X=23 — 2026-12-15

The user ran the pinned upstream FSL/OSL Exp 1 runner in UB mode with one repeat, omitting `--x-range` so the runner's default X range 1…23 was used. The output directory is `$HOME/data/modelxray/exp1_fsl_ub_cpu_x1-23_single_repeat_correct`. The console excerpt shows that repeat 0, X=23 failed with TensorFlow `ResourceExhaustedError`: allocator could not allocate a float tensor of shape [6400,4096] on CPU. BFC allocator reported 7.59 GiB in-use, 8,172,785,664-byte pool limit, zero available bytes and zero largest free block. Process peak RSS was 7,322,904 KiB; no swap. Wall time was 1:09:20, user CPU 8,011.07 s, exit status 0.

Important: the exit status 0 and final “All requested methods complete” do **not** mean every X succeeded. The pinned runner's FSL loop catches exceptions per X, prints `FAILED`, continues, and writes the CSV from whatever rows did succeed. The provided terminal excerpt establishes a failure at X=23, but does not show which earlier X values succeeded or their metrics; inspect `fsl_osl.csv` before recording row-level outcomes. Do not mark the 1…23 sweep as completed.

This is strong evidence that the full CPU sweep is at/over the machine's memory ceiling at X=23. Do not simply rerun the same 23-value sweep or scale to 30 repeats on this host. Next: read the generated CSV, compare its X list against 1…23, and record any missing X values. Then evaluate a controlled memory strategy or narrower reproducibility scope; do not alter model architecture/batch sizes or other upstream defaults silently. Dataset remains the best-supported D1 reconstruction, not author-confirmed provenance; payload unset invokes the uniform pseudo-random default. Full original Exp 1 and subsequent Model X-Ray experiments remain pending, and MLS permutation-only experiments remain deferred.


## Exp 1 FSL UB CPU partial sweep — CSV audited — 2026-12-15

The user validated the CSV produced by the one-repeat, default-X-range run in `$HOME/data/modelxray/exp1_fsl_ub_cpu_x1-23_single_repeat_correct/fsl_osl.csv`. The CSV contains exactly 18 rows, all for repeat 0 and X=1…18, with unique X values and finite centroid/1-NN values. Missing values are X=19…23. Validation passed for schema, finite metrics, duplicate keys and X subset; full sweep assertion is false.

Observed pilot metrics (not paper-reproduction metrics):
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

The previous TensorFlow log records `ResourceExhaustedError` at X=23 in this continuous process, allocating a CPU float tensor [6400,4096]; BFC pool was fully exhausted at 7.59 GiB used. Process peak RSS 7,322,904 KiB, no swap, wall 1:09:20, process exit 0 despite per-X failure handling. The CSV audit now establishes that X=1…18 did succeed and X=19…23 did not produce rows. These one-repeat, pseudo-random-payload results cluster around 0.5 and should be treated as technical pilot observations only, not detector performance conclusions.

Source inspection of the pinned runner shows train/test indices are sampled once per repeat before iterating over X, from `np.random.default_rng(seed)`. Running each missing X in a fresh invocation with `--n-repeats 1 --seed 0 --x-range X` re-creates the same repeat-0 train/test index split; however, a fresh TensorFlow process may have a different random initialization stream than the original continuous process. This difference should be documented for the missing-X completion. One isolated X=23 run already completed in a fresh process in ~3:34 with ~2.15 GiB peak RSS, in contrast to the continuous sweep's late OOM, which is consistent with memory retention/allocator pressure across repeated Keras fits.

Next: complete only the missing severities X=19…23 in separate fresh processes (one X per process), validate each one-row CSV, and keep each output separate. Do not rerun X=1…18 or claim full original Exp 1: this remains one repeat only, payload is unset (upstream pseudo-random default), D1 population is a best-supported reconstruction, and all other original experiments are pending. Avoid scaling to 30 repeats until the per-process memory and runtime strategy is validated.


## Exp 1 FSL UB CPU — isolated completion for X=19…23 — 2026-12-15

The user ran the missing values X=19,20,21,22 in four separate fresh Python processes, with `--n-repeats 1 --x-range X --mode ub --imsize 100 --seed 0`; each one-row CSV passed validation. The earlier isolated X=23 run was rechecked in the same terminal session and also passed a one-row/finite-value validation. Combined with the validated X=1…18 rows from the continuous run, there is now one recorded metric row for every X=1…23 at repeat 0.

Additional isolated-run outputs:
| X | Centroid accuracy | 1-NN accuracy | Process | Wall time | Peak RSS (KiB) |
|---:|---:|---:|---|---:|---:|
| 19 | 0.496667 | 0.495000 | separate process | 3:33.87 | 2,245,304 |
| 20 | 0.498333 | 0.498333 | separate process | 3:28.38 | 2,248,600 |
| 21 | 0.498333 | 0.481667 | separate process | 3:39.72 | 2,248,628 |
| 22 | 0.485000 | 0.535000 | separate process | 3:41.55 | 2,182,792 |
| 23 | 0.716667 | 0.580000 | earlier separate process | 3:34.70 | 2,249,208 |

X=19…22 resource records: no swap, process exit 0. X=23 isolated run: no swap, exit 0. Output files are stored locally under `$HOME/data/modelxray/exp1_fsl_ub_cpu_missing_x19-22/X19` through `X22`, while X=23 is in `$HOME/data/modelxray/exp1_fsl_ub_cpu_x1-23_single_repeat/fsl_osl.csv`.

### Reproducibility caveat for the assembled single-repeat curve

This is **complete X coverage for one repeat assembled from separate runs**, not a single uninterrupted upstream run. The split-selection logic in pinned `run_exp1_scz_oml.py` uses `np.random.default_rng(seed)` locally; running each isolated X with seed 0 re-creates the same six train-row and held-out row indices. However, source inspection confirms the runner does not set TensorFlow's random seed (the `tf.random.set_seed` line in `model_xray/models/siamese.py` is commented out). Also, the random payload path is unseeded: `img_pp_xlsb_attack` creates an `EmbedPayloadConfig` without `embed_payload_rng_seed`, and `MalBytes.get_bytes` then uses `np.random.default_rng()` with no seed. Consequently, model initialization and random pseudo-payload realizations are not guaranteed identical across runs. In the original continuous X loop, each attack invocation also uses the random-payload default, so payload realizations vary across X there too; nevertheless, separate process restarts alter the TensorFlow random stream and the resulting curve is not bitwise reproducible against one uninterrupted run.

Therefore classify the result as **one-repeat, all-X pilot coverage with per-X process restarts**, using the same NumPy-selected row split and protocol settings, but not as a full paper reproduction. The metrics are descriptive only; no multi-repeat estimate or confidence interval is available. The strikingly higher X=23 centroid (0.716667) should be preserved as observed, not selectively discarded; it is one stochastic single-repeat measurement and merits later remeasurement across repeats.

The earlier uninterrupted sweep remains recorded as an OOM at X=23 after producing rows X=1…18; its exit 0 was misleading because the runner catches per-X exceptions. Isolated processes successfully completed the missing X values at peak RSS about 2.1 GiB each, indicating process restart avoids the cross-X TensorFlow memory accumulation observed in the long run. Do not launch the 30-repeat × 23-X protocol on the current machine without a controlled memory/runtime plan.

Next: archive/aggregate all 23 CSV rows into one project-side pilot artifact with source paths/hashes where feasible, then plan the original 30-repeat replication and its resource budget. The D1 roots/epoch remain a best-supported reconstruction, and unset payload remains the pseudo-random default. Other original experiments remain pending; MLS permutation-only research remains deferred until the original track is completed.


## Exp 1 FSL UB CPU — three-repeat stress test at X=23 — 2026-12-15

The user ran the pinned upstream FSL/OSL Exp 1 runner with `--methods fsl --n-repeats 3 --x-range 23 --mode ub --imsize 100 --seed 0`, forcing CPU and leaving the payload unset. All three repeats completed, the runner wrote `$HOME/data/modelxray/exp1_fsl_ub_cpu_x23_3repeats/fsl_osl.csv`, and the user's independent CSV assertions passed (exactly three rows, repeat IDs 0/1/2, X=23 for every row, finite centroid and 1-NN metrics).

Observed metrics:
| Repeat | X | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|---:|
| 0 | 23 | 0.668333 | 0.711667 |
| 1 | 23 | 0.508333 | 0.613333 |
| 2 | 23 | 0.490000 | 0.538333 |

Resources: wall time 11:08.87; user CPU 1,310.15 s; system CPU 9.21 s; CPU utilization 197%; peak RSS 3,135,060 KiB; no swap; process exit 0. The mode UB is configured for up to 100 epochs with a threshold callback, but this log does not report the actual epoch count, so do not claim that every repeat ran all 100 epochs.

This confirms that **three consecutive repeats for a single severity X=23 complete in one fresh process without OOM** on the current CPU host. It does not show that the full 30-repeat × 23-severity grid will complete in one process or be feasible within the same resource envelope. Keep per-X process isolation as a candidate execution strategy. The previous all-X one-repeat process exhausted TensorFlow's CPU allocator late in the X loop, while one-X isolated runs and this three-repeat X=23 process succeed, consistent with cross-X allocator accumulation.

The results vary across repeats and should remain descriptive. The earlier isolated one-repeat X=23 result was centroid 0.716667 / 1-NN 0.580000; the repeat-0 result in this 3-repeat process is 0.668333 / 0.711667. The pinned source does not fix TensorFlow RNG (the tf.random.set_seed line is commented out), and the pseudo-random payload RNG is unseeded; these runs are not bitwise deterministic. Payload remains the upstream uniform pseudo-random default, not a real payload. D1 remains a best-supported reconstruction, not author-confirmed exact provenance.

Next: validate/aggregate the 23 one-repeat CSV files into one local pilot artifact (the previous consolidation command has not yet been evidenced as run), then plan a controlled, per-X 30-repeat strategy. Before running 30 repeats, perform a longer per-X memory stability check (e.g. 5 repeats at a high X) and record actual epoch counts if accessible. Do not start the full 30×23 workload blindly. Full original Exp 1, E0-B MaleficNet, baselines and Exp 2/2.5 remain pending; MLS permutation-only experiments remain deferred until WP1 is completed.


## Repeat-0 Exp 1 FSL UB pilot consolidation utility — 2026-12-15

Added `scripts/diagnostics/consolidate_exp1_fsl_pilot.py`. The utility reads the known local source CSVs for X=1…18, isolated X=19…22, and isolated X=23; validates repeat=0, X_hat=X, finite centroid/1-NN metrics, exact expected X coverage and uniqueness; then writes a consolidated CSV and JSON manifest containing source file SHA256 hashes, paths, protocol metadata, upstream commit and stochastic/provenance caveats. Default output is `$HOME/data/modelxray/exp1_fsl_ub_repeat0_allx/`. Existing outputs are protected unless `--force` is supplied. The utility has been committed but has not yet been run by the user; no consolidated output hash is claimed.

Next: pull the commit, run `python -m py_compile scripts/diagnostics/consolidate_exp1_fsl_pilot.py`, execute the utility and share its PASS lines/output hashes. Then proceed to a 5-repeat X=23 memory-stability test in a fresh process. Do not start the full 30×23 workload yet.


## Exp 1 FSL UB X=23 — five-repeat memory-stability test — 2026-12-15

The user ran five consecutive repeats at X=23 in UB mode on CPU (one fresh process), pinned upstream commit `a880e332f556fc71faf8d3753931005d5d019339`, seed 0, image size 100, payload unset. All five repeat progress blocks completed and the CSV passed validation for exactly five rows, repeat IDs 0–4, X=23 and finite centroid/1-NN metrics.

Observed CSV:
| Repeat | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|
| 0 | 0.670000 | 0.748333 |
| 1 | 0.501667 | 0.678333 |
| 2 | 0.511667 | 0.681667 |
| 3 | 0.511667 | 0.621667 |
| 4 | 0.566667 | 0.735000 |

Resources: wall time 18:52.65; user CPU 2,220.08 s; system CPU 14.99 s; CPU utilization 197%; peak RSS 3,802,184 KiB (~3.63 GiB); no swap; exit 0. TensorFlow emitted a retracing warning during repeat 3/4; it was non-fatal and all repeats produced valid rows. The UB callback allows up to 100 epochs and stops on a loss threshold, but this log does not reveal the actual epochs per repeat. Do not equate the 19/19 line with the number of epochs.

This supports feasibility of 5 repeats at a single severity X=23 within current CPU memory. It does not validate the full 30-repeat × 23-severity workload, nor prove the same memory envelope for other X. Metrics remain stochastic single-X pilot observations; TensorFlow initialization and random pseudo-payload RNG are unseeded in pinned code. Payload is not a real payload, and D1 is a best-supported reconstruction rather than author-confirmed provenance.

### Consolidation command status

The user's attempt to run `consolidate_exp1_fsl_pilot.py` stopped with `Output già esistente` for the default output path. The helper correctly refuses to overwrite an existing CSV/manifest without `--force`. This response does not show whether the existing files are valid or were fully generated; therefore no consolidated CSV SHA256 is yet claimed. Next, rerun the helper to a new, unused output directory (e.g. `$HOME/data/modelxray/exp1_fsl_ub_repeat0_allx_verified`) and verify the resulting manifest/CSV.

Next execution gate: use a 10-repeat X=23 run only if the user agrees to the added CPU time; otherwise the 5-repeat stress test is enough to justify planning a per-X 30-repeat schedule with process isolation. Before launching the full grid, estimate total wall time using observed per-repeat performance and preserve exact original hyperparameters. Full Exp 1 and E0-B/C/Exp2/2.5 remain pending; MLS permutation-only experiments remain deferred.


## WP1 scope reassessment — 18 dicembre 2026

**SUPERSEDES the selective-reference closure note below/previously recorded.** Dopo aver riletto il piano sperimentale approvato, WP1 resta aperto: il criterio originale richiede E0-A X-LSB→X-LSB, E0-B X-LSB→MaleficNet ed E0-C confronto con le baseline del paper. Il run 690-righe è una prova tecnica sul runner corrente, ma metriche e payload non sono direttamente comparabili con gli artefatti storici.

Il successo non richiede uguaglianza al decimale: richiede un recupero qualitativo dei risultati e del vantaggio rispetto alle baseline, con indagine delle discrepanze grandi. Fino al completamento di questo go/no-go non si avvia WP2. Per il piano aggiornato, vedere `docs/wp1-scope-reassessment-2026-12-18.md`.

## Nota storica — chiusura selettiva superata

Il tentativo di chiudere WP1 come riferimento selettivo è stato revocato il 18 dicembre 2026 dopo il confronto con il piano sperimentale originale. Lo stato corrente e il go/no-go sono documentati in `docs/wp1-scope-reassessment-2026-12-18.md`: WP1 è IN CORSO; WP2 è bloccato. Questa nota impedisce di interpretare la precedente decisione come stato operativo.


## E0 protocol audit — class-specific FSL, MaleficNet and baselines (2026-12-18)

Audit completo: `docs/wp1-e0-protocol-audit-2026-12-18.md`.

- Il run Exp1 FSL 690-righe è completo per il runner corrente ma non class-specific. I modelli non sono salvati, quindi a0/ai non sono ricostruibili dai soli score aggregati.
- L'API FSL pinned consente tre valutazioni sullo stesso detector: benign-only, attacked-only e combined. Il runner project-side aggiunto usa un training per (repeat,X) e controlla che balanced accuracy = (a0+ai)/2.
- Pilot minimo: un repeat su X=1…23, 23 training e 46 righe class-specific. La guida pinned indica un repeat per i rerun end-to-end di Exp1; questo resta un pilot, non una stima finale della varianza.
- E0-B usa D2 Famous Small CNN per training, D2 Small CNN per il Weighted Metric ID e D4 MaleficNet GF50 per OOD; non usa D1.
- E0-C: Exp1 B1/B3-B7; B2 non è cablata nel runner Exp1; Exp2 B3/B4-B7; Exp2.5 ha solo FSL. Il mismatch D1 N=4693 vs 4000+1000 richiede budget esplicito.
- Prima del training eseguire inventory read-only con `scripts/diagnostics/audit_e0_local_artifacts.py`. Non scaricare né eseguire campioni malware sconosciuti.


## Update — journal full-text cross-check for D1 payload and SCZ count (2026-12-18)

The full JISA 2026 article §4.4.1 confirms the SCZ/STL10 payload fingerprint previously visible in the 2024 preprint: SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, identifier `m_6054_f`. This supersedes earlier notes that journal equivalence was unconfirmed. The local filename search for the fingerprint returned no match; it did not hash arbitrary local file contents. No malware was downloaded or executed.

The same article §4.4.1 says the SCZ benign pool has approximately 50,000 models. The pinned upstream `REPRODUCING.md` describes approximately 5,000, matching the locally assembled candidate `weights.npy` shape `(4693, 2864)`. This is an unresolved journal-text vs public-reproduction-artifact population discrepancy. Do not silently label the local candidate an exact journal reproduction; seek author clarification or authoritative supplementary provenance. E0-A payload and population gates remain open, WP2 remains blocked.


## Rettifica versioni preprint/journal e pilot diagnostico — 18 dicembre 2026

La sezione precedente che attribuiva con certezza a §4.4.1 del journal 2026 il fingerprint e n≈50.000 è superseduta: la fonte direttamente verificata è arXiv v1; l'equivalenza con il journal resta non verificata dall'accesso publisher disponibile. Vedere `docs/wp1-journal-preprint-version-reconciliation-2026-12-18.md`.

È stato pianificato un pilot classwise diagnostico di tre training su X=1,22,23 con il payload E1 A sintetico-inerte. Non è stato lanciato. Protocollo completo in `docs/e0a-classwise-diagnostic-pilot-protocol-2026-12-18.md`. Il risultato non potrà essere presentato come replica fedele.
