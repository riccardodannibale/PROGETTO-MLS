# Stato complessivo del progetto MLS

Data aggiornamento: 15 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima di lavoro completato: circa 16%. Stima di lavoro rimanente: circa 84%.**

È una stima gestionale ponderata per work package, non una metrica sperimentale. Pesi assegnati: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è stimato al 24% del proprio carico (contributo ponderato 6 punti); WP2–WP6 non sono iniziati. Il calcolo è 10% + (25% × 24%) = 16%.

| Work package | Peso progetto | Stato | Completamento stimato del WP |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica originale Model X-Ray | 25% | IN CORSO | 24% |
| WP2 — validazione permutation function-preserving | 15% | DA INIZIARE | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

Il restante 84% non rappresenta solo rifiniture: la maggior parte degli esperimenti MLS (WP2–WP5) e gran parte della replica originale (WP1) devono ancora essere svolti.

## Cosa è stato completato

### WP0
- Ambiente CPU e checkout upstream pinned verificati.
- Audit sorgente e protocollo E0 documentati; preprint 2024 e versione journal 2026 mantenuti distinti.
- Acquisizione/audit dati GHRP STL10 e ricostruzione candidata D1 registrati.
- `dataset.pt` candidato costruito e validato; `weights.npy` generato con compiler upstream originale e validato.
- Provenienza D1 ancora aperta: hyp_fix+hyp_rand ed epoch 50 sono la ricostruzione meglio supportata, ma non confermata dagli autori.

### WP1 — avanzamento parziale
- Percorso FSL OSL originale eseguito in smoke test ES e pilot UB su CPU.
- Sweep UB monoprocesso X=1…23 tentato; OOM, con CSV parziale X=1…18. X=19…23 sono poi stati eseguiti isolatamente e consolidati in un pilot repeat-0.
- Pilot X=23 in singolo processo da 3, 5 e 10 repeat completati; il run da 10 ha raggiunto circa 5,68 GiB RSS.
- Driver project-side di process isolation aggiunto: conserva e verifica gli split NumPy del runner originale per repeat/chunk, registra peak RSS, tempi, CSV e manifest.
- Run process-isolated FSL UB a 30 repeat, chunk 5, completate per:
  - **X=1:** sei worker sequenziali, repeat 0–29, 30 righe; peak RSS massimo 3.994.620 KiB (circa 3,81 GiB); CSV SHA256 `366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6`.
  - **X=23:** sei worker sequenziali, repeat 0–29, 30 righe; peak RSS massimo 3.952.464 KiB (circa 3,77 GiB); CSV SHA256 `178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d`.
- Quindi, per la sola griglia FSL UB, risultano completate **2 severità su 23** (X=1 e X=23); restano X=2…22.
- Il driver valida gli hash degli indici train/test e le righe CSV. Le metriche centroid/1-NN non sono riportate se non verificate nei CSV effettivi.

## Cosa manca

### WP1 — chiusura replica originale
1. Risolvere o dichiarare formalmente la provenienza definitiva D1: root esatte, politica epoch, popolazione e corrispondenza alla versione journal.
2. Completare Exp1 FSL per tutte le severità X=1…23 con 30 repeat e log/metriche verificati; finora le run da 30 repeat sono limitate a X=1 e X=23.
3. Eseguire e validare le baseline originali B1/B3/B4–B7 richieste dal protocollo, dopo audit dei requisiti di campionamento.
4. Eseguire Exp2 FamousCNN ID/OOD (OSL; SRNet se sostenibile; OML e AL secondo protocollo).
5. Eseguire Exp2.5 MaleficNet OOD.
6. Riconciliare le differenze tra codice/preprint e versione journal, senza presentare i pilot come replica completa.

### WP2–WP6 — produzione sperimentale MLS
- WP2: definire e validare P1/P2/P3 permutation-only, preservazione della funzione, logits, accuracy, multiset e hash dei checkpoint.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: costruire benchmark benign/stego appaiato, con separazione per host/checkpoint e senza leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza raggruppati per host.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- Non avviare WP2–WP5 prima della chiusura della replica originale WP1, salvo pianificazione non invasiva.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- UB è configurato per un massimo di 100 epoche con early stopping; la progress bar `19/19` non certifica il numero di epoche effettive.
- `MODELXRAY_PAYLOAD_FILE` è rimasto unset nei pilot: il codice upstream usa payload pseudo-casuale di default, non il payload reale del paper. Inoltre inizializzazione TensorFlow e RNG del payload non sono fissati; il driver preserva gli split NumPy, non l'identità bitwise dell'intero run.
- Un exit code 0 del runner originale non basta a dimostrare successo: controllare sempre CSV, severità e righe attese.
- Non riportare metriche che non siano presenti nei CSV/log verificati.
- Artefatti grezzi, CSV e manifest locali restano fuori da Git; in Git registrare report, configurazioni, hash e stato.

## Prossimo gate operativo

La copertura process-isolated a 30 repeat è PASS per X=1 e X=23. Il run aggregato per X=2…22 è stato avviato dall'utente con nohup (PID 621720), chunk 5: 126 worker sequenziali pianificati. Dry-run PASS; al checkpoint dell'utente (elapsed 11:45) il parent PID 621720 era vivo e il worker figlio PID 621723 stava eseguendo X=2, repeat 0–4. Al successivo checkpoint (elapsed 14:49) il worker era ancora vivo, con CPU media 196% dall'avvio e RSS 3,389,080 KiB; WCHAN futex_wait_queue sul thread osservato non prova un blocco. Manifest in_progress con 0/126 job e 0/630 righe al precedente controllo; il driver registra un job solo dopo la validazione. Nessun worker PASS ancora verificato. Report di avvio: `docs/exp1-fsl-x2-x22-30repeats-launch-2026-12-15.md`. Non attribuire copertura alle altre X fino alla validazione di manifest e CSV. Una volta completata la matrice FSL, restano ancora le baseline originali, Exp2, Exp2.5 e la riconciliazione del protocollo journal. Non iniziare WP2–WP5 prima della chiusura WP1.

Aggiornare questo documento e `experiments/registry.csv` dopo ogni nuovo risultato fornito dall'utente.
