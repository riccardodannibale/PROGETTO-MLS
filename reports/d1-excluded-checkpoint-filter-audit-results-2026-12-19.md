# WP1 — esito dell'audit dei 427 checkpoint esclusi dal candidato D1

Data: 19 dicembre 2026  
GHRP source pinned: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e  
Model X-Ray upstream pinned: a880e332f556fc71faf8d3753931005d5d019339

## Risultato osservato dall'esecuzione locale

L'utente ha eseguito scripts/diagnostics/audit_ghrp_excluded_checkpoint_filters.py. Per ogni directory sorgente non inclusa in stl10/dataset.pt è stato aperto il solo checkpoint epoch 50 e sono state invocate le funzioni GHRP upstream originali:

- test_checkpoint_for_nan(checkpoint, layer_lst, use_bias)
- test_checkpoint_with_threshold(checkpoint, layer_lst, use_bias, threshold)

Configurazione verificata:
- layer list: [(0, conv2d), (3, conv2d), (6, conv2d), (9, fc), (11, fc)];
- use_bias=True;
- weight_threshold=5.0;
- epoch 50.

Output:

| Radice | NaN soltanto | Oltre soglia soltanto | Entrambe | Totale esclusi |
|---|---:|---:|---:|---:|
| hyp_fix | 1 | 219 | 0 | 220 |
| hyp_rand | 0 | 207 | 0 | 207 |
| **Totale** | **1** | **426** | **0** | **427** |

Non sono stati riportati load_error o filter_error. Non esiste alcun caso escluso che passa entrambi i filtri.

## Riconciliazione del conteggio

Le due radici contengono 2.560 trial directory ciascuna, per un totale di 5.120. Tutte le 427 directory escluse dispongono del file checkpoint epoch 50; le 427 esclusioni sono state classificate esattamente dai due filtri GHRP.

| Passaggio | Conteggio |
|---|---:|
| Directory sorgente hyp_fix + hyp_rand | 5.120 |
| Escluse per NaN | 1 |
| Escluse per abs(weight/bias) > 5 | 426 |
| **Record validi nel dataset candidato** | **4.693** |

4.693 / 5.120 = 91,6602% di retention; 427 / 5.120 = 8,3398% di esclusione.

La ripartizione tra gli split del dataset candidato rimane:
- train: 3.286 (1.632 hyp_fix; 1.654 hyp_rand);
- validation: 704 (344 hyp_fix; 360 hyp_rand);
- test: 703 (364 hyp_fix; 339 hyp_rand).

Tutti i 4.693 path salvati sono unici, hanno epoch 50, corrispondono a una directory sorgente e hanno il file checkpoint zero-padded presente.

## Conclusione consentita

Per la ricostruzione locale basata sulle due radici hyp_fix e hyp_rand, sull'epoch 50, sui cinque layer registrati, use_bias=True e threshold=5, il numero 4.693 è completamente spiegato dai filtri GHRP: un NaN e 426 casi oltre soglia.

Questo chiarisce la provenienza e la composizione del candidato locale. La differenza rispetto al commit upstream che documenta una compilazione author-side con shape (5000, 2864) non è ancora riconciliata: i filtri spiegano 5.120 -> 4.693 per i nostri input locali, ma non dimostrano quali input, directory, filtri o split abbiano prodotto i 5.000 dell'autore. Non è lecito affermare che il D1 locale sia identico al dataset journal usato dagli autori.

Il conteggio README "approximately 5,000" è compatibile come ordine di grandezza, ma la specifica shape author-side 5.000 e il candidato 4.693 restano distinti.

## Impatto su WP1

- La ricostruzione locale D1 non presenta più una perdita inspiegata di 427 righe.
- L'identità/equivalenza con l'esatto input author-side journal resta non dimostrata.
- E0-A resta NOT PASSED perché la replica FSL non è equivalente e presenta uno scarto ampio rispetto alla cache storica.
- WP1 resta OPEN / IN PROGRESS.
- WP2 resta BLOCKED finché WP1 non supera il go/no-go.

Nessun training, forward pass, download o accesso a campioni malware è stato eseguito in questo audit.
