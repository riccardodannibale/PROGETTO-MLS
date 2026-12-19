# WP1 / E0 — audit dei protocolli e piano di completamento

Data audit: 18 dicembre 2026  
Stato: **WP1 IN CORSO — E0 GO/NO-GO NON SUPERATO**  
WP2: **BLOCCATO**  
Upstream pinned: \`danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339\`

## 1. Decisione

Il progetto richiede tre condizioni prima di passare alle esperienze permutation-only:

- **E0-A:** X-LSB → X-LSB, test in-distribution su D1/STL10.
- **E0-B:** X-LSB → MaleficNet, test out-of-distribution.
- **E0-C:** confronto con le baseline pertinenti e con i risultati pubblicati.

Il criterio non è la coincidenza numerica al decimale: è recuperare qualitativamente il comportamento e il vantaggio rispetto alle baseline, investigando le discrepanze rilevanti. Fino a un go/no-go ragionevole WP2 non si avvia.

Questo audit legge sorgenti e artefatti versionati. **Non ha lanciato training, scaricato dataset o generato attacchi.**

## 2. E0-A — X-LSB in-distribution

### CSV storico

Il CSV upstream \`results/exp1/fsl_osl.csv\` contiene 1.380 righe con colonne \`repeat, X_hat, X, centroid, nn\`: 30 repeat × 23 training anchor × 2 valutazioni per anchor:
- \`X=0\`: solo test benigno;
- \`X=X_hat\`: solo test attaccato alla severità usata per il training.

Servono entrambe le componenti: \(a_0\) benign-side e \(a_i\) attacked-side. Il Weighted Metric upstream usa \(a_0\) e tutti gli \(a_i\).

### Run già effettuato

Il runner pinned \`scripts/experiments/run_exp1_scz_oml.py\`:
1. seleziona 6 host di training (3 benigni e 3 attaccati);
2. seleziona fino a 300 host di test, riutilizzati per entrambe le classi;
3. addestra un detector per ogni coppia (repeat, X);
4. concatena test benigno e test attaccato e valuta una sola volta;
5. scrive un solo valore aggregato e poi elimina il modello.

Il nostro run 23 × 30 = 690 è quindi **tecnicamente completo per il runner attuale**, ma la balanced accuracy non permette di ricostruire separatamente \(a_0\) e \(a_i\). I modelli non sono stati salvati: le componenti non si possono derivare a posteriori dal CSV.

### Correzione minima

La funzione pinned \`evaluate_model\` chiama \`model.test_all(X_test, y_test)\`. Il medesimo modello conserva i riferimenti di training e può essere valutato separatamente su:
- benign-only, label 0 → \(a_0\);
- attacked-only, label 1 → \(a_i\);
- test concatenato → controllo balanced.

Con classi di uguale cardinalità deve valere:

\[
a_{\mathrm{balanced}} = (a_0+a_i)/2.
\]

Il runner project-side \`scripts/diagnostics/run_exp1_fsl_classwise_pilot.py\` implementa un solo training per (repeat, X) e tre valutazioni, senza modificare upstream. Scrive il CSV con lo schema storico e un file di controlli.

### Pilot minimo

La guida pinned \`REPRODUCING.md\` indica un repeat per i rerun end-to-end di Exp1 (gli artefatti \`_repro.csv\` non sono presenti nel repository pubblico). Il primo pilot sarà quindi **1 repeat × X=1…23**: 23 training e 46 righe class-specific. È un pilot completo della curva, non una stima finale robusta della varianza. Se il trend è promettente si estende a 5 o 10 repeat, non si rilanciano automaticamente 690 training.

Lo split riproduce il runner: NumPy seed 0, 6 host train, fino a 300 host test scelti una volta per repeat e riutilizzati per tutte le severità. L'inizializzazione TensorFlow resta distinta dal seed dello split e va registrata come non fissata.

### Payload

Nei 690 run \`MODELXRAY_PAYLOAD_FILE\` era unset: la funzione pinned seleziona \`PayloadType.RANDOM\` con RNG non seedato. Questo non coincide con la guida di riproduzione, che descrive un payload reale.

Il nuovo runner richiede un file esplicito, oppure un opt-in consapevole al default random. In assenza di un payload originale autorizzato già disponibile, \`create_inert_payload.py\` genera byte sintetici deterministici e non eseguibili. È un **surrogato sperimentale dichiarato**, non il malware del paper. Non scaricare né eseguire campioni sconosciuti.

## 3. E0-B — X-LSB → MaleficNet

### Protocollo pinned

Il runner \`scripts/experiments/run_exp2_5_maleficnet_ood.py\` **non addestra su D1 STL10**. Richiede:
- D2 training: \`famous_le_10m/mcwa.h5\`, tre architetture SMALL_TRAIN: MobileNet, NASNetMobile e MobileNetV3Large;
- D2 ID evaluation: cinque architetture SMALL_TEST per il Weighted Metric ID;
- D4 OOD: cache immagini e metadata MaleficNet in Grayscale-Fourpart, default GF50;
- detector FSL OSL, immagini FSL 100×100, modalità UB;
- default dieci repeat e training anchor X=1.

Ogni detector è addestrato su D2 benigno + X-LSB a X=1, poi valutato sui modelli MaleficNet benigni e attaccati. L'output è per architettura × payload, più una riga AVG. Questo è il target Exp2.5/Table 2, non la curva D1 di Exp1.

### Artefatti

Il runner primario carica:
- \`MODELXRAY_GHRP_DIR/famous_le_10m/mcwa.h5\`;
- \`MODELXRAY_MALEFICNET_DIR/maleficnet_imgsgf50.npy\`;
- \`MODELXRAY_MALEFICNET_DIR/maleficnet_metadatagf50.npy\`.

La fase \`04_create_maleficnet_attacks.py\` ingerisce checkpoint benigni/attaccati già presenti e crea la cache immagini/metadata. La generazione degli attacchi è separata, delegata al codice MaleficNet e richiede environment, checkpoint e payload specifici. Non eseguire injector o cercare malware. Primo gate: inventario read-only delle cache locali. Se D4 non è già disponibile, fermarsi e documentare il blocco.

### Cache storica non equivalente

\`results/exp2/fsl_osl_small.csv\` contiene 57.500 righe, incluse due etichette \`maleficnet_benigns\` e \`maleficnet_mals\` con 1.150 righe ciascuna. Ma:
- il plot pinned \`exp2_oml.py\` filtra solo \`famous_le_10m\` e \`famous_le_100m\`;
- \`results/exp2_5/\` non contiene un CSV Table 2, soltanto \`.gitkeep\`;
- la cache Exp2 aggregata non conserva le celle per ogni architettura × payload richieste dall'entry point Exp2.5.

Queste righe MaleficNet sono riferimento storico/diagnostico, non sostituiscono il risultato OOD per architettura × payload.

## 4. E0-C — baseline e confronto

### Matrice baseline del framework

\`REPRODUCING.md\` descrive sette baseline:
- B1 Gilkarov — XGBoost su pesi flatten;
- B2 Yin — quattro statistiche NIST su 23 posizioni di bit, 92 feature + XGBoost;
- B3 MalConv-lite — CNN 1D su byte grezzi;
- B4 autocorrelazione dei byte;
- B5 entropia dei byte;
- B6 KL dell'istogramma;
- B7 distribuzione dei valori dei pesi.

### Entry point effettivi

- Exp1 D1: B1 (XGBoost), B3 e B4–B7. B2 è importata ma riservata a un'ablation: l'estrattore esiste, ma non è cablato nel runner Exp1 standard.
- Exp2 Famous CNN: B3 e B4–B7; la documentazione pinned dichiara B1/B2 fuori da questo esperimento.
- Exp2.5 MaleficNet: l'entry point esegue FSL OSL, non B1–B7 su D4. Non inventare baseline MaleficNet nuove e chiamarle replica del paper.

### Cache non appaiate

Le cache Exp1 pinned hanno cardinalità differenti:
- FSL: 1.380 righe = 30 repeat × 23 anchor × 2 valutazioni;
- B1: 207 righe, tre varianti classifier per X e tre repeat;
- B3: 230 righe, dieci repeat × 23 severità;
- B4–B7: 920 righe, quattro detector × dieci repeat × 23 severità.

Sono riferimenti cached, non un unico benchmark appaiato creato con stesso split e numero di repeat.

### Budget D1

Il runner Exp1 imposta 4.000 training + 1.000 test. Il D1 candidato contiene 4.693 vettori; la funzione di split non verifica la cardinalità richiesta e restituisce 4.000 train + 693 test.

Prima di qualsiasi baseline run va scelta e dichiarata una politica:
- preservare 4.000 training e usare tutti i 693 test disponibili; oppure
- preservare 1.000 test e usare 3.693 training.

Nessuna delle due è identica al budget storico. Per la comparazione primaria propongo 4.000/693, preservando il training budget; una sensibilità 3.693/1.000 è separata e opzionale. Non avviare B1/B3/B4–B7 finché il budget non è registrato. B2 va aggiunta come percorso separato solo se la tabella/figura journal che stiamo riproducendo la richiede davvero sul D1.

## 5. Sequenza minima

1. **Inventario read-only:** eseguire \`scripts/diagnostics/audit_e0_local_artifacts.py\`. Non apre checkpoint, non unpickla dati, non esegue payload e non scarica nulla.
2. **E0-A:** se D1 e payload sono disponibili/documentati, eseguire un repeat class-specific X=1…23. Confrontare \(a_0\), \(a_i\), balanced check e Weighted Metric con il CSV/plot storico.
3. **E0-B:** se D2 e D4 cache sono presenti, verificare il loader e poi eseguire il protocollo OSL/UB/X-anchor 1/10 repeat. Se manca D4, documentare la dipendenza; nessun injector/download malware.
4. **E0-C:** concordare 4.000/693 o 3.693/1.000; lanciare solo i metodi pertinenti all'Exp1 journal e confrontare con le cache pinned, mantenendo distinti repeat e split.
5. **Go/no-go:** chiudere WP1 solo quando E0-A è comparabile, E0-B è eseguito o bloccato in modo documentato con decisione esplicita di scope, ed E0-C ha confrontato le baseline previste. Solo allora WP2 può partire.

## 6. Sorgenti pinned controllate

\`run_exp1_scz_oml.py\`, \`model_xray/fsl/evaluate.py\`, \`model_xray/models/siamese.py\`, \`results/exp1/fsl_osl.csv\`, \`run_exp2_5_maleficnet_ood.py\`, \`04_create_maleficnet_attacks.py\`, \`model_xray/data/maleficnet.py\`, \`model_xray/data/pretrained_models.py\`, \`run_exp2_famous_cnns.py\`, \`model_xray/baselines/b2_yin.py\`, \`REPRODUCING.md\` e \`requirements-maleficnet.txt\`.


## 7. Inventario E0 locale — eseguito dall'utente, 18 dicembre 2026

Comando `python scripts/diagnostics/audit_e0_local_artifacts.py`, con `MODELXRAY_GHRP_DIR=$HOME/data/modelxray/ghrp_zoos`.

| Artefatto / variabile | Esito |
|---|---|
| `stl10/weights.npy` | presente, 53.763.136 byte |
| `famous_le_10m/mcwa.h5` | assente |
| `famous_le_100m/mcwa.h5` | assente |
| `MODELXRAY_MALEFICNET_DIR` | non configurata |
| `MODELXRAY_MALEFICNET_DOWNLOADS` | non configurata |
| `MODELXRAY_MALEFICNET_PAYLOADS` | non configurata |
| `MODELXRAY_PAYLOAD_FILE` | non configurata |

Interpretazione:
- E0-A ha il file D1 principale disponibile. Prima di addestrare va risolto il payload gate: payload legittimo compatibile con il protocollo, oppure pilot sintetico inerte esplicitamente classificato come diagnostico/deviation.
- E0-B non è pronto: mancano D2 Famous Small e le cache/checkpoint D4 MaleficNet GF50.
- D3 Famous Large non è richiesto dal runner Exp2.5 MaleficNet base ma rimane assente per eventuali esperimenti Exp2 OOD Famous CNN.
- L'inventario è read-only e non prova l'assenza di eventuali file altrove: attesta soltanto i path e le variabili controllati dallo script.

## 8. E0-A — verifica dei payload candidati E1 (18 dicembre 2026)

La ricerca nella home aveva trovato `payload_A.bin` e `payload_B.bin` da 358 byte sotto `runs/e1/paper_distinct_full_20261209` e copie nel progetto di consegna. L'utente ha controllato la documentazione E1, gli hash e `cmp`.

Esito documentale: E1 usa soltanto payload sintetici inerti, non malware/codice eseguibile. A è un payload base deterministico; B è una permutazione degli stessi byte. La coppia controlla l'ordine dei byte mantenendo invariati istogramma e conteggi di bit. I file nel progetto di consegna sono identici alle rispettive copie del run:
- A SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`;
- B SHA-256 `46c68eb28d14546fd7006dc68842eaee70ff937fe5184af283b589e9f357632e`.

**Disambiguazione:** `paper_distinct` indica l'ablation sul support design (3 identità benign + 3 stego distinte), non un payload ottenuto dal paper. A/B non sono quindi il payload originale per E0-A. Possono essere adottati solo come surrogati sintetici per un pilot diagnostico dichiarato, non per rivendicare una replica fedele. I run 690 esistenti usavano invece il default pseudo-random upstream perché `MODELXRAY_PAYLOAD_FILE` era unset.

Conseguenza: il payload gate E0-A è **ancora aperto per la replica paper-faithful**. Non avviare il pilot class-specific come replica del paper con questi file. Se in seguito si sceglie un pilot sintetico, registrarlo come deviazione prima del run. Nessun binario è stato eseguito.

## 9. Riconciliazione delle fonti sul payload D1 (18 dicembre 2026)

Articolo journal 2026, DOI `10.1016/j.jisa.2026.104517`, dichiara che le varianti attaccate vengono rigenerate dal framework e non redistribuite perché conterrebbero i payload malware embedded. Il `REPRODUCING.md` upstream pinned dichiara che gli artefatti end-to-end `_repro.csv` sono stati prodotti con un payload malware reale in `$MODELXRAY_PAYLOAD_FILE`. `model_xray/data/paths.py` e `attack_pipeline.py` chiariscono che, se la variabile è unset, il runner cade su `PayloadType.RANDOM` (pseudo-random uniforme), non sul payload reale.

Il preprint 2024 (arXiv:2409.19310) specifica per Small CNN Zoo / STL10 un campione MalwareBazaar con SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, denominato `m_6054_f`. Questo è un fingerprint verificabile per una ricerca locale, ma **non viene elevato a protocollo journal confermato**: il testo journal accessibile e il pinned framework non confermano esplicitamente che il campione sia invariato fra le due versioni.

Decisione: non scaricare né eseguire malware. Cercare localmente un file per nome/hash, verificare solo SHA-256 se esiste. Se manca o se gli autori non confermano che il fingerprint sia lo stesso del journal, il classwise pilot con E1 A/B può essere solo un esperimento sintetico diagnostico. Non dichiararlo replica paper-faithful.


## 10. Cross-check del testo journal completo — aggiornamento del 18 dicembre 2026

### Fingerprint payload D1: versione journal confermata

La lettura del §4.4.1 del testo completo JISA 2026 risolve la cautela riportata nella sezione 9: l'articolo journal riporta lo stesso SHA-256 SCZ/STL10 del preprint 2024, `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, con identificatore `m_6054_f`. La versione journal conferma quindi il fingerprint. La ricerca locale per nome/hash filename non ha restituito risultati, ma non era una scansione del contenuto dei file. Il payload non è stato acquisito; nessun download o esecuzione.

La dichiarazione dati journal (§Data availability) precisa che i modelli attaccati vengono rigenerati dal framework e non redistribuiti perché includerebbero i payload malware nei pesi. Il file binario esatto rimane quindi il gate operativo.

### Popolazione SCZ: discrepanza da risolvere

Il testo journal §4.4.1 descrive (n_b \approx 50{,}000) modelli benigni SCZ. La guida `REPRODUCING.md` nel repository upstream fissato riporta invece D1/SCZ come circa 5.000 modelli. Il nostro candidato locale compilato con il compiler upstream ha shape `(4693, 2864)`, dunque si allinea alla guida software da ~5k ma non alla numerosità descritta nel testo journal.

Non assumere che 50.000 sia un refuso né che 4.693 sia la popolazione esatta del journal: è un conflitto fra fonti/artifact version. Richiedere chiarimento agli autori o documentazione supplementare prima di dichiarare riproduzione fedele. In particolare, il classwise pilot può verificare il protocollo metrico sul dataset locale, ma non colma questa discrepanza di popolazione.

### Confronto del runner classwise

Il codice del pilot project-side usa lo stesso `np.random.default_rng(seed)`, la stessa estrazione di sei indici train e fino a 300 indici test del runner upstream. Riutilizza gli stessi indici su tutti gli anchor X. La novità è la valutazione separata benign-only, attacked-only e combinata con identità di balanced accuracy. La inizializzazione TensorFlow resta non fissata, come nel runner originale.

**Decisione operativa:** nessun training classwise finché non è disponibile il payload esatto o finché non viene autorizzato esplicitamente un run diagnostico con payload diverso e deviazione documentata. WP1 resta IN CORSO / E0 GO-NO-GO NON SUPERATO; WP2 resta BLOCCATO.


## 11. Ricerca locale per contenuto SHA-256 — nessuna corrispondenza (18 dicembre 2026)

L'utente ha confrontato il fingerprint journal 6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30 con SHA-256 calcolati su file regolari sotto 64 MiB in root disponibili fra $HOME/data, $HOME/mlsec-local, $HOME/consegna e $HOME/Downloads. La ricerca usava find -xdev e ha escluso directory denominate .git, .venvs, upstream e ghrp_zoos.

Nessuna corrispondenza è stata restituita. Questo è un risultato negativo limitato al perimetro del comando; non copre file >=64 MiB, filesystem distinti, directory escluse, altri root o contenuti compressi/non estratti. Nessun payload è stato scaricato o eseguito.

Stato: fingerprint journal confermato, payload binario locale non individuato; payload gate E0-A ancora aperto. Il classwise pilot non è una replica paper-faithful senza quel payload. WP1 resta in corso; WP2 bloccato.


## Rettifica della verifica fonti — distinzione journal/preprint (18 dicembre 2026)

La nota precedente che attribuiva direttamente al §4.4.1 del journal 2026 il fingerprint SCZ `6054f328…a6289c30` e la cardinalità ~50.000 è **da considerare non verificata** sulla base delle fonti direttamente consultabili in questo audit. La versione arXiv v1 del 28/09/2024 riporta esplicitamente entrambi i dettagli in §IV-C1 (SCZ); la scheda ufficiale ScienceDirect accessibile qui espone invece i metadati, l'abstract e la dichiarazione di disponibilità dati, non il testo del §4.4.1. La pagina journal conferma il rilascio del framework e la rigenerazione delle varianti attaccate, ma non permette in questa verifica di certificare il fingerprint o il conteggio della versione journal.

Fonte preprint: https://arxiv.org/html/2409.19310v1 (IV-C1). Fonte journal: https://www.sciencedirect.com/science/article/pii/S221421262600147X (Data availability). Vedere `docs/wp1-journal-preprint-version-reconciliation-2026-12-18.md`.

Conseguenza: non equiparare automaticamente il preprint 2024 al journal 2026. La discrepanza resta: preprint ~50.000, guida upstream ~5.000, candidato locale 4.693. Richiesta di chiarimento agli autori preparata; non inviata. WP1 resta aperto, WP2 bloccato; nessun training.


## 12. E0-A classwise boundary diagnostic — completed (18 December 2026)

Run: `E0A-CLASSWISE-20261218T103442Z`. The user executed the classwise pilot with one NumPy split (seed 0), X=1,22,23, six training hosts (3 benign + 3 attacked), 300 test hosts per class, OSL UB and two CPU threads. Three jobs completed; six class-specific rows and three balance checks were emitted. The same train/test index hashes were reused for all X anchors.

Results:
- X=1: centroid a0/ai 0.7767/0.2200, BA 0.4983; 1-NN 0.5100/0.4900, BA 0.5000.
- X=22: centroid 0.7833/0.5267, BA 0.6550; 1-NN 0.2767/0.9600, BA 0.6183.
- X=23: centroid 0.4000/0.9367, BA 0.6683; 1-NN 0.6667/0.9000, BA 0.7833.

Maximum absolute error in `BA=(a0+ai)/2`: centroid 5.55e-17; 1-NN 0. All checks pass. Manifest records D1 SHA `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`, E1 synthetic inert payload A SHA `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`, upstream pin and output hashes.

Interpretation is descriptive only: one repeat; TensorFlow initialization unseeded; D1 is the 4,693-row local candidate; payload is synthetic inert, not the paper payload. The three anchors do not constitute a full weighted-metric curve or demonstrate the paper's headline result. Full report: `reports/e0a-classwise-boundary-pilot-results-2026-12-18.md`.

Next action: run two additional repeats on the same anchors using NumPy split seeds 1 and 2 (six training jobs) before considering the full 23-anchor diagnostic sweep. WP1 remains IN PROGRESS; E0 go/no-go not passed; WP2 remains BLOCKED.


## 13. Three-split stability diagnostic and confounding (18 December 2026)

Three user-run configurations completed (NumPy split seeds 0,1,2; TensorFlow initialization unseeded), all using identical D1 and synthetic inert payload A hashes. Each evaluated X=1,22,23 with 300 examples per class. All 9 training jobs completed and all balance checks passed.

Balanced accuracy mean ± sample SD (n=3):
- X=1: centroid 0.4994 ± 0.0010; NN 0.5000 ± 0.0000.
- X=22: centroid 0.6250 ± 0.1098; NN 0.5822 ± 0.0669.
- X=23: centroid 0.6267 ± 0.1071; NN 0.6983 ± 0.1663.

Seed 2 has both detector methods nearly at chance for X=22 and X=23, with classwise accuracies consistent with collapse toward one output class. X=1 also remains chance in balanced accuracy despite varying classwise orientation. The apparent X=23 uplift from seeds 0 and 1 therefore does not persist in seed 2.

This does not isolate a cause: the NumPy host split changes between runs and TensorFlow initialization was unseeded in all three. It is not justified to attribute variability solely to the split or solely to detector initialization.

The diagnostic runner was updated to accept optional `--tf-seed`, call `tf.keras.utils.set_random_seed` before FSL training, and record the TF seed in the manifest. This is RNG seed control, not a guarantee of bitwise determinism.

Next planned work is the 10-job controlled seed screen on X=22,23 in `docs/e0a-split-init-decomposition-protocol-2026-12-18.md`. Full report: `reports/e0a-classwise-seed-stability-2026-12-18.md`. WP1 remains in progress; WP2 blocked.


## 14. Controlled split / TF seed screen — console results (18 December 2026)

The user executed five configurations and ten total jobs for X=22,23:
- split 0 / TF seed 0,1,2;
- split 1 / TF seed 0;
- split 2 / TF seed 0.

All five runner invocations printed `COMPLETE: 2 jobs, 4 class-specific rows`. Per-job scores transcribed from the console, with BA=(a0+ai)/2, are documented in `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

The main finding is that both split composition and TF initialization materially affect the metrics. At fixed split 0, centroid BA varies 0.675–0.999 (X=22) and 0.817–0.994 (X=23); 1-NN varies 0.652–0.764 and 0.752–0.847. At fixed TF seed 0, centroid varies 0.505–0.832 and 0.505–0.883; 1-NN 0.512–0.652 and 0.519–0.782. Split 2 produces near-chance BA and highly class-asymmetric predictions at both anchors.

The present design only screens one factor at a time around a shared reference. It does not estimate split×initialization interactions and is not a formal variance-components analysis. The user has supplied console logs but not yet the raw CSVs/manifests for these runs; the report explicitly marks values as console transcriptions pending inspection and hash validation.

No full X=1…23 sweep should be started. First validate all output CSVs/manifests. Thereafter consider increasing support size to 10 or 20 hosts per class (controlled sensitivity) before further expansion. D1 and payload remain local candidate / synthetic inert surrogate; this is not paper-faithful E0-A. WP1 IN PROGRESS; WP2 BLOCKED.


## 15. Controlled seed-run raw artifact audit completed (18 December 2026)

The user ran a validation script against all five output directories for the 3×3 split/TF-seed screen. Every manifest was complete; NumPy split seed, TensorFlow seed, seeded flag and X range matched the planned configuration; SHA-256 hashes of both CSV files matched the corresponding hashes in each manifest. All five configurations printed VERIFIED and the script printed ALL FIVE RUNS VERIFIED.

Exact verified balanced accuracy:
| Split | TF seed | X22 centroid | X22 NN | X23 centroid | X23 NN |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |

This raw-artifact check supersedes the earlier "pending CSV/manifest verification" qualifier. It verifies output hashes against manifests, not TensorFlow bitwise determinism. The report has the complete interpretation and caveats.

Next: optionally fill missing split×TF seed cells (1,1), (1,2), (2,1), (2,2) for X22 and X23: eight trainings, one per cell. This completes a small 3×3 design to inspect interaction, without claiming a formal variance-components estimate. Full 23-anchor curve remains deferred. WP1 open; WP2 blocked.


## 16. Completamento della matrice 3×3 — risultati da console, audit raw pending (18 dicembre 2026)

Le quattro celle mancanti (split1/TF1, split1/TF2, split2/TF1, split2/TF2) sono state eseguite; ciascuna invocazione ha stampato `COMPLETE: 2 jobs, 4 class-specific rows`. La matrice ha ora nove configurazioni e 18 training su X=22,23.

La tabella BA completa è registrata in `reports/e0a-split-init-decomposition-results-2026-12-18.md`. Le cinque celle precedenti hanno superato la verifica hash CSV/manifest. Le quattro nuove celle sono per ora trascritte dal log di console e attendono verifica dei file grezzi.

Interpretazione provvisoria: split 2 resta a BA circa 0.5 a ogni TF seed; split 0 ha centroid quasi perfetto con TF seed 1/2; split 1 mostra variabilità rispetto al TF seed. Il pattern suggerisce effetti sia dello split sia dell'inizializzazione e una possibile interazione; non è una stima inferenziale con un solo run per cella. X=23 spesso, ma non sempre, supera X=22.

Prossimo gate: eseguire il validatore sui quattro nuovi manifest/CSV; verificare stato, split seed, TF seed, `tensorflow_init_seeded`, X=[22,23], D1/payload SHA, 4 righe classwise, 2 righe checks, hash dei CSV e identità BA entro 1e-8. Solo dopo si congela la matrice e si pianifica una sensitivity analysis della numerosità del support set. Curva completa 23 anchor ancora rinviata. Tutto resta diagnostic-only con payload sintetico e D1 locale ricostruito; WP1 aperto, WP2 bloccato.


## 17. Full 3×3 split × TF seed matrix executed — 18 jobs (18 December 2026)

The user executed all four previously missing cells; each command completed two jobs and printed COMPLETE. The full 3×3 matrix contains 18 jobs across X=22,23. First five cells had previously passed raw CSV/manifest hash verification; the latest four need the same check. Console-based balanced-accuracy matrix is recorded in `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

Key pattern: split 2 remains at chance across TF seeds; split 0 yields very high centroid performance with TF seeds 1/2; split 1 has variable performance. Both support composition and TF initialization matter, with a possible interaction. Single observation per cell; not inferential. Do not start the full 23-anchor sweep yet. Validate four new output directories, then assess support-set size. All runs are synthetic-payload diagnostics on local D1 candidate. WP1 open; WP2 blocked.


## 18. Verifica raw completata di tutte le nove celle split × TF — 18 dicembre 2026

Il validatore utente per le quattro celle mancanti (1,1), (1,2), (2,1), (2,2) stampa `VERIFIED` per ogni configurazione e `ALL FOUR NEW RUNS VERIFIED`. I controlli comprendono manifest complete, seed NumPy/TF previsti, `tensorflow_init_seeded=true`, X=[22,23], SHA-256 attesi dei pesi e del payload sintetico A, sei host di training, due job completati, quattro righe classwise, due righe checks, hash dei CSV corrispondenti ai manifest e identità BA entro 1e-8. Le cinque celle precedenti erano già state verificate allo stesso modo.

Quindi tutte le nove configurazioni e tutti i 18 training risultano **completati e verificati a livello di artefatto**. La matrice con BA esatta ricalcolata dai CSV è riportata nel report `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

Conclusione limitata: forte sensibilità descrittiva a split del support set e inizializzazione TensorFlow; split 2 resta a caso per ogni TF seed, split 0 dà centroid molto elevati con TF1/2, split 1 è misto. Una singola esecuzione per cella non consente stima inferenziale, né attribuzione causale formale dell'interazione. Non lanciare la sweep a 23 anchor.

Prossimo esperimento bounded: sensibilità alla dimensione del support set a X=22,23 con K=3,10,20 host per classe in supporti nested e identico test set held-out in tutte le condizioni. Prima si deve ispezionare il training function upstream e confermare la compatibilità con K variabile; poi si prepara un runner separato, manifest e protocollo. D1 resta la candidate locale 4.693 e payload A resta sintetico/inerto. WP1 non è chiuso e non ha superato E0 GO/NO-GO; WP2 resta bloccato.


## 19. Source audit del training FSL per la sensitivity del support size — 18 dicembre 2026

Ispezionati i file upstream pinned:
- `model_xray/fsl/train.py`: il parametro `triplets_per_class` vale 10 per default ed è passato a `Siamese.fit_and_keep_refs(size=10)`.
- `model_xray/models/siamese.py`: `make_triplets` campiona al massimo 10 esempi per classe e costruisce tutte le combinazioni anchor-positive e negative dell'altra classe; dopo il fit, `calc_train_embeddings` usa l'intero `x_train,y_train` per il reference set.

Perciò K=3 dà 18 triplette; K=10 dà 900; K=20 dà ancora 900 (10 selezionati per classe nella fase triplet), ma tutti i 20 esempi per classe vengono codificati per l'inferenza centroid/1-NN. Inoltre K=3 vs K=10 cambia il numero di triplette e il numero di batch/epoca; non è compute-matched. Il protocollo deve dichiarare esattamente questa distinzione. Non modificare upstream.

La sensitivity proposta usa un unico pool massimo 20 benign + 20 attacked, nested K=3,10,20, stesso held-out pool di 300 identità per classe, X=22,23 e TF seed 0,1 (12 training). La scelta di un solo pool è un pilot bounded, non una stima generalizzabile della variabilità fra support pools. Nessun training ancora lanciato. WP1 IN PROGRESS, WP2 BLOCKED.


## Support-size sensitivity runner — implementation review (18 December 2026)

The project-side runner scripts/diagnostics/run_exp1_fsl_support_size_pilot.py is committed. It is separate from the pinned upstream tree. The runner hard-checks:
- D1 candidate weights SHA-256 21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b and shape (4693,2864), float32;
- inert payload A SHA-256 247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a;
- disjoint support and held-out identities, nested K prefixes, common test-index hash, complete jobs and balanced-accuracy identity.

The per-job manifest includes K, X, TF seed, NumPy split seed, all relevant identity hashes, triplet cap=10 and triplet counts. The top-level output manifest includes hashes for split_indices.json, every per-job manifest and both CSV outputs.

Clarification from source: train_fsl invokes fit_and_keep_refs with test_data=(X_train,y_train). fit_and_keep_refs calls make_triplets once for training and again for validation, with independent random sampling. Report counts as per generator pass (K3=18; K10=K20=900) and total train+validation generated (K3=36; K10=K20=1,800). At K20, each generator samples 10/class, but the Siamese object retains all 20/class in its reference embeddings for centroid/1-NN.

The documented first command is --dry-run, which verifies the immutable inputs and planned nested split without creating output or launching training. Implementation is committed, but preflight remains pending and no training has been launched. WP1 IN PROGRESS; WP2 BLOCKED.


## Support-size pilot preflight — passed (18 December 2026)

User executed `scripts/diagnostics/run_exp1_fsl_support_size_pilot.py --dry-run` inside `$HOME/.venvs/modelxray-cpu`: Python 3.11.9, NumPy 1.26.4, TensorFlow 2.15.1, CPU-only. The runner verified the expected D1 and payload-A SHA-256 values, produced the fixed split hashes, emitted all 12 intended K×X×TF jobs, and returned `DRY RUN OK`. It created no output directory and launched no training.

Verified hashes from preflight:
- benign support pool: `0cf02cd4852fef4f5227b1c74e0363a16d748e6638e74196fb47220c0061b77c`;
- attacked support pool: `826c8efa82045e0fa36ee281a6fc3a291b08758e9877b3b12e763f1d63c8731e`;
- common test indices: `3f0e30da9e5dbefa610bb4ffc9a29cda809d29360e402c484ed4b4d8b02cee88`.

Next action is execution of those 12 jobs, followed by raw artifact validation. This is a bounded diagnostic on the local D1 reconstruction and inert payload A, not paper-faithful reproduction and not an E0 go decision. WP1 remains IN PROGRESS; WP2 BLOCKED.


## E0-A nested support-size pilot — raw audit passed (19 December 2026)

The user ran the full integrity validator on `$HOME/mlsec-local/runs/e0a_support_size_nested_20261218`. All 12 job manifests are complete and validated against their expected K/X/TF combinations, D1 and inert payload-A hashes, shared test-index hash, train counts and upstream triplet-count semantics. The validator confirmed:
- top-level manifest `complete`, 12/12 jobs;
- D1 SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`;
- payload A SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`;
- benign pool SHA `0cf02cd4852fef4f5227b1c74e0363a16d748e6638e74196fb47220c0061b77c`;
- attacked pool SHA `826c8efa82045e0fa36ee281a6fc3a291b08758e9877b3b12e763f1d63c8731e`;
- shared test SHA `3f0e30da9e5dbefa610bb4ffc9a29cda809d29360e402c484ed4b4d8b02cee88`;
- classwise CSV hash/24 rows and balance-check CSV hash/12 rows match the top-level manifest;
- all classwise/combined balanced-accuracy identities pass at tolerance 1e-8.

Exact BA matrix:
| K | X | TF | Centroid | 1-NN |
|---:|---:|---:|---:|---:|
| 3 | 22 | 0 | 0.5000 | 0.5100 |
| 3 | 22 | 1 | 0.5000 | 0.5017 |
| 3 | 23 | 0 | 0.5000 | 0.5350 |
| 3 | 23 | 1 | 0.5000 | 0.5333 |
| 10 | 22 | 0 | 0.8233 | 0.8733 |
| 10 | 22 | 1 | 0.7133 | 0.7267 |
| 10 | 23 | 0 | 0.7967 | 0.8333 |
| 10 | 23 | 1 | 0.7350 | 0.7617 |
| 20 | 22 | 0 | 0.7167 | 0.7483 |
| 20 | 22 | 1 | 0.7583 | 0.7950 |
| 20 | 23 | 0 | 0.8467 | 0.8783 |
| 20 | 23 | 1 | 0.8900 | 0.8900 |

Interpretation and limitations are recorded in `reports/e0a-support-size-sensitivity-results-2026-12-19.md`. This remains a single-pool diagnostic with local D1 and synthetic inert payload A; no E0 go/no-go conclusion. Freeze the support-size screen and return to WP1's original reproduction/provenance requirements. WP1 IN PROGRESS; WP2 BLOCKED.


## E0-C cached Exp1 baseline audit — completed read-only (19 December 2026)

The pinned upstream caches were read and summarized without training:
- `results/exp1/fsl_osl.csv`: 1,380 rows;
- `results/exp1/b1_gilkarov_per_x.csv`: 207 rows;
- `results/exp1/b3_malconv.csv`: 230 rows;
- `results/exp1/b4_b7_threshold.csv`: 920 rows.

Exact upstream blob SHAs and 23-anchor means are recorded in `reports/e0c-cached-exp1-baseline-audit-2026-12-19.md` and `reports/data/e0c-exp1-cached-per-x-means-2026-12-19.csv`.

Metric-alignment finding: in pinned `scripts/plots/exp1_id_oml.py`, FSL aggregation filters `X_hat == X`, retaining only the attacked-side row for each training anchor. Its y-axis label says “Test Accuracy (Benign + Malicious)”. B1's pinned runner explicitly creates an equal-sized benign + attacked dataset and stratifies the split, recording mixed-set accuracy. Thus the FSL curve as plotted and B1 curve do not have identical metric definitions. Since the FSL cache contains both benign-only and attacked-only rows, compute a separate harmonized FSL class-balanced value (a0+ai)/2; both attacked-only and derived class-balanced means/SD are stored in the summary data CSV.

Repeat counts are non-paired: FSL 30, B1 3, B3 10, B4–B7 10. Do not treat confidence intervals as if they were paired or based on the same host split. The cached data audit does not resolve payload provenance or prove the cache's data-generating environment. No baseline training launched. E0-C is advanced but not fully closed; WP1 stays open, WP2 blocked.


## E0-A local 690 vs pinned cached FSL — discrepancy quantified (19 December 2026)

A read-only comparison now aligns metric form between the local 690-row run and the pinned 1,380-row FSL cache:
- local metric: combined balanced benign+attacked accuracy;
- cached metric: derived class-balanced accuracy ((a_0+a_i)/2) from the benign-only and attacked-only cache rows.

The gap is small near X=1–6, but large from X=8 onwards. Key points:
- X=8 centroid: local 0.4988 vs cached 0.9854; 1-NN: 0.5001 vs 0.9814.
- X=22 centroid: local 0.5023 vs cached 0.9844; 1-NN: local 0.5094 vs cached 0.9514.
- X=23 centroid: local 0.5547 vs cached 0.9931; 1-NN: local 0.6446 vs cached 0.9798.

Full table with per-anchor means, sample SDs and signed deltas: `reports/data/e0a-local-690-vs-cached-classbalanced-per-x-2026-12-19.csv`; interpretation: `reports/e0a-local-690-vs-cached-classbalanced-discrepancy-2026-12-19.md`.

This is not a matched replication comparison. The local grid used the local 4,693-row D1 candidate and unseeded pseudo-random payload, while cached payload, population provenance and generation environment are not fully established. Run randomness is unpaired. The support-size experiment on synthetic inert payload A is another diagnostic condition, not a substitute. Do not spend more compute on surrogate grids before resolving D1/payload provenance. WP1 remains IN PROGRESS — E0 GO/NO-GO NOT PASSED; WP2 BLOCKED.


## D1 loader source audit — compiler does not filter checkpoints (19 December 2026)

Pinned source files inspected read-only:
- `scripts/data_creation/01_create_scz_stl10.py`, blob `8b260899f854bea68349bd0ab290be08a7a6634b`;
- `model_xray/data/ghrp_zoos.py`, blob `488a7b944a3e0274940170b9762a1e759470a3d5`.

The script calls `compile_mz_weights("stl10")`. That function loads `$MODELXRAY_GHRP_DIR/stl10/dataset.pt`, concatenates `trainset` and `testset` weights, and appends `valset` if present. No epoch selection, `hyp_fix/hyp_rand` filtering or population downsampling is performed in the pinned Model X-Ray compiler.

Thus the local 4,693-row matrix reflects the content of the specific GHRP `dataset.pt` supplied to the compiler. To reconcile local 4,693 with the guide's ~5,000 and the journal-version population statement, inspect the dataset.pt identity (path, byte size, mtime, SHA-256) and any other local GHRP dataset.pt candidates/build logs. Do this read-only and do not unpickle/torch.load arbitrary artifacts. No training.


## Local D1 dataset.pt — filesystem identity recorded (19 December 2026)

User performed a read-only `find` and SHA-256 inventory under `$HOME/data/modelxray/ghrp_zoos`:

| File | Bytes | Local mtime |
|---|---:|---|
| `stl10/dataset.pt` | 140,732,850 | 2026-12-15 10:49:43.651819845 |
| `tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt` | 122,409,051 | 2021-09-20 11:19:27 |
| `tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt` | 122,409,051 | 2021-09-20 11:17:02 |
| `tune_zoo_stl_small_uniform/dataset.pt` | 122,409,879 | 2021-09-27 09:47:57 |

Hashes:
- `stl10/dataset.pt`: `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.
- `stl10/weights.npy`: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

The two D1 files have mtimes about four minutes apart. This is consistent with nearby processing but does not establish which command built the dataset, which GHRP sources/splits it contains, or why there are 4,693 retained vectors. No dataset was deserialized, no `torch.load` or unpickle was performed, and no training was launched. Next provenance action remains read-only inspection of existing build logs/manifests/metadata. WP1 open; WP2 blocked.
