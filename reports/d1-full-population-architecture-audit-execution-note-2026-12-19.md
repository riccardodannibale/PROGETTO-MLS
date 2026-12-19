# D1 — nota sull'esecuzione dell'audit architetturale globale e correzione

Data: 19 dicembre 2026

## Primo output osservato

L'utente ha eseguito scripts/diagnostics/audit_d1_checkpoint_architecture_full_population.py.

Prima dell'errore nel formatter, il processo ha completato la scansione dei tre split e ha stampato:
- trainset: 3.286 paths / 3.286 stored state_dicts;
- valset: 704 / 704;
- testset: 703 / 703;
- TOTAL_RECORDS 4693;
- PATH_STATE_DICT_ALIGNMENT_WARNINGS 0;
- UNIQUE_STATE_DICT_SIGNATURES 1.

La prima versione dello script accumulava per ogni record la sola componente entries della firma (le chiavi dei tensori parametrizzati, le shape e i dtype), ma successivamente tentava di decodificarla come se fosse la tupla completa di quattro componenti. La scansione dei dati era già terminata; il crash è avvenuto durante la stampa del primo gruppo.

L'output UNIQUE_STATE_DICT_SIGNATURES 1 della prima esecuzione indica una sola firma di chiavi/shape/dtype parametrizzate su tutti i 4.693 state_dict. La versione corretta conserva esplicitamente la firma completa:
- entries;
- indici dei moduli;
- numero totale di parametri;
- chiavi module_list inattese.

## Fix

Il file scripts/diagnostics/audit_d1_checkpoint_architecture_full_population.py è stato corretto con commit 0763d669022a260e9192acdc3a8c9207ed0869e757e34e8fd9b6dcd991df5f72.

La nuova versione:
- memorizza la firma completa invece della sola lista entries;
- conta esplicitamente i record non canonici per ogni gruppo;
- non usa più chiavi sentinel a conteggio zero nella Counter;
- stampa il numero dei parametri e l'elenco completo di chiavi/shape per ogni gruppo;
- legge params.json di al massimo un rappresentante per gruppo.

Nessun dato è stato modificato e nessun training è stato eseguito. Serve una seconda esecuzione dello script corretto per produrre il report completo, compresi i parametri dropout letti dai params.json.
