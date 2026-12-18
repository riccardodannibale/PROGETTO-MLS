# Exp1 FSL UB — griglia completa X=1…23, 30 repeat

Data completamento: 18 dicembre 2026  
Stato: **PASS — tutte le 23 severità coperte, 690 righe validate nei tre run**  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Obiettivo e configurazione

Completare il percorso Exp1 FSL in modalità UB per tutte le severità X=1…23, con 30 repeat per severità, mantenendo il runner upstream fissato e usando il driver project-side di process isolation.

Configurazione comune comunicata e registrata:

- Modalità FSL UB; OSL input 100×100.
- CPU; seed NumPy 0; chunk size 5 repeat.
- Candidate STL10 `weights.npy`, shape (4693, 2864), SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- 6 worker sequenziali per severità; nessuna modifica al codice upstream.
- `MODELXRAY_PAYLOAD_FILE` unset.

## Risultati per blocco

| Blocco | Copertura | Worker | SHA256 CSV aggregato |
|---|---:|---:|---|
| X=1 | 30/30 repeat, 30 righe | 6 | `366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6` |
| X=2…22 | 30 repeat × 21 severità = 630 righe | 126 | `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5` |
| X=23 | 30/30 repeat, 30 righe | 6 | `178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d` |
| **Totale** | **23 × 30 = 690 righe** | **138 worker nei tre run** | Da calcolare dopo il merge dei tre CSV |

Il manifest X=2…22 riportato dall'utente mostra `status=complete`, 126/126 worker validati, 630/630 righe validate. Gli ultimi tre worker risultano validati con 5 righe ciascuno. I run X=1 e X=23 erano stati in precedenza completati e validati separatamente dal medesimo driver, con 30 righe ciascuno.

### Percorsi locali

- X=1: `$HOME/data/modelxray/exp1_fsl_process_isolated_x1_30repeats_chunk5/`
- X=2…22: `$HOME/data/modelxray/exp1_fsl_process_isolated_x2_x22_30repeats_chunk5_run01/`
- X=23: `$HOME/data/modelxray/exp1_fsl_process_isolated_x23_30repeats_chunk5/`

In ciascuna directory: `fsl_osl.csv` e `manifest.json`. Gli artefatti rimangono locali; nel repository sono conservati hash, configurazione e stato.

## Interpretazione

La **griglia FSL UB 23×30 è completata**. La validazione del driver controlla per worker il numero di righe, gli ID repeat, X e X_hat, metriche finite e hash degli indici train/test. Il run X=2…22 ha superato la validazione aggregata del manifest.

Questo risultato chiude soltanto il blocco FSL UB della replica di riferimento. Non equivale alla replica integrale di Model X-Ray e non è ancora un esperimento sulla steganografia permutation-coded. Non sono ancora state calcolate statistiche aggregate delle metriche centroid e 1-NN sull'intera griglia.

## Caveat che devono accompagnare ogni analisi

1. **Payload:** con `MODELXRAY_PAYLOAD_FILE` unset, il codice upstream ha usato il payload pseudo-casuale predefinito, non il payload reale del paper.
2. **Riproducibilità bitwise:** il driver conserva e verifica gli split NumPy, ma inizializzazione TensorFlow e RNG del payload restano non fissati; i processi isolati non costituiscono replay bitwise di un unico processo.
3. **Dataset D1:** la scelta delle root GHRP e dell'epoch 50 è una ricostruzione candidata, ancora non confermata dagli autori né riconciliata definitivamente con il protocollo journal 2026.
4. **Epoche UB:** 100 è il massimo configurato con early stopping; il numero effettivo di epoche non è stato dimostrato dai log disponibili.
5. **Scope:** questa griglia non include le altre baseline di Exp1, FamousCNN OOD o MaleficNet.

## Prossimo passo

Eseguire `scripts/diagnostics/summarize_exp1_fsl_ub_grid.py` sui tre CSV e manifest locali. Lo script verifica hash e copertura 690/690, crea un CSV combinato e produce statistiche descrittive per X (media, deviazione standard, mediana, minimo e massimo di centroid e 1-NN). Solo dopo questo audit selezioneremo le baseline e l'eventuale esperimento OOD strettamente utili alla research question MLS.


## Nota di protocollo aggiunta il 18 dicembre 2026

La copertura 690/690 è una proprietà del run corrente, non prova di equivalenza al risultato storico. Il CSV paper-cached del commit pinned ha 1.380 righe e separa per ciascun repeat/anchor la valutazione sui benigni (X=0) e sugli attaccati (X=X_hat). Il runner eseguito qui produce invece un'unica balanced accuracy su benign+attacked concatenati, e non produce a0 e aX separatamente. Inoltre i nostri run usano payload pseudo-casuale perché MODELXRAY_PAYLOAD_FILE era unset. Consultare `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md` prima di qualsiasi confronto con i risultati pubblicati.
