# Exp1 FSL UB — analisi delle accuratezze per severità

Data: 18 dicembre 2026  
Stato: **PASS — consolidamento hash e riepilogo descrittivo completati**  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Artefatti e copertura

Lo script `scripts/diagnostics/summarize_exp1_fsl_ub_grid.py` è stato eseguito dall'utente sui tre run locali. Tutti gli input hanno superato la verifica SHA256 e il controllo della copertura:

- X=1: 30 righe, SHA256 `366627aef85acf0de8b46b216f83510fc35db23eed2a89418f8b4e05008ed0d6`.
- X=2…22: 630 righe, SHA256 `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`.
- X=23: 30 righe, SHA256 `178862d03caecd76e0649b615eaa74d9ab1f63b790ce1b44cbf9839f55cd845d`.

Copertura totale: **690/690 righe, X=1…23 × repeat=0…29**.

CSV combinato locale:
`$HOME/data/modelxray/exp1_fsl_ub_full_grid_summary/fsl_osl_full_grid_690rows.csv`

SHA256 CSV combinato:
`a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d`

CSV statistiche locali:
`$HOME/data/modelxray/exp1_fsl_ub_full_grid_summary/fsl_osl_summary_by_x.csv`

Manifest:
`$HOME/data/modelxray/exp1_fsl_ub_full_grid_summary/summary_manifest.json`

## Semantica delle metriche

Nel codice upstream fissato, `model_xray/fsl/evaluate.py` descrive `centroid` e `nn` come accuratezze di test restituite da `Siamese.test_all`; `model_xray/models/siamese.py` calcola l'accuracy confrontando le etichette predette con quelle vere. `centroid` è il classificatore basato sui centroidi delle embedding; `nn` è 1-nearest-neighbor.

Nel runner Exp1, ogni repeat usa 6 esempi di training (3 benigni e 3 attaccati) e costruisce il test con gli esempi benigni e attaccati dagli stessi indici host. In base al codice il set di test è bilanciato; l'accuratezza di caso è quindi circa 0,5. Queste metriche **non** sono AUROC, AUPRC o weighted metric.

Riferimenti al codice upstream immutabile:
- `model_xray/fsl/evaluate.py`: https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/fsl/evaluate.py
- `model_xray/models/siamese.py`: https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/models/siamese.py
- `scripts/experiments/run_exp1_scz_oml.py`: https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/experiments/run_exp1_scz_oml.py

## Riepilogo descrittivo per X

Valori riportati come **media ± deviazione standard campionaria** su 30 repeat. Le deviazioni standard non sono intervalli di confidenza.

| X | Centroid accuracy | 1-NN accuracy |
|---:|---:|---:|
| 1 | 0.4998 ± 0.0007 | 0.4998 ± 0.0010 |
| 2 | 0.5000 ± 0.0008 | 0.5002 ± 0.0008 |
| 3 | 0.5000 ± 0.0013 | 0.4998 ± 0.0024 |
| 4 | 0.4998 ± 0.0016 | 0.4998 ± 0.0035 |
| 5 | 0.5002 ± 0.0012 | 0.4993 ± 0.0046 |
| 6 | 0.5001 ± 0.0027 | 0.5009 ± 0.0059 |
| 7 | 0.5002 ± 0.0049 | 0.4999 ± 0.0070 |
| 8 | 0.4988 ± 0.0035 | 0.5001 ± 0.0095 |
| 9 | 0.5001 ± 0.0030 | 0.5007 ± 0.0084 |
| 10 | 0.4995 ± 0.0051 | 0.4991 ± 0.0093 |
| 11 | 0.5000 ± 0.0037 | 0.4994 ± 0.0119 |
| 12 | 0.4997 ± 0.0041 | 0.4987 ± 0.0077 |
| 13 | 0.5005 ± 0.0057 | 0.5047 ± 0.0084 |
| 14 | 0.4998 ± 0.0034 | 0.5016 ± 0.0085 |
| 15 | 0.5011 ± 0.0053 | 0.4992 ± 0.0098 |
| 16 | 0.4992 ± 0.0045 | 0.4958 ± 0.0114 |
| 17 | 0.5009 ± 0.0053 | 0.5009 ± 0.0124 |
| 18 | 0.5008 ± 0.0073 | 0.5021 ± 0.0140 |
| 19 | 0.5004 ± 0.0053 | 0.4979 ± 0.0123 |
| 20 | 0.5019 ± 0.0041 | 0.5001 ± 0.0134 |
| 21 | 0.5021 ± 0.0068 | 0.4988 ± 0.0141 |
| 22 | 0.5023 ± 0.0093 | 0.5094 ± 0.0241 |
| 23 | **0.5547 ± 0.0883** | **0.6446 ± 0.0838** |

La media delle medie di X=1…22 è circa **0.5003 (centroid)** e **0.5004 (1-NN)**. Fino a X=22 le accuratezze rimangono quindi molto vicine al riferimento di caso; a X=23 compare un aumento netto, insieme a una dispersione molto più ampia.

## Interpretazione e limiti

1. Il risultato più informativo è la forma non monotona della curva: nessun incremento chiaro fino a X=22 e un salto isolato a X=23.
2. X=23 va trattato come **anomalia da investigare**, non come prova conclusiva di rilevabilità. La deviazione standard tra repeat è elevata: 0.0883 per centroid e 0.0838 per 1-NN.
3. I repeat sono 30 osservazioni di training/evaluation per severity; non sono 30 repliche bitwise identiche. Il driver fissa e verifica gli split NumPy, ma inizializzazione TensorFlow e RNG del payload non sono fissati.
4. `MODELXRAY_PAYLOAD_FILE` è rimasto unset: l'upstream ha usato il payload pseudo-casuale predefinito, non un payload reale fornito dal paper.
5. Il D1 STL10 utilizzato è una ricostruzione candidata (hyp_fix+hyp_rand, epoch 50), ancora non confermata dagli autori. La provenienza è un limite aperto.
6. Questo è un risultato sul canale di perturbazione dei valori studiato da Model X-Ray; non risponde alla domanda MLS sulle permutazioni di neuroni.

## Diagnostica repeat-level X=22 vs X=23

L'utente ha eseguito `scripts/diagnostics/inspect_exp1_fsl_x23_anomaly.py` sul CSV combinato. Tutti i 690 record e lo SHA256 dell'input sono stati verificati.

| Statistica | X=22 | X=23 |
|---|---:|---:|
| Centroid mean ± sample SD | 0.5023 ± 0.0093 | 0.5547 ± 0.0883 |
| Centroid median | 0.5017 | 0.5117 |
| Centroid repeat >0.5 | 16/30 | 25/30 |
| 1-NN mean ± sample SD | 0.5094 ± 0.0241 | 0.6446 ± 0.0838 |
| 1-NN median | 0.5100 | 0.6433 |
| 1-NN repeat >0.5 | 18/30 | 29/30 |

Differenze repeat-matched X23−X22:
- Centroid: media 0.0524, SD 0.0829, mediana 0.0125, IQR 0.0021–0.0504; positiva in 23/30 repeat; min −0.0200, max 0.2700.
- 1-NN: media 0.1351, SD 0.0818, mediana 0.1408, IQR 0.0925–0.1871; positiva in 28/30 repeat; min −0.0100, max 0.2900.

### Spiegazione nel codice upstream

Il sorgente pinned permette di interpretare il salto:
- `attack_pipeline.py` documenta `x` come numero di bit meno significativi della mantissa da sovrascrivere.
- `embedding_procs.py` lavora con float32 a 32 bit e calcola `n_unattacked_bits = 32 - x`.
- X=22 lascia invariati i 10 bit più alti, compreso il bit di mantissa più significativo.
- X=23 lascia invariati solo i 9 bit alti (segno ed esponente): tutti i 23 bit della mantissa vengono sostituiti dai bit casuali del payload.

Il passaggio X=22→23 attraversa dunque un confine rappresentazionale importante. Questo rende plausibile il salto di accuratezza, specialmente per 1-NN, ma non costituisce una prova causale.

Riferimenti al sorgente upstream pinned:
- [attack_pipeline.py — X-LSB attack](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/data/attack_pipeline.py)
- [embedding_procs.py — bit replacement and payload generation](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/procedures/embedding_procs.py)

### Limiti dell'accoppiamento

Gli indici train/test NumPy sono allineati per repeat tra severità, ma ogni processo genera inizializzazioni TensorFlow e payload pseudo-casuali non fissati. Le differenze repeat-matched sono pertanto diagnostiche, non stime causali con controlli identici. Le deviazioni standard sono dispersioni tra repeat, non intervalli di confidenza.

MODELXRAY_PAYLOAD_FILE è rimasto unset, quindi è stato usato il payload pseudo-casuale previsto dal ramo `PayloadType.RANDOM`; non è stato fornito un payload binario di malware.

## Decisione e prossimo controllo

Non avviare altre 30-repeat sweep né espandere subito le baseline. Prima ispezionare i 30 risultati individuali per X=22 e X=23, inclusa la differenza repeat-matched. Gli indici train/test sono allineati tra severità dal driver, mentre inizializzazione TensorFlow e payload pseudo-casuale no: le differenze accoppiate sono quindi diagnostiche, non una prova causale.

Poi risolvere la provenienza D1 e scegliere unicamente le baseline/variante OOD che aggiungono evidenza utile alla research question MLS.


## Riconciliazione critica con il CSV storico del repository pinned

L'audit del codice e degli artefatti upstream ha evidenziato che la matrice da 690 righe qui analizzata non deve essere trattata come una replica paper-equivalente.

### Differenza di struttura e semantica delle metriche

Il CSV storico pinned `results/exp1/fsl_osl.csv` contiene **1.380 righe**: 30 repeat × 23 anchor X × 2 gruppi di valutazione. Per ciascuna coppia repeat/`X_hat` contiene:
- `X=0`: accuratezza sul gruppo benigno;
- `X=X_hat`: accuratezza sul gruppo attaccato.

Lo schema ufficiale definisce `X_hat` come severità usata per addestrare il detector e `X` come severità del set di valutazione. La figura OML usa la diagonale `X_hat == X`. La metrica weighted del paper richiede inoltre `a0` (benigno) e le accuratezze `a_i` attaccate per ciascuna severità.

Il runner pinned attuale `scripts/experiments/run_exp1_scz_oml.py`, invece, concatena il test benigno e il test attaccato in un unico set bilanciato e scrive **una sola accuratezza combinata** per repeat/X. Il nostro CSV da 690 righe contiene quindi solo `X_hat=X`, senza le righe `X=0` e senza le due accuratezze class-specific separate. Il valore combinato equivale a una balanced accuracy sul test set; non consente di ricostruire separatamente `a0` e `a_X`, né il Weighted Metric storico. Perciò il fatto che le nostre metriche siano vicine a 0,5 non può essere interpretato come una replica del fallimento o del successo riportato nel CSV storico.

### Differenza di payload

Nei nostri run `MODELXRAY_PAYLOAD_FILE` era unset. Nel sorgente pinned, `payload_filepath=None` seleziona `PayloadType.RANDOM` e il generatore usa `np.random.default_rng()` senza seed, quindi il payload è pseudo-casuale e variabile tra processi.

Il preprint 2024 descrive per lo Small-CNN Zoo SCZ l'uso dello stesso campione MalwareBazaar attraverso la collection; riserva payload multipli o casuali per i modelli grandi. Questa è evidenza della versione preprint, non una conferma automatica della versione journal 2026. La pagina journal 2026 accessibile specifica l'uso delle GHRP zoos e la rigenerazione degli attacchi, ma non espone in modo sufficiente l'identità esatta del payload D1.

Non scaricare né eseguire campioni malware. Il payload casuale usato qui va trattato come deviazione esplicita, non come replica del payload paper.

### Baseline budget non compatibile con il candidato D1

Il runner imposta per B1/B3/B4–B7 il default `n_train=4000`, `n_test=1000`. La funzione `_split` usa slicing e non verifica che esistano abbastanza righe. Con il nostro candidato D1 (N=4.693), il risultato è 4.000 training e **693 test**, non 1.000. Lanciare i metodi con i default non soddisferebbe il budget dichiarato. Non è stato lanciato alcun baseline in questo modo; non va presentato un eventuale run underfilled come riproduzione fedele.

### Incongruenza tra guida e artefatti nel checkout pinned

La guida `REPRODUCING.md` descrive CSV `*_repro.csv` prodotti con real payload, ma nell'elenco della directory pinned `results/exp1` sono presenti i CSV storici senza un `fsl_osl_repro.csv`. Questo non dimostra che nessun run con payload reale esista altrove; significa soltanto che tale artefatto non è disponibile nella directory risultati del commit fissato.

### Classificazione corretta del nostro risultato

I 690 record restano validi e riproducibili come **run process-isolated sul D1 candidato, con payload pseudo-casuale, test bilanciato e output del runner pinned attuale**. Documentano fattibilità, integrità e comportamento del nostro specifico setup. Non sono risultati paper-equivalenti e non devono essere confrontati numericamente con il CSV storico 1.380-righe come se le metriche avessero la stessa semantica.

Fonti di codice e artefatti:
- [Runner Exp1 pinned](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/experiments/run_exp1_scz_oml.py)
- [Schema canonico pinned](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/data/_schemas.py)
- [Plot OML pinned](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/plots/exp1_id_oml.py)
- [Weighted metric pinned](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/fsl/evaluate.py)
- [Payload generation pinned](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/procedures/embedding_procs.py)
- [Preprint 2024, Section III-A and IV-C1](https://arxiv.org/html/2409.19310)
- [Journal 2026 data availability](https://www.sciencedirect.com/science/article/pii/S221421262600147X)
