# WP1 — audit della riproducibilità pubblica di Model X-Ray

Data: 19 dicembre 2026  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`  
GHRP companion source inspected at: `ModelZoos/ModelZooDataset@efccaf3fc2e15dc55788f132d2341861be13312e`

## Sintesi

Model X-Ray dispone effettivamente di un artefatto pubblico di riproducibilità: il README e `REPRODUCING.md` descrivono sia il percorso plot-only basato sui CSV inclusi sia un percorso end-to-end con script per rigenerare i dataset e rilanciare gli esperimenti. Non è corretto dire che gli autori non abbiano pubblicato una procedura di riproduzione.

L'audit mostra però alcune discontinuità tra le istruzioni pubbliche, gli input dati effettivamente richiesti dal codice e la provenienza dei CSV storici. Queste discontinuità sono rilevanti per interpretare il fallimento del nostro E0-A: il nostro run da 690 repliche non è ancora una replica controllata del risultato pubblicato, e il motivo non è riducibile soltanto al payload.

## 1. Plot-only e end-to-end sono due livelli distinti

Il README upstream propone:
- plot-only: `python scripts/plots/plot_all.py`, che rigenera le figure dai CSV inclusi in `results/`;
- end-to-end: scaricare/fornire i model zoos, creare i dataset e lanciare i runner sperimentali.

Quindi il plot-only riproduce le figure usando risultati già presenti, ma non costituisce da solo una rigenerazione indipendente del training e dei risultati numerici.

Fonti:
- `README.md`, `REPRODUCING.md` e `SETUP.md` nel commit pinned di Model X-Ray.

## 2. Discontinuità concreta tra download GHRP e builder D1

Nel commit pinned di Model X-Ray:

- `scripts/data_creation/download_zoos.sh` scarica tre archivi STL10 (`stl_small_hyp_fix.zip`, `stl_small_hyp_rand.zip`, `stl_small_seed.zip`) dal record Zenodo indicato nello script.
- La pagina Zenodo del record STL10 raw descrive questi file come archivi dei checkpoint grezzi e dichiara che i dataset preprocessati sono ospitati separatamente.
- Il README del progetto GHRP/ModelZooDataset distingue anch'esso gli archivi raw dai file PyTorch preprocessati `.pt`; per STL10 elenca una risorsa separata per il dataset preprocessato (DOI 10.5281/zenodo.6634138).
- Il builder Model X-Ray `scripts/data_creation/01_create_scz_stl10.py` chiama `compile_mz_weights("stl10")`.
- `model_xray/data/ghrp_zoos.py::compile_mz_weights` cerca direttamente `$MODELXRAY_GHRP_DIR/stl10/dataset.pt` e legge gli oggetti `trainset`, `testset` e `valset`. Non contiene un parser per ricostruire quel file dai tre archivi raw scaricati dallo script.

Nelle istruzioni end-to-end pubbliche non è esplicitato un passaggio che scarichi e collochi il preprocessed `.pt` richiesto dal builder. Sulla base delle descrizioni delle fonti GHRP e del codice pinned, la sequenza di download/build documentata appare quindi incompleta o almeno ambigua per D1. Non è corretto assumere che gli archivi raw scaricati da `download_zoos.sh` siano equivalenti al singolo `stl10/dataset.pt` atteso dal builder.

Questa è una spiegazione concreta del perché il nostro lavoro abbia richiesto una ricostruzione candidata invece di limitarsi a eseguire il builder ufficiale su un dataset inequivocabilmente identificato.

Fonti:
- Model X-Ray `download_zoos.sh`, `01_create_scz_stl10.py`, `model_xray/data/ghrp_zoos.py`.
- Zenodo STL10 raw: https://zenodo.org/records/6631784
- ModelZooDataset README: https://github.com/ModelZoos/ModelZooDataset (STL10 raw e preprocessato sono elencati separatamente).

## 3. Le cache storiche hanno una provenienza legacy non completamente eseguibile dal solo checkout pubblico

È stato ispezionato il commit upstream `13da7836f8e1df8a8c9cb24cbb37c9e80dddaa31` del 11 maggio 2026. Il messaggio del commit spiega che sono stati rimossi dai documenti pubblici riferimenti a un repository companion privato chiamato `IngestModelZoo`, inclusi i riferimenti a:
- una vecchia implementazione FSL `siamese_repeated_train.py`;
- vecchi runner MalConv e threshold baseline;
- vecchi script di timing.

Il diff del commit mostra che la documentazione descriveva i CSV paper-cached come convertiti una tantum dallo schema storico `IngestModelZoo`; la conversione è visibile in `scripts/data_creation/convert_cached_csvs.py`. Il converter mappa le vecchie colonne FSL (`run num`, `model_lsb`, `lsb`, `test_acc_centroid`, `test_acc_nn`) nello schema pubblico attuale.

Questo non dimostra che i risultati storici siano errati. Significa però che il lineage dei CSV cached passa attraverso un'implementazione legacy non inclusa come tale nel checkout pubblico. Il codice pubblico attuale fornisce un runner end-to-end, ma non è dimostrato dal solo converter che il runner pubblico produca esattamente i CSV storici o che abbia condizioni identiche all'implementazione legacy.

Link utili:
- Commit upstream che rimuove i riferimenti legacy: https://github.com/danigil/ModelXRay/commit/13da7836f8e1df8a8c9cb24cbb37c9e80dddaa31
- Converter pubblico: https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/data_creation/convert_cached_csvs.py
- Runner FSL pubblico: https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/experiments/run_exp1_scz_oml.py

## 4. Differenze tra preprint 2024 e artefatto journal 2026

Il preprint arXiv v1 descrive per SCZ circa 50.000 modelli e riporta il fingerprint MalwareBazaar `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`; descrive inoltre tre modelli benigni e tre malevoli usati per il training, con il resto del model zoo usato per test.

L'attuale documentazione del repository/artefatto journal descrive D1 come circa 5.000 modelli. La landing page journal 2026 dichiara che i model zoo benigni provengono da fonti pubbliche e che le varianti attaccate vengono rigenerate dal framework, ma la pagina accessibile non specifica il fingerprint SCZ o il conteggio dettagliato della sottosezione.

Questi riferimenti vanno mantenuti distinti: non si può trasferire automaticamente ogni dettaglio del preprint 2024 alla versione journal 2026 né assumere che un D1 da circa 4.7k sia equivalente al D1 da circa 50k del preprint.

Fonti:
- Preprint: https://arxiv.org/html/2409.19310v1 (IV-C1).
- Journal: https://www.sciencedirect.com/science/article/pii/S221421262600147X (Data availability).
- Model X-Ray README / REPRODUCING.md al commit pinned.

## 5. Implicazioni per il nostro E0-A

I risultati già ottenuti restano validi per le condizioni effettivamente documentate, ma non passano il gate di replica:

- 690-run: D1 candidato da 4.693 righe, payload pseudo-casuale per `MODELXRAY_PAYLOAD_FILE` unset, split e inizializzazioni del nostro run. Non paper-equivalente.
- Fixed-payload diagnostic X=1/X=8: payload sintetico inerte, un repeat e un solo split. Diagnostico di pipeline, non replica.
- MalwareBazaar GET_INFO: hash del preprint risolto a un record metadati; non sono stati ottenuti i byte del campione.
- La popolazione D1 che il runner ufficiale dovrebbe leggere non è stata riconciliata con un artefatto preprocessed ufficiale identificato e con la selezione del preprint/journal.

### Decisione

1. Riconoscere che un pacchetto di riproducibilità esiste; non descrivere il progetto come privo di istruzioni.
2. Considerare la procedura D1 pubblica incompleta/ambigua finché non è identificato il preciso preprocessed artifact richiesto da `compile_mz_weights` e il mapping delle popolazioni usate.
3. Non lanciare altri sweep di training finché non è risolta la provenienza D1 e non è stata definita la versione del paper da replicare.
4. Tenere WP1 **OPEN / IN PROGRESS**, E0-A **NOT PASSED** e WP2 **BLOCKED**.

Nessun malware è stato scaricato, aperto o eseguito. Nessun nuovo training è stato lanciato per questo audit.

## Local D1 `.pt` inventory received — 19 December 2026

The project user checked the local GHRP workspace and reported four PyTorch dataset files:

| Local path relative to `$HOME/data/modelxray/ghrp_zoos` | Size |
|---|---:|
| `tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt` | 122,409,051 bytes |
| `tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt` | 122,409,051 bytes |
| `tune_zoo_stl_small_uniform/dataset.pt` | 122,409,879 bytes |
| `stl10/dataset.pt` | 140,732,850 bytes |

The project audit previously identified `stl10/dataset.pt` as the **candidate merged D1 reconstruction** based on the `hyp_fix` and `hyp_rand` roots; it is not yet demonstrated to be byte-identical to the separately published GHRP preprocessed STL10 artifact (Zenodo record 6634138). The three root-specific files are already available locally, so there is no reason to re-download the large raw archives merely to inspect the local sources.

### Narrow next check

Compare only the file names, sizes and checksums advertised by Zenodo record 6634138 with the local three root-specific `.pt` files and the merged candidate. Do not deserialize or rebuild these files until the public artifact identity is established. This check is metadata-only and should produce a short output.

### Updated interpretation

The local workspace does contain the expected family of GHRP preprocessed `.pt` files. The open question is no longer whether any `.pt` exists; it is **which published preprocessed record/version the four files correspond to, and whether the combined `stl10/dataset.pt` is the canonical population required by the intended Model X-Ray paper version**.

WP1 remains **OPEN / IN PROGRESS**; E0-A **NOT PASSED**; WP2 **BLOCKED**.

## Exact local-vs-Zenodo preprocessed file comparison — 19 December 2026

The user queried Zenodo record 6634138 through its public API and compared the listed preprocessed assets with local MD5 hashes. The remote record title is **Model Zoo: A Dataset of Diverse Populations of Neural Network Models - STL10 - Preprocessed Datasets**.

Relevant official remote files:

| Official Zenodo file | Size (bytes) | Zenodo MD5 |
|---|---:|---|
| `dataset_stl_small_seed.pt` | 1,555,241,577 | `afd64c690e8888a10d31dfed4eadda78` |
| `dataset_stl_small_hyp_fix.pt` | 3,535,202,681 | `af9a4803bda3e88b2bec2bbfa1353240` |
| `dataset_stl_small_hyp_rand.pt` | 3,548,233,321 | `c2bd869abc6a3276ba95d4ade44b5809` |

The official record also contains corresponding large-CNN datasets, which are not the D1 small-CNN inputs.

Local files reported by the user:

| Local file | Size (bytes) | Local MD5 |
|---|---:|---|
| `tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt` | 122,409,051 | `2e6287bd0dc3918f4ad774237ad88957` |
| `tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt` | 122,409,051 | `f326bb2beb163ee4b369c06568f16ec9` |
| `tune_zoo_stl_small_uniform/dataset.pt` | 122,409,879 | `ab54d30ad596044afd6fe1f8156de410` |
| `stl10/dataset.pt` | 140,732,850 | `e229ce62ea48a0a7e3f9384285608e89` |

### Result

None of the four local files is byte-identical to any of the three official small-CNN preprocessed files (sizes and MD5 values differ). The local `stl10/dataset.pt` is therefore not the official Zenodo `dataset_stl_small_*.pt` artifact under a renamed filename. It remains a locally built candidate dataset.

This does **not** by itself prove that the local weights are incorrect: a derived, filtered, re-serialized, or merged dataset can have a different file hash. It does mean that exact artifact identity has not been established, and the transformations from the official per-zoo datasets to the local combined/epoch-filtered population must be documented and checked before E0-A can be considered paper-faithful.

### Practical consequence

Do not download all multi-gigabyte official files blindly. First establish from the pinned GHRP loader/builder and paper version exactly which small-CNN populations (seed, hyperparameter-fixed, hyperparameter-random) belong in D1, whether the epoch selection is the final checkpoint only or all saved epochs, and how the official train/test/validation splits are expected to be combined. Then retrieve only the required official assets and verify their provenance before compiling `weights.npy`.

WP1 remains **OPEN / IN PROGRESS**; E0-A **NOT PASSED**; WP2 **BLOCKED**.

## Interpretation refinement — non-identical Zenodo hashes do not by themselves invalidate the local candidate

The MD5 and byte-size comparison above establishes only that the local files are not byte-for-byte copies of the three separately published Zenodo `.pt` files. It does **not** establish that the local candidate contains incorrect model weights. The local artifact has a different construction: it merges two roots and retains the epoch-50 checkpoint population; the official preprocessed files are named and distributed separately by source zoo. A merged/filtered/re-serialized derivative is expected to have a different hash.

The upstream GHRP repository's public `code/load_dataset.ipynb` clarifies the data model:
- A preprocessed dataset is a dictionary with `trainset`, `valset`, and `testset`.
- The notebook shows creating this dictionary from one raw zoo root with `ModelDatasetBase`.
- `ModelDatasetBase` supports a list of roots, selects an `epoch_lst`, shuffles model directories with Python's seed 42, then applies the requested 70/15/15 split.
- The notebook's usage example sets `epoch_lst = [5, 15, 50]` (and comments that all epochs 0–50 can also be selected). This is an example, not proof of the precise epoch list used to generate each Zenodo `.pt` file.
- The Model X-Ray loader simply concatenates `trainset`, `testset`, and `valset` weights from one dictionary. It does not merge the three separate GHRP per-zoo Zenodo files itself.

This helps explain the public packaging gap: the D1 preprocessed Zenodo files are split by source zoo (`seed`, `hyp_fix`, `hyp_rand`), while the current Model X-Ray loader expects one file at `stl10/dataset.pt`. The current public code does not document the exact merge/epoch-selection operation that creates that one-file D1 input.

## Version/count reconciliation: candidate explanation, not yet proven

The current journal-era Model X-Ray README/reproduction guide describes D1 SCZ as approximately 5,000 models. The 2024 arXiv preprint's SCZ subsection says approximately 50,000 models. The project user's local raw-zoo audit separately found a seed zoo with 1,000 trial directories and 51 epoch snapshots per trial (51,000 snapshots). This is a plausible clue that the 50k/5k difference may reflect different counting units or experiment versions (e.g. epoch snapshots versus one selected final checkpoint per trial), but it does not prove which exact population was used in either paper version.

The local candidate has:
- 5,120 source trial directories from `hyp_fix + hyp_rand`;
- epoch-50 selection only;
- 4,693 retained checkpoint rows after filtering;
- `weights.npy` shape `(4693, 2864)`.

That count is compatible in scale with the current journal-era repo's "≈5000" description, but compatibility of scale is not confirmation of exact source population or split. The preprint's MalwareBazaar hash and approximately 50k description must remain associated with the preprint unless journal-specific evidence confirms both details.

### Revised project decision

- Do **not** call the local 4,693-row D1 wrong solely because its MD5 differs from the per-zoo Zenodo `.pt` files.
- Keep it labelled **candidate journal-era D1 reconstruction**, not exact-author-confirmed.
- The next high-value action is to compare the documented GHRP generation parameters (source roots, selected epochs, directory ordering, split and filtering) with the actual candidate manifest and the journal-era D1 protocol. Do not fetch the multi-gigabyte preprocessed files until it is clear which exact file/epoch population is required.
- WP1 remains **OPEN / IN PROGRESS**; E0-A **NOT PASSED**; WP2 **BLOCKED**.

## Parameter-by-parameter comparison: local journal-era D1 candidate vs GHRP loader

The local D1 manifest already recorded in the project was compared with the public GHRP `ModelDatasetBase` implementation and `code/load_dataset.ipynb` at commit `efccaf3fc2e15dc55788f132d2341861be13312e`.

| Parameter | Local candidate | Public GHRP loader/example | Assessment |
|---|---|---|---|
| Source roots | `hyp_fix` + `hyp_rand` | `ModelDatasetBase` accepts a list of roots; notebook example shows one root | Compatible if the two intended journal-era roots are supplied in this order |
| Directory order | filesystem enumeration, unsorted | `Path.iterdir()`, unsorted | Consistent |
| Shuffle | Python seed 42 | `random.seed(42)`; `random.shuffle(path_list)` | Equivalent when given the same concatenated path list |
| Split | 70/15/15 globally before epoch filtering | 70/15/15 on path list before checkpoint loading/filtering | Consistent for the same combined root list |
| Layer selection | `[(0,conv2d),(3,conv2d),(6,conv2d),(9,fc),(11,fc)]` | Same small-zoo layer list | Match |
| Bias | included | `use_bias=True` | Match |
| Weight threshold | 5 | `weight_threshold=5` | Match |
| Task/mode | reconstruction / checkpoint | reconstruction / checkpoint | Match |
| Epoch selection | `[50]` only | GHRP notebook's usage example uses `[5,15,50]`; it also documents that the epoch list is configurable | **Unresolved version-specific difference** |

This comparison materially strengthens the local D1 candidate's provenance: the path enumeration, split procedure, selected layers, bias handling, filtering threshold and loading mode align with the upstream GHRP loader. The only explicit configuration difference found in this comparison is the epoch list. The one-epoch `[50]` choice is consistent in scale with the current Model X-Ray README's journal-era D1 description (approximately 5,000 models), and the retained local count is 4,693. However, the accessible journal page does not expose the detailed D1 epoch list, so this is not yet author-confirmed.

## Version pin for the remaining WP1 work

For the primary reproduction gate, use the **September 2026 journal artifact and its matching public Model X-Ray repository** (the pinned `rev` commit `a880e332f556fc71faf8d3753931005d5d019339`). Keep the September 2024 arXiv v1 protocol as a separate historical/preprint reference; do not mix the preprint's approximately 50,000 SCZ count and its explicitly named payload hash into the journal protocol without journal-specific confirmation.

This pin is justified by the current public Model X-Ray README linking DOI `10.1016/j.jisa.2026.104517` and describing D1 as approximately 5,000 models. The local 4,693-row D1 is therefore the best-supported **journal-era candidate** currently available, pending epoch-list confirmation and E0-A resolution.

### Current gate

D1 population provenance is now **substantially narrowed**, not fully certified. The remaining E0-A blockers are:
1. exact journal-version payload identity/bytes (the preprint hash is independently resolved only to MalwareBazaar metadata, not to the journal version's actual binary);
2. unresolved lineage equivalence between the legacy cache and the current public runner;
3. the substantial local-versus-cache performance gap after correcting for metric form.

Do not re-download the multi-gigabyte Zenodo preprocessed files merely to make hashes match. Do not repeat synthetic-payload sweeps. WP1 remains **OPEN / IN PROGRESS**, E0-A **NOT PASSED**, WP2 **BLOCKED**.

## Critical FSL cache-lineage and runner audit — 19 December 2026

A deeper inspection of the upstream repository history and the public `zenml` branch reveals an additional, material reproducibility gap.

### 1. The committed historical result CSVs were imported from a private companion workflow

Upstream commit `6ac47eda351f3da91187e098e618438639874ffb` (4 May 2026, "Step 8: cache paper-figure CSVs under results/") explicitly says that the 13 MB CSV/NPZ result collection was copied from the private `IngestModelZoo` scratchpad into the public `results/` tree. It names the FSL file among those copied artifacts.

Later commit `13da7836f8e1df8a8c9cb24cbb37c9e80dddaa31` (11 May 2026) removes public references to the private companion repo from the documentation. The public converter `scripts/data_creation/convert_cached_csvs.py` maps the older FSL columns (`run num`, `model_lsb`, `lsb`, `test_acc_centroid`, `test_acc_nn`) to the current canonical schema. This converter changes column representation; it does not regenerate the historical model training or prove equivalence with the current runner.

### 2. The public FSL implementation had two substantive bugs, later fixed

Upstream commit `71f9842a2bdd97f8fbda9dbf0e17c99880ed401c` (10 May 2026, "Fix FSL OSL CNN model collapse") documents two bugs discovered while rebuilding/validating the public OSL Siamese implementation:

1. The final Dense embedding kernel used a bias initializer with mean 0.5 instead of the weight initializer with mean 0.0. The commit reports that this made embeddings collapse and left triplet loss at margin 0.5.
2. Training applied an adapted `Normalization` layer, but `get_embeddings` omitted that normalization at test time.

The commit states explicitly that the historical FSL figure CSVs had been generated by an **unknown working pipeline state that could not be recovered**. It reports one verification after both fixes: one training shot at X=16 with a payload noted as `050ef` achieved centroid and 1-NN accuracy 1.0, matching the historical cache at that severity. This is a valuable targeted check, but it does not establish a complete end-to-end rerun across all severities or identify the exact historical pipeline state/payload.

The pinned current public commit `a880e332f556fc71faf8d3753931005d5d019339` is later than this fix and contains the corrected OSL code. The user's 690-run therefore used a version containing the two code fixes; the large discrepancy cannot be attributed simply to running the pre-fix model.

### 3. Current public runner and legacy ZenML path are not the same data/experiment path

The public runner added in commit `58523ad38e8bd52404c1665137fc4b881353c948` (4 May 2026) implements FSL by loading a flat benign `weights.npy`, drawing six support models and up to 300 test hosts, and applying X-LSB plus GF image representation at runtime.

The older `zenml` branch's `scripts/classification/siamese/siamese_repeated_train.py` instead calls `ret_imgs_dataset_preprocessed(mc_name="ghrp_stl10", ..., split=False)`, retrieves named preprocessed image artifacts through `model_xray/zenml/zenml_lookup.py`, and then performs a stratified `train_test_split` with six training samples. The image artifacts are looked up through ZenML's artifact/model registry and their lineage includes the cover dataset, payload, representation and preprocessing configuration. This is a distinct implementation path. Reconstructing the old pipeline may require the original ZenML artifacts or regenerating them from exact lineage/configuration; the current public runner is not a literal replay of those stored artifacts.

These code paths are both available in upstream Git history/branches, but the committed legacy result files alone do not include all raw preprocessed tensors, split indices, and trained model states required to verify bit-for-bit equivalence.

### 4. Author-side D1 compilation recorded as 5,000 × 2,864

Upstream commit `6372cb7606e02c0f964721dfd430b7274d5ef7fe` (4 May 2026, author lab smoke verification) records that `01_create_scz_stl10.py` compiled the author's local GHRP STL10 data into `weights.npy` of shape **(5000, 2864)**. This is direct repository-history evidence for the author-side input size on that verification run. The user's candidate has shape **(4693, 2864)**, hence it differs by 307 rows. The author commit does not disclose the full trial selection, epoch selection, filtering manifest, or a hash for the 5,000-row file; therefore it cannot by itself identify which local data-construction choice explains the difference.

### Implications for E0-A

The FSL reproduction gap now has at least three confirmed, interacting sources of non-equivalence:
- D1 candidate population differs from the author-side recorded 5,000-row compilation (4693 vs 5000);
- historical cached FSL CSVs were imported from a private companion workflow, while the public runner is a later consolidation and has a different data/image generation path;
- the user's 690-run used a random payload branch rather than the preprint's identified binary payload; with this branch each attacked training/test call generated independent random bytes.

The public model bugs are fixed in the pinned commit, so they are not a sufficient explanation for the user's run, but their history documents why the cached FSL numbers cannot simply be treated as ground truth for the current runner.

### Next minimal diagnostic before any new training

Inspect only the already-local GHRP `dataset.pt` objects to report, for each train/validation/test split, the number of records and the epoch values present. Do this for the two source roots (`hyp_fix`, `hyp_rand`) and the merged `stl10` candidate. The aim is to determine whether the 4693-vs-5000 difference is due to source population, selected epoch(s), or checkpoint filtering. Do not start another FSL sweep.

WP1 remains **OPEN / IN PROGRESS**; E0-A **NOT PASSED**; WP2 **BLOCKED**.


## Final local D1 exclusion reconciliation — 19 December 2026

The user completed a targeted audit of all 427 source trial directories not represented in the local 4,693-row candidate. Every excluded directory had an epoch-50 checkpoint file. The audit opened only those excluded checkpoints and called the original GHRP helper functions \`test_checkpoint_for_nan\` and \`test_checkpoint_with_threshold\`, with the candidate's recorded settings: layers [(0,3,6,9,11)], biases included, threshold 5.

Observed outcomes:
- hyp_fix: 1 NaN-only exclusion and 219 over-threshold-only exclusions (220 total);
- hyp_rand: 207 over-threshold-only exclusions (207 total);
- overall: 1 NaN-only, 426 over-threshold-only, no overlap, no load/filter errors, 427 total.

Thus the local candidate count is exactly reconciled:
- 5,120 source trial directories;
- minus 1 NaN checkpoint;
- minus 426 checkpoints with an absolute selected weight/bias greater than 5;
- equals 4,693 retained epoch-50 records.

This demonstrates the internal consistency of the local candidate reconstruction under the recorded GHRP settings. It does **not** establish equivalence to the author-side \`weights.npy\` of shape (5000, 2864) recorded in upstream commit \`6372cb7606e02c0f964721df430b7274d5ef7fe\`. The inputs or selection used for that author-side compilation remain unspecified. The 4,693-vs-5,000 identity gap therefore remains open, but the previous unexplained 427-record discrepancy inside the local 5,120-directory reconstruction is resolved.

Updated decision:
- D1 local build: internally reconciled; retain label **candidate journal-era D1 reconstruction**, not exact-author-confirmed.
- E0-A: **NOT PASSED**.
- WP1: **OPEN / IN PROGRESS**.
- WP2: **BLOCKED**.
- No new training is warranted by this audit alone.


## D1 cache exact identity and project gate decision — 19 December 2026

The local user executed \`verify_d1_weights_cache_identity.py\`. The loader-order vectorization of \`stl10/dataset.pt\` (trainset -> testset -> valset) matches \`weights.npy\` exactly, element-by-element and order-by-order:
- shape \`(4693, 2864)\`, dtype \`float32\`;
- trainset 3286/3286 exact;
- testset 703/703 exact;
- valset 704/704 exact;
- full matrix \`exact_full_matrix_match=True\`;
- weights.npy SHA256 \`21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b\`.

Combined with source path reconciliation and the GHRP filter audit, the local D1 cohort is now **internally reconciled and frozen** as a candidate journal-era cohort of 4,693 models x 2,864 values from hyp_fix + hyp_rand, epoch 50, GHRP threshold 5, selected layers [0,3,6,9,11], biases included. This does not certify identity with the author-side 5,000-row cache.

### Split gate decision

- Exact reproduction of the author-side 5,000-row D1 / historic Model X-Ray FSL result: **NO-GO / not certified**.
- Proceeding with the MLS project's own permutation experiments on the frozen 4,693-model cohort: **GO**, with explicit cohort provenance and no claim of exact Model X-Ray reproduction.

This lets the core permutation-steganography study proceed without conflating a locally reproducible input cohort with an author-confirmed reproduction. The original WP1 reproduction audit remains open as a bounded limitation; new WP2/WP3 work can now use the frozen cohort under this declared protocol.
