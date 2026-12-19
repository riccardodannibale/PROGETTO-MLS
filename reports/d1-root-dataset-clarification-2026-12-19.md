# WP1 — chiarimento sulla natura dei due dataset GHRP sorgente

Data: 19 dicembre 2026  
Upstream pinned: ModelXRay a880e332f556fc71faf8d3753931005d5d019339

## Risultato dell'ispezione strutturale

L'ispezione locale di:

- tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt
- tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt

ha mostrato per entrambi:

- root object: dict con chiavi trainset, valset, testset, dataset_seed;
- trainset: torch.utils.data.TensorDataset, len 4.200;
- valset: torch.utils.data.TensorDataset, len 800;
- testset: torch.utils.data.TensorDataset, len 8.000;
- ciascun TensorDataset espone una tupla di due tensori; il primo tensore ha shape rispettivamente (4200, 3, 28, 28), (800, 3, 28, 28) e (8000, 3, 28, 28), dtype float32.

Il totale 13.000 per file è quindi il numero di esempi contenuti nel dataset TensorDataset (verosimilmente dati immagine e relativo secondo tensore/target), non il numero di checkpoint o di modelli distinti. Non va confrontato direttamente con i 4.693 record di ModelZooDataset in stl10/dataset.pt.

La shape del secondo tensore e il valore di dataset_seed non sono stati stampati dal diagnostico corrente; non si assume qui il loro contenuto preciso.

## Conseguenza per la ricostruzione D1

I due file specifici per radice sono dataset di input associati alle popolazioni di esperimenti, non inventari di checkpoint da sommare per ottenere il numero di modelli. Il dato utile per la popolazione di checkpoint resta quello di stl10/dataset.pt:

- train: 3.286 record;
- validation: 704;
- test: 703;
- totale: 4.693;
- ogni record salvato è riferito all'epoch 50;
- ogni split ha lo stesso numero di percorsi salvati e record.

Il conteggio 4.693 coincide con il numero di righe di weights.npy, ma il conteggio non prova da solo l'identità tensoriale riga-per-riga.

## Prossimo controllo mirato

Ispezionare solo i metadati paths e epochs in stl10/dataset.pt:
- quanti checkpoint inclusi provengono da ciascuna radice (hyp_fix e hyp_rand), per split;
- quanti percorsi sono unici o duplicati;
- se i percorsi salvati corrispondono ancora a directory locali e se è presente il file checkpoint_50/checkpoints (o la variante zero-padded).

Non aprire né deserializzare i singoli checkpoint. Questo conteggio può chiarire il lineage della popolazione conservata e quantificare la selezione rispetto alle 5.120 directory sorgente già censite.

## Stato

- WP1 OPEN / IN PROGRESS.
- E0-A NOT PASSED.
- WP2 BLOCKED pending WP1 go/no-go.
- Nessun training, download o accesso a campioni malware in questa ispezione.
