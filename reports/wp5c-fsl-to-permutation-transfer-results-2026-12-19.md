# WP5C — risultati del trasferimento few-shot value-changing → permutation-only

Data esecuzione: 19 dicembre 2026  
Esperimento: `WP5C-FSL-XLSB-TO-PERMUTATION-TRANSFER-001`  
Coorte: D1 GHRP STL10 small CNN candidata, 4.693 checkpoint, 2.864 valori float32 per checkpoint. La ricostruzione D1 resta candidata e non author-confirmed.

## Risultato in breve

**WP5C COMPLETATO. Il controllo sorgente è positivo per X=8 e X=23, ma non emerge trasferimento utile alla classificazione delle permutazioni benign/stego per nessuna delle quattro capacità target.**

Il run è terminato con la riga `WP5C_TRANSFER=COMPLETED`. Tre detector OSL Siamese few-shot separati sono stati addestrati con supporto 3 clean + 3 X-LSB-modified host dal solo split train. Ogni modello ha valutato tutte le 8.436 coppie target host-matched (703 host × quattro capacità 16/32/64/90 bit × tre repliche WP4B 0/4/9), per 16.872 varianti per modello. La ripresa `--resume` ha recuperato X=1 dai CSV grezzi salvati nel primo tentativo, senza ripetere training o inferenza per X=1; ha poi completato X=8 e X=23.

## Controllo sorgente in-domain

AUROC/AUPRC su validation e test sorgente, con readout fissati centroid e 1-NN.

| X-LSB | Split | Centroid AUROC | Centroid AUPRC | 1-NN AUROC | 1-NN AUPRC |
|---:|---|---:|---:|---:|---:|
| 1 | Validation | 0,5000 | 0,5020 | 0,5000 | 0,5009 |
| 1 | Test | 0,5000 | 0,5007 | 0,5001 | 0,5013 |
| 8 | Validation | 0,8598 | 0,8815 | 0,9120 | 0,9414 |
| 8 | Test | 0,8643 | 0,8809 | 0,9240 | 0,9476 |
| 23 | Validation | 0,9355 | 0,9612 | 0,9362 | 0,9664 |
| 23 | Test | 0,9453 | 0,9665 | 0,9464 | 0,9721 |

Interpretazione: X=1 non supera il controllo in-domain; per X=8 e X=23 il modello riconosce con buona capacità il cambiamento X-LSB nel dominio sorgente. Questo rende interpretabile il test di mancato transfer per X=8/23, mentre X=1 resta un controllo sorgente fallito.

## Test target permutation-only

AUROC/AUPRC sul test host-held-out. Ogni cella contiene `AUROC / AUPRC`; i due readout sono riportati separatamente.

### X=1

| Capacità | Centroid | 1-NN |
|---:|---:|---:|
| 16 bit | 0,5024 / 0,5033 | 0,4937 / 0,4966 |
| 32 bit | 0,5050 / 0,5042 | 0,5077 / 0,5019 |
| 64 bit | 0,4963 / 0,4984 | 0,5044 / 0,5023 |
| 90 bit | 0,5003 / 0,5019 | 0,5038 / 0,5066 |

### X=8

| Capacità | Centroid | 1-NN |
|---:|---:|---:|
| 16 bit | 0,5052 / 0,5065 | 0,5021 / 0,4995 |
| 32 bit | 0,5040 / 0,5070 | 0,5026 / 0,5055 |
| 64 bit | 0,4984 / 0,4995 | 0,5038 / 0,5072 |
| 90 bit | 0,4992 / 0,4998 | 0,4928 / 0,4974 |

### X=23

| Capacità | Centroid | 1-NN |
|---:|---:|---:|
| 16 bit | 0,5056 / 0,5003 | 0,4870 / 0,4817 |
| 32 bit | 0,5082 / 0,5034 | 0,5019 / 0,4975 |
| 64 bit | 0,4982 / 0,4980 | 0,5062 / 0,5091 |
| 90 bit | 0,5000 / 0,4994 | 0,4958 / 0,5027 |

Le AUROC target sono comprese tra 0,4870 e 0,5082; le AUPRC fra 0,4817 e 0,5091. Nessuna combinazione severità/readout/capacità mostra un segnale di classificazione stabile o utile rispetto al caso. I piccoli scostamenti sopra o sotto 0,5 non vanno letti come evidenza di trasferimento.

## Interpretazione rispetto agli altri work package

- WP5A mostra che un oracle con canonicalizer e codec pubblici può separare il supporto stego da quello benigno in funzione della capacità; la baseline che ignora l'ordine resta al caso.
- WP5B mostra che un detector lineare position-sensitive sui valori ordinati può apprendere un segnale cross-host a 16/32 bit, ma non a 64/90 bit.
- WP5C mostra che l'embedding/readout few-shot OSL Siamese addestrato su modifiche value-changing X-LSB, pur avendo un controllo sorgente positivo a X=8/23, non trasferisce alla distinzione permutation-only host-matched senza side-information.

Il quadro è coerente con una differenza fra rilevare modifiche ai valori dei pesi e rilevare payload codificati soltanto nell'ordinamento dei neuroni. WP5C fornisce evidenza negativa circoscritta per questa famiglia di detector, supporto 3+3, payload sorgente E1-A, livelli X testati, coorte D1 e null benign utilizzato; non dimostra l'impossibilità generale del transfer con altri embedding, detector, payload, support size o side-information.

## Protocollo, provenienza e limiti

- Architettura sorgente: Model X-Ray OSL Siamese CNN, API `train_fsl`, modalità `ub`, immagine GF 100×100.
- Upstream fissato: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`.
- Payload sorgente: E1-A sintetico e inerte, 358 byte, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`; non è il payload malware del paper. WP5C non è una replica paper-faithful di Model X-Ray.
- Supporto: 3 clean + 3 host value-changed, scelti dal solo train GHRP; stessi host di supporto per X=1/8/23.
- Input target: solo rappresentazione GF raw del checkpoint permutation-only a x=0. Rank, payload, canonicalizer, ID host/pair e metadati di generazione restano esclusi dal modello.
- Null benign: permutazione uniforme sintetica nel gruppo function-preserving, non riordini benigni osservati empiricamente in pipeline di training/export/deployment.
- D1: ricostruzione candidata non author-confirmed.
- TPR@FPR è calcolata come punto descrittivo sulla ROC del test e non è una soglia calibrata su validation.
- Il CSV locale aggrega anche i TPR e gli intervalli bootstrap cluster per host (500 repliche); questi valori non erano stampati nel log console condiviso e non vengono ricostruiti qui.

## Output e integrità

Directory locale:
`$HOME/mlsec-local/runs/wp5c_fsl_to_permutation_transfer_20261219/`

CSV metriche target:
`wp5c_transfer_metrics.csv`

SHA-256 CSV metriche target: `8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473`.

Manifest:
`manifest.json`.

Conteggi riportati nel riepilogo console:
- 3 source model addestrati;
- 8.436 coppie target per source model;
- 16.872 varianti target per source model;
- output terminato con `WP5C_TRANSFER=COMPLETED`.

Codice di progetto utilizzato: branch `main`, commit `2590622d7788ae24979e6215e5f1fbb5994f694d92341c263f96bc7af3c1f6f5`. Il manifest locale è la fonte per gli hash degli altri output e degli artefatti modello.

## Conclusione WP5C

**PASS tecnico dell'esecuzione; risultato scientifico di mancato trasferimento per la famiglia few-shot valutata.** X=8 e X=23 superano il controllo sorgente, ma le loro prestazioni target restano a livello del caso. WP5C è quindi chiuso per lo scope preregistrato; non sono necessarie ulteriori sweep Model X-Ray.
