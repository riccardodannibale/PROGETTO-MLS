# WP1 — protocol per l'audit dei 427 checkpoint esclusi

Data: 19 dicembre 2026  
GHRP source pinned: ModelZoos/ModelZooDataset efccaf3fc2e15dc55788f132d2341861be13312e

## Evidenza che motiva il controllo

La riconciliazione filesystem ha stabilito che tutte le 427 directory sorgente non presenti in stl10/dataset.pt dispongono di un file checkpoint epoch 50 nel formato zero-padded. Non sono quindi semplicemente assenti gli snapshot.

Il codice GHRP upstream definisce due filtri sui tensori dei layer selezionati:
- test_checkpoint_for_nan: cerca torch.isnan nei pesi e, se use_bias è True, nei bias;
- test_checkpoint_with_threshold: scarta il checkpoint se qualunque valore assoluto supera la soglia.

Il D1 candidate manifest registra:
- layer list [(0, conv2d), (3, conv2d), (6, conv2d), (9, fc), (11, fc)];
- use_bias=True;
- weight_threshold=5;
- epoch 50;
- mode checkpoint e task reconstruction.

## Audit mirato

scripts/diagnostics/audit_ghrp_excluded_checkpoint_filters.py:
- costruisce l'insieme dei path accettati nei tre split;
- individua solo le directory sorgente escluse;
- apre solo il file del checkpoint epoch 50 per ciascuna directory esclusa;
- invoca le due funzioni upstream originali di GHRP;
- classifica ogni checkpoint come nan_only, over_threshold_only, nan_and_over_threshold, passes_both_filters, load_error o filter_error.

Non apre i 4.693 checkpoint accettati, non esegue inferenza/forward pass, non vectorizza pesi, non lancia training e non scarica dati.

## Interpretazione da applicare all'output

- Se quasi tutti i 427 sono classificati da NaN e/o soglia, il conteggio 4.693 si spiega attraverso i filtri di validità del builder.
- Se alcuni passano entrambi i filtri, la loro esclusione richiede ulteriore audit: eventuali differenze di loader/checkpoint, altri problemi di deserializzazione o discrepanze tra il protocollo ricostruito e quello effettivo.
- Anche un match perfetto dei filtri dimostrerebbe la spiegazione del conteggio locale, ma non proverebbe da solo che la stessa popolazione/procedura fosse quella esatta della versione journal.

Nessun training è richiesto. WP1 resta aperto fino alla riconciliazione con la versione journal.
