# WP3 / H1 — risultati dell'audit contenuto-posizione

Data esecuzione: 19 dicembre 2026  
Stato: **COMPLETATO — risultato positivo su tutti gli otto test primari**

## Domanda e perimetro

Si è testato se la posizione nativa di un neurone nascosto sia predicibile da una firma del suo contenuto, su host checkpoint mai visti durante il fit. La firma usa i valori dei pesi entranti ordinati, i valori dei pesi uscenti del consumer ordinati e il bias; non include l'indice nativo né l'identità dell'host. La costruzione riduce il confondimento da riordino delle unità negli assi vicini.

La coorte è la ricostruzione candidata D1 GHRP STL10 (4.693 state_dict), internamente coerente ma non author-confirmed. Split GHRP host-disjoint: train 3.286 host, validation 704, test primario 703. Nessun host compare in più split.

## Metodo

- Layer: conv1 (width 8), conv2 (width 6), conv3 (width 4), fc1 (width 20).
- Probe lineare: StandardScaler + LogisticRegression.
- Probe non lineare: HistGradientBoostingClassifier con iperparametri fissati nel protocollo/script.
- Top-1 position accuracy è la metrica primaria; chance = 1/width.
- Null: 1.000 permutazioni Monte Carlo delle etichette di posizione indipendenti entro ciascun host del test set.
- Incertezza: bootstrap cluster per host, 2.000 repliche, IC 95%.
- Otto confronti primari (4 layer × 2 probe); correzione Holm prevista dal protocollo.
- Nessun training di detector steganografico, nessuna modifica o scrittura di checkpoint.

## Risultati sul test set

| Layer | Probe | Validation top-1 | Test top-1 | Chance | Bootstrap 95% CI | Null 95% | p empirico |
|---|---|---:|---:|---:|---:|---:|---:|
| conv1 | Logistic | 0,2145 | **0,2043** | 0,1250 | [0,1876; 0,2216] | 0,1318 | 0,000999 |
| conv1 | HistGradientBoosting | 0,2601 | **0,2621** | 0,1250 | [0,2425; 0,2831] | 0,1323 | 0,000999 |
| conv2 | Logistic | 0,2427 | **0,2477** | 0,1667 | [0,2319; 0,2646] | 0,1752 | 0,000999 |
| conv2 | HistGradientBoosting | 0,3007 | **0,2888** | 0,1667 | [0,2700; 0,3094] | 0,1766 | 0,000999 |
| conv3 | Logistic | 0,3402 | **0,3499** | 0,2500 | [0,3307; 0,3684] | 0,2632 | 0,000999 |
| conv3 | HistGradientBoosting | 0,3540 | **0,3748** | 0,2500 | [0,3524; 0,3962] | 0,2632 | 0,000999 |
| fc1 | Logistic | 0,0915 | **0,0896** | 0,0500 | [0,0828; 0,0967] | 0,0531 | 0,000999 |
| fc1 | HistGradientBoosting | 0,2094 | **0,1963** | 0,0500 | [0,1762; 0,2159] | 0,0531 | 0,000999 |

Tutti gli otto p-value empirici riportati sono 0,000999, il minimo risolvibile con 1.000 permutazioni usando la correzione Monte Carlo (1/(1000+1)). Anche il limite conservativo di Bonferroni per otto test è 8 × 0,000999 = 0,007992; pertanto tutti gli otto risultati restano significativi a α = 0,05 anche dopo una correzione familiare conservativa. Il protocollo richiede Holm; il CSV completo conserva la colonna di p-value aggiustato. Il log terminale ricevuto non mostra tale colonna e il valore corretto non viene ricopiato separatamente in questa tabella.

## Interpretazione

**H1 riceve supporto positivo per tutti e quattro i layer e per entrambi i probe.** La posizione nativa è predicibile cross-host dalla firma content-only definita nel protocollo, con accuracy top-1 sopra la chance e sopra il 95° percentile del null entro-host. Il risultato è presente sia con un probe lineare sia con uno non lineare; l'entità del segnale varia per layer.

Il segnale più alto in valore assoluto è nel conv3 (34,99% lineare; 37,48% non lineare, chance 25%). Anche il layer fc1, pur avendo accuracy assolute più basse, è nettamente sopra la sua chance del 5%. Non si aggregano le accuracy tra layer perché le larghezze e quindi le chance differiscono.

Questo risultato non prova che l'ordine nativo sia interamente ricostruibile, né che un detector sappia distinguere una codifica steganografica da una permutazione benigna. Mostra soltanto che la famiglia di firme e probe pre-registrata contiene informazione predittiva sulla posizione nativa nella coorte D1 candidata.

## Limiti e dati non ancora analizzati

- La coorte è una ricostruzione candidata locale, non una popolazione author-confirmed del paper.
- La firma ordina separatamente i valori entranti/uscenti e perde la corrispondenza tra singole connessioni; può quindi non catturare segnali coordinati o dipendenti dalle coordinate.
- Il log console condiviso riporta la top-1; le metriche top-3 sono salvate nel CSV ma non sono riportate qui perché il relativo contenuto non è stato condiviso.
- Il CSV per-host e il manifest sono stati generati localmente; i risultati per sottogruppi root/dropout/attivazione non sono ancora stati esaminati.
- I risultati riguardano solo D1 small CNN e non si estendono automaticamente a MLP, ResNet o altre coorti.

## Provenienza dell'esecuzione

- Script: scripts/diagnostics/audit_d1_native_order_content_prediction.py
- Protocollo: docs/wp3-native-order-content-prediction-protocol-2026-12-19.md
- Output: $HOME/mlsec-local/runs/wp3_native_order_audit_20261219/
- Metriche CSV SHA-256: 68d4e3c013a04d5481e555096131335c588931a0b02d0f8123a735bd9b14a68e
- CSV metriche: wp3_probe_metrics.csv
- CSV host: wp3_test_host_metrics.csv
- Manifest: manifest.json
- Esecuzione riportata dall'utente: compilazione Python e script completati senza errori visibili nel log.

## Decisione di avanzamento

WP3/H1 è completato con esito positivo. Si passa a WP4: progettazione e costruzione del dataset benign-vs-stego appaiato per host. Nessun detector va addestrato finché il benchmark non è costruito e superato dai controlli anti-leakage e dalla baseline permutation-invariant.