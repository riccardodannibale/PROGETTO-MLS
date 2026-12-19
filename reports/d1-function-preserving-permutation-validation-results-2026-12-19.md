# WP2 — test preliminare delle trasformazioni function-preserving

Data: 19 dicembre 2026  
D1 candidate: 4.693 × 2.864 float32  
Upstream pinned: Model X-Ray a880e332f556fc71faf8d3753931005d5d019339  
GHRP source pinned: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e

## Output utente osservato

L'utente ha eseguito scripts/diagnostics/test_d1_function_preserving_permutations.py su quattro checkpoint rappresentativi, uno per ciascuna combinazione:
- hyp_fix / dropout 0;
- hyp_fix / dropout 0.5;
- hyp_rand / dropout 0;
- hyp_rand / dropout 0.5.

Per ogni checkpoint sono state testate cinque trasformazioni:
1. permutazione canali Conv1 con reindicizzazione degli ingressi di Conv2;
2. permutazione canali Conv2 con reindicizzazione degli ingressi di Conv3;
3. permutazione canali Conv3 con riordinamento dei blocchi FC1 corrispondenti al flatten NCHW (9 feature per canale);
4. permutazione neuroni FC1 con riindicizzazione delle colonne FC2;
5. combinazione di tutte e quattro le permutazioni.

Impostazioni:
- CPU;
- eval() / inference mode;
- input sintetici riproducibili, shape (8,3,28,28), seed 20261219;
- ATOL=1e-5, RTOL=1e-4;
- nessun training o apertura di checkpoint raw.

## Risultati

| Modello rappresentativo | Permutazioni | Max errore assoluto |
|---|---:|---:|
| hyp_fix, dropout 0, tanh | 5/5 pass | 9.54e-7 |
| hyp_fix, dropout 0.5, tanh | 5/5 pass | 4.77e-7 |
| hyp_rand, dropout 0, relu | 5/5 pass | 4.89e-9 |
| hyp_rand, dropout 0.5, tanh | 5/5 pass | 7.15e-7 |
| **Totale** | **20/20 pass** | **9.54e-7 massimo globale** |

Output complessivo:
- checks=20;
- failures=0;
- FUNCTION_PRESERVING_TEST=PASS.

## Interpretazione

Il test dimostra che l'operatore implementato preserva, entro la tolleranza numerica dichiarata, le uscite dei quattro modelli effettivamente caricati e della specifica CNN compatibile con le chiavi salvate nei loro state_dict.

Non dimostra ancora:
- l'equivalenza su tutti i 4.693 checkpoint;
- l'equivalenza per input reali STL10 (il test usa input sintetici);
- la validità di ogni permutazione possibile oltre alle permutazioni casuali testate;
- il comportamento in modalità training;
- che gli indici o la definizione architetturale siano identici alla versione del codice effettivamente usata durante il training originario.

In combinazione con l'audit dell'intera popolazione, che ha trovato una sola firma parametrica (indici [0,3,6,9,11], 2.864 parametri), il test dà una solida validazione implementativa iniziale per le quattro simmetrie nascoste considerate.

## Distinzione dal gate di riproducibilità WP1

Questo è un test matematico/implementativo delle trasformazioni function-preserving, non una replica di Model X-Ray, non un esperimento di rilevabilità steganografica e non un training di detector.

Il test non cambia lo stato del gate formale WP1: secondo docs/wp1-scope-reassessment-2026-12-18.md, E0-A/E0-B/E0-C richiedono ancora un go/no-go prima di attivare formalmente WP2. Il risultato viene registrato come WP2 operator validation / preparatory check, non come completamento o sblocco di WP2.

Nessun training, malware download o esecuzione è avvenuto.
