# Stato complessivo del progetto MLS

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima gestionale aggiornata: circa 20% completato, circa 80% rimanente.**

È una stima orientativa ponderata per work package, non una metrica sperimentale. Pesi: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è stimato intorno al 40% dopo il completamento della griglia Exp1 FSL UB. Calcolo orientativo: 10% + (25% × 40%) = 20%. La percentuale sarà aggiornata di nuovo dopo il controllo dei CSV e la selezione delle attività WP1 che danno valore alla research question.

| Work package | Peso progetto | Stato | Completamento stimato |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica selettiva Model X-Ray | 25% | IN CORSO | ~40% |
| WP2 — validazione permutation function-preserving | 15% | DA INIZIARE | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

## Completato

### WP0
- Ambiente CPU e checkout upstream fissato.
- Audit sorgente e protocollo E0 documentati; preprint 2024 e versione journal 2026 tenuti distinti.
- Dataset GHRP STL10 sottoposto ad audit e ricostruzione D1 candidata costruita/validata.
- `dataset.pt` candidato e `weights.npy` generati con compiler upstream originale e validati.

### WP1 — stato aggiornato
- Percorso originale Exp1 FSL/OSL eseguito tramite codice upstream fissato.
- Driver project-side di process isolation: split NumPy verificati per worker, controlli CSV, manifest, wall time e peak RSS.
- **Exp1 FSL UB completato su tutte le 23 severità e 30 ripetizioni: 690 righe complessive.**
  - X=1: 30/30, run separato già registrato.
  - X=2…22: 126/126 worker validati, 630/630 righe; manifest `complete`; CSV SHA256 `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`.
  - X=23: 30/30, run separato già registrato.
- Report del nuovo risultato: `docs/exp1-fsl-ub-full-grid-30repeats-2026-12-18.md`.

## Cosa manca

### WP1 — replica selettiva, non replica integrale fine a sé stessa
1. Verifica indipendente dei tre CSV: hash, conteggi, repeat IDs, severità, `X_hat=X), valori finiti e riepiloghi centroid/1-NN per X. Non riportare metriche prima di questa analisi.
2. Riconciliare la provenienza definitiva D1: root esatte, politica epoch, popolazione e corrispondenza al protocollo journal 2026.
3. Auditare capacità e requisiti delle baseline e selezionare solo quelle necessarie per un confronto scientificamente informativo.
4. Eseguire una selezione mirata di Exp2 FamousCNN ID/OOD per verificare la generalizzazione, senza inseguire tutte le varianti se non aggiungono evidenza utile.
5. Considerare Exp2.5 MaleficNet come controllo opzionale, solo se la sua utilità giustifica il costo.
6. Riconciliare protocollo journal/preprint/codice e documentare le deviazioni.

### WP2–WP6 — contributo originale MLS
- WP2: definire e validare P1/P2/P3 permutation-only, preservazione della funzione, logits, accuracy, multiset e hash dei checkpoint.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: benchmark benign/stego appaiato, separazione per host/checkpoint e controlli anti-leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza host-clustered.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- L'obiettivo del progetto non è replicare ogni esperimento di Model X-Ray: WP1 deve fornire un riferimento credibile e proporzionato alla research question MLS.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- `MODELXRAY_PAYLOAD_FILE` era unset nei run FSL UB: payload pseudo-casuale predefinito, non payload reale.
- Il seed 0 e il driver preservano/verificano le selezioni NumPy train/test; TensorFlow initialization e RNG del payload non sono fissati, quindi non c'è riproducibilità bitwise completa.
- D1 resta candidata: hyp_fix+hyp_rand ed epoch 50 sono la ricostruzione meglio supportata, ma non confermata dagli autori.
- UB è configurato fino a 100 epoche con early stopping; numero effettivo di epoche non dimostrato dai log disponibili.
- Il successo del manifest X=2…22 certifica 126 worker e 630 righe validate. Le metriche aggregate non sono ancora state analizzate in questo aggiornamento.
- Artefatti grezzi, CSV e manifest restano localmente; nel repository si registrano report, configurazioni, hash e stato.

## Prossimo gate operativo

Prima analizzare in modo riproducibile i 690 record FSL UB e concludere il controllo D1. Poi scegliere le baseline minime e la replica FamousCNN che servono al confronto; MaleficNet rimane opzionale. WP1 non è ancora chiuso. Non iniziare WP2–WP5 prima della chiusura formale di WP1.
