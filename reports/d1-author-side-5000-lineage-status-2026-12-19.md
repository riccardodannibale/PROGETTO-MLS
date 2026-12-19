# WP1 — stato della provenienza D1 author-side da 5.000 righe

Data: 19 dicembre 2026  
Model X-Ray upstream pinned: a880e332f556fc71faf8d3753931005d5d019339  
GHRP loader source: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e

## Evidenza author-side disponibile

Il commit upstream Model X-Ray 6372cb7606e02c0f964721df430b7274d5ef7fe (4 maggio 2026), intitolato "Verify: end-to-end smoke test passes; fix two bugs found", registra:
- zoo STL10 GHRP sul laboratorio autore in /mnt/exdisk1/danielg/model_zoos/hyper_representations;
- esecuzione di scripts/data_creation/01_create_scz_stl10.py;
- compilazione di weights.npy con shape (5000, 2864) in circa 8 secondi.

Questa è evidenza diretta di una compilazione author-side da 5.000 righe nel loro ambiente di laboratorio. Il commit, tuttavia, non riporta:
- SHA256/MD5 del weights.npy;
- hash o dimensione del stl10/dataset.pt di input;
- manifest dei path/modelli inclusi;
- elenco delle radici GHRP passate al builder;
- epoch_lst;
- layer list, use_bias, weight_threshold del processo che ha creato quel preciso dataset.pt;
- comando/notebook con cui è stato prodotto il singolo stl10/dataset.pt.

Il commit prova quindi la shape osservata nel test end-to-end, non la provenienza completa né l'identità della popolazione journal.

## Vincolo del codice pubblico

Nel commit pinned:
- 01_create_scz_stl10.py chiama soltanto compile_mz_weights("stl10");
- compile_mz_weights legge MODELXRAY_GHRP_DIR/stl10/dataset.pt;
- concatena i vettori nell'ordine trainset, testset, valset;
- download_zoos.sh scarica ed estrae i tre archivi raw stl_small_hyp_fix, stl_small_hyp_rand, stl_small_seed, ma non crea stl10/dataset.pt.

Il passaggio che costruisce il singolo dataset.pt richiesto da compile_mz_weights a partire dagli archivi raw o dai dataset GHRP preprocessed separati non è documentato nel percorso end-to-end pubblico. Questo è il principale gap riproducibile per ricostruire il conteggio author-side.

## Candidato locale: stato dopo audit dei 427 esclusi

Il candidato locale deriva da 5.120 trial directory (2.560 hyp_fix + 2.560 hyp_rand), epoch 50, layer [0,3,6,9,11], use_bias=True, threshold 5. I 427 checkpoint non inclusi sono stati verificati con gli helper GHRP originali:
- 1 checkpoint escluso per NaN;
- 426 checkpoint esclusi perché almeno un peso/bias selezionato ha valore assoluto > 5;
- tutti i 427 avevano un file checkpoint epoch 50 presente;
- non ci sono overlap, load_error o filter_error.

Quindi il candidato contiene esattamente 4.693 record ed è internamente riconciliato con i filtri locali. Rimane distinto dal file author-side da 5.000 righe.

## Prossimo controllo interno, senza training

Prima di congelare definitivamente la cache locale, il progetto aggiunge scripts/diagnostics/verify_d1_weights_cache_identity.py. Questo controlla che weights.npy coincida bit-per-bit con la vectorizzazione di stl10/dataset.pt nell'ordine effettivo del loader Model X-Ray: trainset, testset, valset.

Questo controllo non risolve il delta author-side di 307 righe. Serve a stabilire che il nostro cache file non introduca un'ulteriore discrepanza interna.

## Decisione

- Mantenere il D1 locale come **candidate journal-era reconstruction, internally reconciled**.
- Non aggiungere artificialmente 307 righe né rilassare la soglia per inseguire la shape 5.000.
- Non scaricare i dataset GHRP preprocessati multi-GB finché non è identificato quale file/versione/epoch list corrisponda esattamente al dataset.pt usato dagli autori.
- D1 provenance: substantially narrowed but not exact-author-confirmed.
- WP1 OPEN / IN PROGRESS; E0-A NOT PASSED; WP2 BLOCKED.
- Nessun nuovo training necessario per questa verifica.
