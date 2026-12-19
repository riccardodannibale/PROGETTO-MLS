# WP5B — risultati del detector position-sensitive

Data esecuzione: 19 dicembre 2026  
Stato: **COMPLETATO — primo detector learned su tensori raw, host-held-out**

## Setup verificato

- Coorte: D1 GHRP STL10 candidata, 4.693 host e 2.864 parametri per checkpoint; ricostruzione non author-confirmed.
- Manifest WP4B/WP4C: controlli di integrità incrociati e PASS prima del caricamento dei checkpoint.
- Split: 3.286 host train, 704 validation e 703 test, host-disjoint.
- Per ogni host e capacità: 10 coppie benign/stego; classi bilanciate.
- Detector separato per 16/32/64/90 bit: SGD logistic con loss log_loss, L2 alpha=1e-4, tre epoche, batch di 32 host; scaler StandardScaler fit esclusivamente sul train.
- Feature: solo 2.864 valori float32 grezzi, concatenati in ordine fisso dei tensori dello state_dict. Rango, payload, ID host/coppia, seed, path, split e metadati generativi esclusi dall'estimatore.
- Varianti materializzate soltanto in memoria; nessun checkpoint modificato scritto su disco.

## Risultati

| Payload | AUROC validation | AUPRC validation | AUROC test | AUPRC test | TPR @ FPR 1% | TPR @ FPR 0,1% |
|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 0,7832 | 0,7724 | **0,7815** | **0,7782** | 0,0962 | 0,0477 |
| 32 bit | 0,7359 | 0,7259 | **0,7278** | **0,7274** | 0,0856 | 0,0410 |
| 64 bit | 0,4997 | 0,5010 | **0,4960** | **0,4971** | 0,0073 | 0,0006 |
| 90 bit | 0,4965 | 0,4970 | **0,4967** | **0,4985** | 0,0100 | 0,0014 |

Test set: 703 host, 7.030 coppie per capacità, quindi 7.030 esempi per classe e capacità. Il riferimento permutation-invariant è AUROC=AUPRC=0,5.

## Lettura scientifica

Il detector lineare distingue le permutazioni stego da quelle benigne meglio del caso per i payload da 16 e 32 bit, con AUROC test rispettivamente 0,7815 e 0,7278. Il segnale generalizza a host mai usati nel fit. La detection resta parziale ai bassi FPR: i punti ROC riportano TPR 9,62%/4,77% per 16 bit e 8,56%/4,10% per 32 bit, rispettivamente a FPR 1%/0,1%.

A 64 e 90 bit, AUROC e AUPRC sono sostanzialmente 0,5: questa baseline lineare non mostra separazione utile. Il detector non recupera il vantaggio teorico/oracle di WP5A. Il divario fra oracle pubblico e detector raw dimostra che la conoscenza esatta del supporto del codec e l'apprendimento del segnale dai soli tensori sono condizioni diverse.

Queste conclusioni sono circoscritte alla CNN small GHRP STL10 D1 candidata, alla trasformazione affine pubblica e al null benign sintetico uniforme sul gruppo delle permutazioni function-preserving. Non si generalizzano automaticamente a riordinamenti naturali osservati in pipeline reali o ad altre architetture.

## Nota sulle metriche a basso FPR

AUROC e AUPRC sono metriche threshold-free e costituiscono i confronti primari di WP5B. Le TPR@FPR 1% e 0,1% sono state calcolate scegliendo i punti della ROC costruita sul test set; sono quindi riassunti descrittivi della curva ROC empirica, non prestazioni operative a soglie fissate prima del test. Per dichiarare un operating point calibrato, si dovrà scegliere la soglia su validation e applicarla senza modificarla al test. Il run non ha usato il test per fit, scalatura o selezione degli iperparametri.

Lo script ha calcolato anche intervalli al 95% con bootstrap cluster per host (500 repliche), salvati nel CSV delle metriche. Il log condiviso non stampa i valori degli intervalli: non vengono quindi riportati numeri CI nel presente report senza leggere il CSV locale.

## Provenienza e riproducibilità

- Protocollo: docs/wp5b-position-sensitive-detector-protocol-2026-12-19.md.
- Script: scripts/diagnostics/train_d1_wp5b_position_sensitive.py.
- Directory output: $HOME/mlsec-local/runs/wp5b_position_sensitive_d1_20261219/.
- Metrics CSV: wp5b_detector_metrics.csv; SHA-256: 052cbc0c370fbe9a3ab2b149283b4dfbc4d524b5626d2284ce8776c3bda3e619.
- Score test set: wp5b_test_scores.csv.
- Manifest: manifest.json; quattro modelli e relativi scaler salvati come file NPZ.
- Candidate D1, WP4B CSV e manifest WP4B/WP4C: preflight incrociato superato; il run ha stampato WP4B and WP4C manifests: cross-checked PASS.
- Seed 20261222; SGD epochs=3; batch_hosts=32; bootstrap cluster=500 repliche.
- Upstream Model X-Ray: commit a880e332f556fc71faf8d3753931005d5d019339, non modificato.

## Decisione

WP5B è completato come prima baseline learned position-sensitive. Risultato positivo per 16/32 bit e nullo per 64/90 bit. WP5C può procedere alla valutazione del trasferimento da detector/embedding value-changing. Prima della consegna, conservare il caveat sui punti TPR@FPR e recuperare dal CSV locale gli intervalli bootstrap effettivi.