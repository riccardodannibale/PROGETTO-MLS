# WP1 — ispezione metadati dei dataset GHRP locali

Data: 19 dicembre 2026  
Repository: riccardodannibale/PROGETTO-MLS  
Model X-Ray upstream pinned: a880e332f556fc71faf8d3753931005d5d019339

## Scopo

Verificare la struttura dei file .pt locali utili alla ricostruzione D1, senza vectorizzare i pesi, avviare training o scaricare altri dati.

## Ambiente

- Python: $HOME/mlsec-local/venvs/modelxray/bin/python
- PyTorch: 2.4.0+cu121
- Modulo personalizzato necessario alla deserializzazione di stl10/dataset.pt: $HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp/checkpoints_to_datasets
- L'ispezione è stata eseguita con PYTHONPATH impostato a quella directory. Nessun pacchetto è stato installato.

## Output osservato

I due file di origine sono stati caricati correttamente:

| File locale | Split train | Split validation | Split test | Totale |
|---|---:|---:|---:|---:|
| tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt | 4.200 | 800 | 8.000 | 13.000 |
| tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt | 4.200 | 800 | 8.000 | 13.000 |

Per questi due file, l'ispezione non ha trovato attributi paths o epochs negli oggetti split: il diagnostico mostra paths=0 e epochs=[not recorded]. Questo significa soltanto che tali metadati non sono esposti tramite gli attributi consultati dallo script; non dimostra che i dataset siano privi di provenienza o che i 13.000 record corrispondano a 13.000 trial distinti.

Il file aggregato/candidato è stato caricato dopo aver reso disponibile il modulo GHRP:

| File locale | Split | Record | Percorsi | Epoch |
|---|---|---:|---:|---:|
| stl10/dataset.pt | train | 3.286 | 3.286 | 50 per tutti |
| stl10/dataset.pt | validation | 704 | 704 | 50 per tutti |
| stl10/dataset.pt | test | 703 | 703 | 50 per tutti |
| **Totale** | | **4.693** | **4.693** | **50** |

Il totale coincide con il numero di righe di weights.npy, già verificato come shape (4693, 2864).

## Interpretazione

1. Il candidato stl10/dataset.pt è composto da 4.693 record validi, tutti associati all'epoch 50, suddivisi 3.286/704/703.
2. La corrispondenza numerica tra 4.693 record nel file .pt e 4.693 righe in weights.npy è coerente con la pipeline locale. Questo controllo di conteggio, da solo, non prova l'identità elemento-per-elemento o l'ordine delle righe tra i due file.
3. I due file .pt specifici per radice riportano ciascuno 13.000 elementi totali. Non vanno sommati o confrontati direttamente con i 4.693 record del dataset candidato: split e unità di conteggio non sono ancora riconciliati. I loro attributi paths/epochs non sono stati rilevati dal diagnostico corrente.
4. La selezione dell'epoch 50 è confermata per il dataset aggregato locale, ma non è ancora provato che coincida con la precisa selezione usata dagli autori per la versione journal.

## Limiti e prossima verifica

Non sono stati vectorizzati checkpoint o pesi, scaricati nuovi dataset, avviati training o sweep, né eseguiti campioni malware.

La prossima verifica a basso costo è ispezionare soltanto la struttura degli oggetti contenuti nei due .pt sorgente (tipo concreto, nomi degli attributi, forma e numero degli elementi nei campi già serializzati), senza stampare tensori o leggere checkpoint grezzi. Serve a capire cosa rappresentino i loro conteggi 13.000 e se sia possibile ricostruire il lineage dei 4.693 record senza scaricare gli archivi Zenodo multi-gigabyte.

## Stato

- WP0: complete.
- WP1: **OPEN / IN PROGRESS**.
- E0-A: **NOT PASSED** (690-run non paper-equivalent).
- E0-B: blocked by unavailable D2/D4.
- E0-C: descriptive cache audit complete; not a paired baseline experiment.
- WP2: **BLOCKED** pending WP1 go/no-go.
- WP3–WP6: not started.

Nessun training è stato lanciato in questa verifica.
