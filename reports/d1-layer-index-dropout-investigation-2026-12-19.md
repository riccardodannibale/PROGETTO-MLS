# D1 — indagine sugli indici dei layer e sul dropout

Data: 19 dicembre 2026  
Candidate: stl10/dataset.pt, 4.693 records  
GHRP source: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e  
Model X-Ray source pinned: a880e332f556fc71faf8d3753931005d5d019339

## Risultato dell'audit dei path

L'utente ha eseguito audit_d1_candidate_architecture_configs.py. La configurazione path-encoded model::dropout tra i 4.693 record è:
- dropout=0: 2.369
- dropout=0.5: 2.324

Per radice:
- hyp_fix: dropout=0: 1.185; dropout=0.5: 1.155
- hyp_rand: dropout=0: 1.184; dropout=0.5: 1.169

Per split:
- train: dropout=0: 1.648; dropout=0.5: 1.638
- validation: dropout=0: 368; dropout=0.5: 336
- test: dropout=0: 353; dropout=0.5: 350

## Perché serve un controllo ulteriore

La CNN GHRP del codice pubblico appende nn.Dropout alla ModuleList quando dropout > 0. In quel codice, per dropout=0 i layer parametrizzati sono ai moduli [0,3,6,9,11]. Per dropout>0, la presenza dei moduli dropout sposta i layer parametrizzati ai moduli [0,4,8,11,14].

Il loader GHRP e il manifest candidato riportano invece layer list fissa [0,3,6,9,11]. Se il codice della CNN che ha generato i checkpoint applicava esattamente questo schema, per i modelli dropout=0.5 la lista fissa non selezionerebbe gli stessi cinque layer e il vettore dovrebbe avere larghezza diversa. Il fatto che la cache contenga shape (4693,2864) rende necessario verificare i key effettivamente contenuti nei checkpoint serializzati.

Non inferire la semantica dei layer soltanto dalla configurazione codificata nel nome del trial. Possibili spiegazioni includono differenze tra versioni del modello, schema effettivo del checkpoint o semantica del parametro path.

## Controllo preparato

scripts/diagnostics/inspect_d1_checkpoint_layer_indices.py ispeziona un esempio per ogni combinazione:
- hyp_fix / dropout 0
- hyp_fix / dropout 0.5
- hyp_rand / dropout 0
- hyp_rand / dropout 0.5

Per gli oggetti checkpoint già serializzati in dataset.pt, stampa soltanto:
- gli indici module_list che hanno weight/bias;
- le shape dei parametri per gli indici 0..15;
- quanti parametri non vuoti sono selezionati dalla lista [0,3,6,9,11].

Non apre i checkpoint grezzi, non fa forward pass, non vectorizza l'intera popolazione e non esegue training.

## Stato

La corrispondenza esatta weights.npy ↔ dataset.pt resta verificata, ma non prova che i 2.864 valori corrispondano semanticamente ai cinque layer intesi per entrambe le configurazioni dropout. Non iniziare WP2 permutation coding finché il controllo degli indici non è risolto.
