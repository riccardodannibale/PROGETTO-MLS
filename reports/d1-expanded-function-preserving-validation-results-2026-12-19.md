# WP2 — validazione estesa function-preserving D1 CNN: risultati

Data: 19 dicembre 2026  
Esito: **PASS — 300/300 controlli, zero fallimenti**  
Project commit al momento dell'esecuzione: `d7f27f216bc0002b6a616ed361e949319b548513323ed4ad5f891562ad1d2621`

## Disegno eseguito

- Coorte: candidato locale GHRP STL10 `stl10/dataset.pt`, 4.693 state_dict, non author-confirmed.
- 12 host: due root (`hyp_fix`, `hyp_rand`) × tre split GHRP (`trainset`, `valset`, `testset`) × due strati path-dropout (0, 0.5).
- Cinque seed di permutazione per host.
- Cinque trasformazioni per seed: `all_hidden`, `conv1_only`, `conv2_only`, `conv3_only`, `fc1_only`.
- Totale: 12 × 5 × 5 = 300 controlli.
- CPU, FP32, `eval()`; input sintetico deterministico (8,3,28,28); nessun training, nessun download, nessuna scrittura di checkpoint trasformati.

## Copertura dei 12 host

| # | Split | Root | Dropout path | Attivazione |
|---:|---|---|---:|---|
| 1 | train | hyp_fix | 0 | tanh |
| 2 | train | hyp_fix | 0.5 | tanh |
| 3 | train | hyp_rand | 0 | tanh |
| 4 | train | hyp_rand | 0.5 | tanh |
| 5 | validation | hyp_fix | 0 | relu |
| 6 | validation | hyp_fix | 0.5 | relu |
| 7 | validation | hyp_rand | 0 | relu |
| 8 | validation | hyp_rand | 0.5 | tanh |
| 9 | test | hyp_fix | 0 | tanh |
| 10 | test | hyp_fix | 0.5 | relu |
| 11 | test | hyp_rand | 0 | tanh |
| 12 | test | hyp_rand | 0.5 | gelu |

La selezione è il primo path ordinato per ogni cella root × split × dropout; è una copertura stratificata deterministica, non un campione casuale della popolazione. Le attivazioni effettivamente coperte dai 12 host sono tanh, ReLU e GELU.

## Risultati

| Controllo | Esito |
|---|---:|
| Verifiche previste | 300 |
| Verifiche completate | 300 |
| Fallimenti | 0 |
| Logits entro ATOL=1e-5, RTOL=1e-4 | 300/300 |
| Classi argmax identiche | 300/300 |
| Schema parametri invariato | 300/300 |
| Multinsieme globale bit-pattern float32 invariato | 300/300 |
| Inversa byte-exact | 300/300 |

Errore assoluto massimo riportato: `2.3841858e-06`, inferiore ad ATOL `1e-5`. SHA-256 del CSV locale: `990d9876f71f535de12c3d9018aa33cd6a1ac31b485d412d2c5f7f845ef49fb9`.

Artefatti locali dell'utente:
- CSV: `$HOME/mlsec-local/runs/d1_permutation_expanded_validation_20261219/permutation_checks.csv`
- Manifest: `$HOME/mlsec-local/runs/d1_permutation_expanded_validation_20261219/manifest.json`

Il CSV/manifest grezzo resta locale; il repository conserva questo riepilogo, il protocollo e l'hash. Lo script è `scripts/diagnostics/validate_d1_function_preserving_permutations_expanded.py`.

## Interpretazione e limiti

Il PASS estende la validazione implementativa a 12 host appartenenti ai tre split e ai due root. Per ogni trasformazione testata vengono conservati esattamente lo schema, il multinsieme dei bit-pattern dei parametri e la ricostruzione byte-per-byte tramite inversa; gli output restano entro la tolleranza FP32 fissata.

Non dimostra ancora che tutte le 4.693 reti siano state verificate, né valida tutte le permutazioni possibili, input STL10 reali, training mode, architetture MLP/ResNet o la rilevabilità di un payload. Il dataset resta una ricostruzione locale candidata. Questi limiti non impediscono di procedere con WP3/WP4 sulla coorte dichiarata.

## Decisione

**WP2 operator gate: PASS per la CNN small D1 candidata, sul disegno di 12 host × 5 seed × 5 trasformazioni.** WP1 resta chiuso con limitazioni. Il prossimo esperimento è WP3/H1: test non circolare della dipendenza tra contenuto dei neuroni e posizione nativa. Nessun detector va addestrato prima del benchmark benign-vs-stego WP4.
