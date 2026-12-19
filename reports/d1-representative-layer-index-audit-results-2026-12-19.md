# D1 — risultati dell'ispezione dei quattro checkpoint rappresentativi

Data: 19 dicembre 2026  
Candidate: stl10/dataset.pt  
GHRP source pinned: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e

## Osservazione

L'utente ha eseguito scripts/diagnostics/inspect_d1_checkpoint_layer_indices.py su quattro state_dict già contenuti nel dataset preprocessato:
- hyp_fix, path dropout=0;
- hyp_fix, path dropout=0.5;
- hyp_rand, path dropout=0;
- hyp_rand, path dropout=0.5.

In tutti e quattro i casi, i parametri serializzati sono esattamente agli indici:
[0, 3, 6, 9, 11].

Le shape osservate sono identiche:
- module_list.0.weight (8,3,5,5), bias (8,)
- module_list.3.weight (6,8,5,5), bias (6,)
- module_list.6.weight (4,6,2,2), bias (4,)
- module_list.9.weight (20,36), bias (20,)
- module_list.11.weight (10,20), bias (10,)

Totale parametri selezionati: 2.864 in ogni esempio.

La stessa struttura è stata osservata nei quattro esempi, inclusi quelli i cui path codificano model::dropout=0.5. Non è stato osservato lo slittamento agli indici [0,4,8,11,14] previsto dalla lettura statica della definizione CNN che condizionalmente inserisce nn.Dropout nella ModuleList.

## Interpretazione corretta

L'osservazione diretta dei quattro state_dict è più specifica del solo ragionamento sulla definizione di classe: nei checkpoint preprocessati esaminati, i parametri sono effettivamente nominati e salvati agli indici [0,3,6,9,11], anche per i trial con path dropout=0.5.

Quindi non è corretto concludere, sulla sola base dell'iperparametro nel nome del path e del costruttore CNN corrente, che i checkpoint dropout=0.5 abbiano i layer spostati. Rimane una discrepanza da spiegare tra:
- il codice sorgente CNN pubblicato, che inserisce nn.Dropout nella ModuleList quando dropout > 0;
- i nomi/config di trial che indicano dropout=0.5;
- gli state_dict serializzati che, nei quattro esempi, presentano gli stessi indici e shape del gruppo dropout=0.

Cause plausibili da distinguere: diversa versione della definizione del modello al momento del training, parametro dropout salvato nel nome ma non applicato al modello effettivamente istanziato, oppure un'altra differenza di codice/configurazione. Non viene scelta una causa senza evidenza.

## Prossimo controllo

Verificare su tutti i 4.693 state_dict già presenti in dataset.pt che la firma di parametri (chiavi, indici, shape, dtype e numero elementi) sia uniforme tra dropout=0 e dropout=0.5, e leggere params.json per un rappresentante di ciascuna combinazione radice/dropout.

Script: scripts/diagnostics/audit_d1_checkpoint_architecture_full_population.py

Lo script non apre i checkpoint grezzi, non stampa valori dei pesi, non esegue forward pass e non lancia training. Serve a verificare la consistenza dell'intera popolazione prima di progettare gli esperimenti di permutazione.

Nessun training è stato eseguito.
