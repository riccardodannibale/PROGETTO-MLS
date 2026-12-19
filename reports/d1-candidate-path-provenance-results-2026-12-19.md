# WP1 — risultati dell'audit di provenienza dei path del candidato D1

Data: 19 dicembre 2026  
Dataset: $HOME/data/modelxray/ghrp_zoos/stl10/dataset.pt  
Upstream pinned: ModelXRay a880e332f556fc71faf8d3753931005d5d019339

## Risultato osservato

L'utente ha eseguito scripts/diagnostics/audit_ghrp_candidate_path_provenance.py. Il report ha verificato per ogni split:

- numero record = numero path salvati = numero epoch salvati;
- nessun path duplicato;
- ogni record è associato all'epoch 50;
- tutti i path conservati hanno il checkpoint zero-padded checkpoint_000050/checkpoints presente sul filesystem.

Conteggi per split e radice:

| Split | hyp_fix | hyp_rand | Totale |
|---|---:|---:|---:|
| train | 1.632 | 1.654 | 3.286 |
| validation | 344 | 360 | 704 |
| test | 364 | 339 | 703 |
| **Totale** | **2.340** | **2.353** | **4.693** |

Il precedente audit delle directory sorgente aveva contato 2.560 directory per ciascuna radice (5.120 complessive). Se questi universi di directory sono gli stessi usati per costruire il candidato, il confronto descrittivo è:

| Radice | Directory sorgente | Record conservati | Differenza |
|---|---:|---:|---:|
| hyp_fix | 2.560 | 2.340 | 220 |
| hyp_rand | 2.560 | 2.353 | 207 |
| **Totale** | **5.120** | **4.693** | **427** |

Retention complessiva: 4.693 / 5.120 = 91,6602%. Differenza: 8,3398%.

## Interpretazione rigorosa

È confermato che il dataset aggregato locale contiene 4.693 percorsi unici e validi secondo i controlli applicati in fase di costruzione, tutti associati a checkpoint epoch 50 ancora presenti.

Non è ancora confermato perché le altre 427 directory non compaiano nel dataset. Le cause possibili da separare sono:
1. directory senza checkpoint epoch 50 nel formato atteso;
2. checkpoint epoch 50 presente ma escluso da controlli NaN / weight threshold o altro filtro del builder;
3. differenza tra l'universo di directory censito in precedenza e quello effettivamente passato al builder.

Il dato README "approximately 5,000 models" potrebbe essere un arrotondamento del totale di 5.120 directory sorgente, anziché il numero di checkpoint sopravvissuti ai filtri. È una spiegazione plausibile, non dimostrata: il testo pubblico non chiarisce l'unità precisa del conteggio.

## Prossimo controllo a basso costo

Confrontare l'elenco completo delle directory immediate delle due radici con i path già registrati in stl10/dataset.pt. Per ogni directory non inclusa, controllare soltanto la presenza di:
- checkpoint_50/checkpoints
- checkpoint_000050/checkpoints

Non aprire i checkpoint. Questo separa le directory senza snapshot epoch 50 da quelle che hanno uno snapshot ma non sono entrate nel candidato. Solo se restano casi della seconda categoria servirà un audit mirato dei controlli NaN/soglia sui checkpoint esclusi.

## Stato

- WP1 OPEN / IN PROGRESS.
- E0-A NOT PASSED.
- WP2 BLOCKED pending WP1 go/no-go.
- Nessun training o download avviato.
