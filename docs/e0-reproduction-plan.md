# E0 — Piano tecnico di replica Model X-Ray

## Obiettivo

Stabilire una baseline verificabile prima di sviluppare le estensioni sulle permutazioni. Il clone upstream deve restare separato dal repository MLS.

Riferimento fissato: [danigil/ModelXRay](https://github.com/danigil/ModelXRay), branch `rev`, commit `a880e332f556fc71faf8d3753931005d5d019339`.

## Fasi

### E0-0 — Ambiente e provenienza

1. Eseguire `scripts/diagnostics/wsl_environment.sh` nel repository MLS.
2. Registrare distribuzione WSL, kernel, versione Python, CPU, RAM, spazio disco, driver GPU, VRAM e pacchetti già presenti.
3. Decidere environment e strategia CUDA in base all'hardware.
4. Clonare Model X-Ray in una directory separata e fare checkout del commit fissato.
5. Salvare output di `git rev-parse HEAD`, `git status --short --branch`, `python --version` e `pip freeze` nel manifest dell'esecuzione.

Nessun file upstream deve essere copiato nel repository MLS.

### E0-1 — Smoke plot-only (controllo preliminare, non replica)

Dal clone upstream:
```bash
pip install -r requirements.txt
python scripts/plots/plot_all.py
```

Questo passaggio rigenera le figure dai CSV inclusi nel repository upstream. È utile per verificare installazione minima, lettura CSV e percorso di plotting; **non** dimostra la riproduzione degli esperimenti né va conteggiato come risultato sperimentale MLS.

### E0-2 — D1 / Exp 1 SCZ STL10

Entry point:
`scripts/experiments/run_exp1_scz_oml.py`.

Protocollo del runner:
- X in 1…23 per float32;
- OSL CNN 100×100;
- training few-shot di 6 file per ripetizione (3 benigni, 3 attaccati);
- evaluation centroid e 1-NN;
- default 30 ripetizioni;
- test host estratti dal pool rimanente (il runner corrente usa fino a 300 modelli per ripetizione);
- baseline B1/B3/B4–B7, se richieste.

Sequenza suggerita:
1. un controllo rapido con `--quick --methods fsl` per trovare errori di ambiente e shape;
2. test completo FSL con 30 ripetizioni e X=1…23;
3. ripetizione delle baseline B1/B3/B4–B7 con budget documentato, dopo aver validato FSL.

Il quick test è uno smoke test e non sostituisce la configurazione completa.

### E0-3 — D2/D3 / Exp 2 Famous CNNs

Entry point:
`scripts/experiments/run_exp2_famous_cnns.py`.

Dataset:
- train piccolo: MobileNet, NASNetMobile, MobileNetV3Large;
- test ID: DenseNet121, EfficientNetV2B0/B1, MobileNetV2, MobileNetV3Small;
- test OOD grande: architetture fino a 100M parametri, secondo gli elenchi nel runner.

Esperimenti da distinguere:
- OSL CNN 100×100;
- SRNet 256×256;
- valutazione ID small;
- valutazione OOD large;
- OML (training e test alla stessa severità X);
- AL/cross-X per il Weighted Metric.

Il codice corrente usa default 30 ripetizioni, mentre il preprint 2024 riporta 50. Prima di fissare il numero di ripetizioni per la replica journal, confrontare con la versione pubblicata. Per SRNet verificare prima la VRAM: la guida upstream indica circa 16 GB come requisito a 256×256.

### E0-4 — D4 / Exp 2.5 MaleficNet OOD

Entry point:
`scripts/experiments/run_exp2_5_maleficnet_ood.py`.

Scopo: valutare detector addestrati con X-LSB su dati MaleficNet spread-spectrum non visti durante il training.

La versione software corrente usa default 10 ripetizioni e ricrea l'addestramento X-LSB perché il pipeline pubblico non salva il checkpoint Keras di Exp 2. Il preprint 2024 riporta una selezione fra run con numerazione almeno fino a 48. Non sono configurazioni da trattare come equivalenti senza riscontro sulla versione journal.

Valutare risultati per architettura e payload, oltre all'aggregato: i conteggi benign/stego del dataset non sono bilanciati. Non usare soltanto accuracy aggregata per sostenere il trasferimento.

La rigenerazione dell'attacco MaleficNet richiede l'environment separata indicata in upstream `SETUP.md`. Il caricamento di cache già create può richiedere soltanto l'environment primaria. Il percorso e la provenienza delle cache vanno registrati.

## Metriche e artefatti

Registrare almeno:
- accuracy centroid e 1-NN per X e per split;
- Weighted Metric e ogni componente usata per calcolarlo;
- media e intervallo di confidenza secondo la procedura del paper;
- risultati separati per architettura e payload per MaleficNet;
- confusion matrix e metriche per classe quando i dati lo consentono;
- wall time, peak RAM/VRAM se misurabile;
- log integrale, comando, config, seed, manifest, commit.

Le metriche ROC/AUROC, AUPRC, TPR@FPR 1% saranno parte dei detector e benchmark del progetto MLS; non vanno confuse con i risultati di accuracy/WM della replica originale.

## Payload e sicurezza operativa

Non archiviare payload potenzialmente malevoli nel repository. Per i primi controlli di funzionamento usare dati binari sintetici/inerti e dichiarare la deviazione dal payload originale. Un confronto strettamente identico al paper richiede la disponibilità verificabile del payload originale previsto dal protocollo e un ambiente di ricerca isolato approvato; non scaricare né eseguire campioni sconosciuti sulla normale installazione WSL.

## Criteri di accettazione E0

E0 non è “completato” quando gli script terminano. Per ogni esperimento si richiedono:
1. configurazione e dataset ricostruibili;
2. split e payload documentati;
3. metriche e plot generati dai CSV prodotti;
4. confronto quantitativo con le tabelle/figure della versione journal (e, separatamente, del preprint);
5. spiegazione delle discrepanze e dei limiti;
6. commit che registra script MLS di supporto e report di replica, senza copiare codice upstream.

Una replica può essere dichiarata parziale se una condizione non è riproducibile, purché la deviazione sia esplicita.
