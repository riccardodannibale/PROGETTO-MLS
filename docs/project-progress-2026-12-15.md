# Stato complessivo del progetto MLS

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima di lavoro completato: circa 20%. Stima di lavoro rimanente: circa 80%.**

È una stima gestionale ponderata per work package, non una metrica sperimentale. Pesi assegnati: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è stimato al 40% del proprio carico (contributo ponderato 10 punti); WP2–WP6 non sono iniziati. Il calcolo è 10% + (25% × 40%) = 20%.

| Work package | Peso progetto | Stato | Completamento stimato del WP |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica selettiva di riferimento Model X-Ray | 25% | IN CORSO | 40% |
| WP2 — validazione permutation function-preserving | 15% | DA INIZIARE | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

Il restante 80% non rappresenta solo rifiniture: la maggior parte degli esperimenti MLS (WP2–WP5) e una parte sostanziale della replica di riferimento (WP1) devono ancora essere svolti.

## Cosa è stato completato

### WP0
- Ambiente CPU e checkout upstream pinned verificati.
- Audit sorgente e protocollo E0 documentati; preprint 2024 e versione journal 2026 mantenuti distinti.
- Acquisizione/audit dati GHRP STL10 e ricostruzione candidata D1 registrati.
- `dataset.pt` candidato costruito e validato; `weights.npy` generato con compiler upstream originale e validato.
- Provenienza D1 ancora aperta: hyp_fix+hyp_rand ed epoch 50 sono la ricostruzione meglio supportata, ma non confermata dagli autori.

### WP1 — avanzamento parziale

- Ambiente, candidate D1 dataset e compiler upstream restano quelli descritti nell'audit WP0; la provenienza definitiva di D1 (root/epoch e corrispondenza alla versione journal) è ancora da confermare.
- Il driver project-side di process isolation esegue il runner FSL upstream fissato e verifica gli split NumPy train/test, le righe CSV, le severità e la finitezza delle metriche. Non rende però il run bitwise identico: inizializzazione TensorFlow e RNG del payload upstream restano non fissati.
- **Exp1 FSL UB, 30 repeat per severità: copertura completata X=1…23, 690 righe complessive**, su tre run con manifest/CSV separati:
  - **X=1:** 30/30 righe, sei worker; CSV SHA256 `366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6`; peak RSS massimo riportato 3.994.620 KiB.
  - **X=2…22:** 630/630 righe, 126/126 worker validati; manifest `status=complete`; CSV SHA256 `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`.
  - **X=23:** 30/30 righe, sei worker; CSV SHA256 `178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d`; peak RSS massimo riportato 3.952.464 KiB.
- La copertura 23×30 è quindi completa per il solo percorso FSL UB. I tre CSV non sono ancora stati uniti in un unico artefatto 690-righe e le statistiche per severità (centroid/1-NN) non sono ancora state calcolate: il nuovo script `scripts/diagnostics/summarize_exp1_fsl_ub_grid.py` prepara questo audit riproducibile.
- La griglia FSL UB è **un blocco completato di WP1**, non la replica completa di Model X-Ray e non un esperimento MLS sulle permutazioni.

## Cosa manca

### WP1 — chiusura della replica selettiva di riferimento
1. Consolidare i tre CSV FSL UB, verificare formalmente la copertura 690/690 e produrre statistiche descrittive per X (centroid e 1-NN); non interpretare queste statistiche prima dell'audit.
2. Risolvere o dichiarare esplicitamente il limite di provenienza D1: root esatte, politica epoch, popolazione e corrispondenza alla versione journal.
3. Fare l'audit dei requisiti delle baseline originali e scegliere soltanto quelle che danno un confronto necessario alla nostra domanda o al riferimento FSL. Nessun lancio baseline prima di aver verificato dimensioni campionarie e fattibilità.
4. Se utile dopo l'audit, eseguire un test FamousCNN OOD rappresentativo per verificare la generalizzazione del detector; non è necessario replicare ogni variante o architettura senza una motivazione scientifica.
5. Tenere Exp2.5 MaleficNet come controllo facoltativo: avviarlo solo se colma una lacuna concreta e il protocollo è ricostruibile.
6. Riconciliare le differenze tra codice/preprint e versione journal. La conclusione di WP1 sarà una replica selettiva e documentata, non una dichiarazione di riproduzione integrale se non supportata dai dati.

### WP2–WP6 — produzione sperimentale MLS
- WP2: definire e validare P1/P2/P3 permutation-only, preservazione della funzione, logits, accuracy, multiset e hash dei checkpoint.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: costruire benchmark benign/stego appaiato, con separazione per host/checkpoint e senza leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza raggruppati per host.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- Non avviare WP2–WP5 prima della chiusura della replica selettiva WP1, salvo pianificazione non invasiva.
- Non ampliare WP1 per completezza cosmetica: ogni baseline o studio aggiuntivo deve servire a validare il riferimento, verificare generalizzazione o supportare la research question MLS.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- UB è configurato per un massimo di 100 epoche con early stopping; la progress bar `19/19` non certifica il numero di epoche effettive.
- `MODELXRAY_PAYLOAD_FILE` è rimasto unset nei pilot: il codice upstream usa payload pseudo-casuale di default, non il payload reale del paper. Inoltre inizializzazione TensorFlow e RNG del payload non sono fissati; il driver preserva gli split NumPy, non l'identità bitwise dell'intero run.
- Un exit code 0 del runner originale non basta a dimostrare successo: controllare sempre CSV, severità e righe attese.
- Non riportare metriche che non siano presenti nei CSV/log verificati.
- Artefatti grezzi, CSV e manifest locali restano fuori da Git; in Git registrare report, configurazioni, hash e stato.

## Prossimo gate operativo

**Stato 18 dicembre 2026:** la griglia Exp1 FSL UB a 30 repeat è completa su X=1…23 (690 righe validate nei tre run process-isolated). Il run aggregato X=2…22 ha manifest `status=complete`, 126/126 worker validati e 630/630 righe; CSV SHA256 `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`. X=1 e X=23 risultano già validati separatamente, con gli hash riportati sopra. Il completamento X=2…22 è registrato anche in `experiments/registry.csv`.

**Prossima azione:** eseguire `scripts/diagnostics/summarize_exp1_fsl_ub_grid.py` sui tre CSV/manifest locali per creare un file combinato e un riepilogo per severità. Quindi auditare la provenienza D1 e scegliere le sole baseline/varianti di riferimento che aggiungono evidenza utile. I CSV e manifest grezzi restano locali; nel repository si registrano report, hash e sintesi, non dataset o artefatti pesanti.

Non iniziare WP2–WP5 fino alla chiusura della replica selettiva WP1. Ricordare che il payload usato è quello pseudo-casuale predefinito upstream, non il payload reale del paper; l'inizializzazione TensorFlow e il RNG del payload non sono fissati e il numero effettivo di epoche UB non è noto.
