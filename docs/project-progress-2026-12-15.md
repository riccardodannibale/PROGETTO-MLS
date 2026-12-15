# Stato complessivo del progetto MLS

Data aggiornamento: 15 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima di lavoro completato: circa 15%. Stima di lavoro rimanente: circa 85%.**

È una stima gestionale per work package, non una metrica sperimentale. Pesi assegnati in base al carico pianificato: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è stimato al 20% del proprio carico (contributo ponderato 5 punti percentuali); WP2–WP6 non sono ancora iniziati. Ne deriva 10% + 5% = 15% completato.

| Work package | Peso progetto | Stato | Completamento stimato del WP |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica originale Model X-Ray | 25% | IN CORSO | 20% |
| WP2 — validazione permutation function-preserving | 15% | DA INIZIARE | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

Il restante 85% non significa che manchino soltanto rifiniture: la maggior parte degli esperimenti scientifici MLS (WP2–WP5) e la parte sostanziale della replica originale (WP1) devono ancora essere svolti.

## Cosa è stato completato

### WP0
- Ambiente CPU riproducibile e checkout upstream pinned verificati.
- Audit sorgente e protocollo E0 documentati; differenze tra preprint 2024 e versione journal 2026 mantenute separate.
- Acquisizione/audit dati GHRP STL10 e ricostruzione candidata D1 registrati.
- `dataset.pt` candidato costruito e validato; `weights.npy` generato con il compiler upstream originale e validato.
- Limite di provenienza ancora aperto: scelta hyp_fix+hyp_rand e singolo epoch 50 è la ricostruzione meglio supportata, ma non confermata dagli autori.

### WP1 — avanzamento parziale
- Percorso FSL OSL originale eseguito in smoke test ES e pilot UB su CPU.
- Sweep UB monoprocesso tentato: OOM durante il run X=1…23; il CSV parziale includeva soltanto X=1…18. X=19…23 sono stati poi eseguiti isolatamente e consolidati in un pilot repeat-0.
- Pilot X=23 da 3, 5 e 10 repeat completati in singolo processo (quest'ultimo con picco RSS circa 5.68 GiB).
- Driver project-side di process isolation aggiunto: conserva e verifica gli split NumPy del runner originale per repeat/chunk, registra peak RSS, tempi, CSV e manifest.
- Pilot process-isolated X=23 completati:
  - 2 repeat, chunk 1: PASS; due worker; peak RSS circa 2.08–2.15 GiB.
  - 6 repeat, chunk 3: PASS; due worker; peak RSS circa 2.97–2.99 GiB.
  - 5 repeat, chunk 5: PASS; un worker; peak RSS circa 3.52 GiB.
- Il driver valida gli hash degli indici train/test e le righe CSV. I risultati numerici centroid/1-NN non sono stati comunicati per gli ultimi due pilot e non vanno inventati.

## Cosa manca

### WP1 — chiusura replica originale
1. Risolvere o dichiarare formalmente la provenienza definitiva D1: root esatte, politica epoch, popolazione e corrispondenza alla versione journal.
2. Portare a termine Exp1 FSL nel protocollo originale (30 repeat × X=1…23, quando possibile con schedule process-isolated), con log completi e metriche.
3. Eseguire e validare le baseline originali B1/B3/B4–B7 richieste dal protocollo, dopo l'audit dei requisiti di campionamento.
4. Eseguire Exp2 FamousCNN ID/OOD (OSL; SRNet se sostenibile; OML e AL secondo protocollo).
5. Eseguire Exp2.5 MaleficNet OOD.
6. Riconciliare le differenze tra codice/preprint e versione journal, senza presentare i pilot come replica completata.

### WP2–WP6 — produzione sperimentale MLS
- WP2: definire e validare P1/P2/P3 permutation-only, preservazione della funzione, logits, accuracy, multiset e hash dei checkpoint.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: costruire benchmark benign/stego appaiato, con separazione per host/checkpoint e senza leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0.1%, intervalli di confidenza raggruppati per host.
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

Il chunk-size 5 è passato su X=23. Prima di ampliare il lavoro, verificare una schedule completa da 30 repeat sul solo X=23, articolata in sei worker sequenziali da cinque repeat, con audit degli hash, esatta copertura repeat 0–29, metriche finite e RAM. Solo dopo decidere come estendere alle altre severità. Non lanciare direttamente il grid 30 × 23 senza questa verifica.

Aggiornare questo documento e `experiments/registry.csv` dopo ogni nuovo risultato fornito dall'utente.
