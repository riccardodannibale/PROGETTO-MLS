# Milestone 0 — Audit iniziale

Data audit: 2026-12-14.

## 1. Repository del progetto

Repository indicato dall'autore: [riccardodannibale/PROGETTO-MLS](https://github.com/riccardodannibale/PROGETTO-MLS).

Stato verificato tramite GitHub:
- account collegato: `riccardodannibale`;
- repository pubblico, branch predefinito `main`;
- permessi del collegamento: pull e push (oltre a maintain/admin);
- commit iniziale: `159f58423d5885a7ff1e60c969516aafb2209104cbd2699b517ce7b0b02c30cc` (`Initial commit`, 2026-12-13);
- root iniziale: solo `LICENSE`;
- licenza del repository: MIT, copyright 2026.

Il repository chiamato `neural-weight-steganalysis` menzionato nel passaggio di consegne non è comparso nell'elenco dei repository visibili al collegamento GitHub in questo audit. Si lavora quindi sul repository esplicitamente indicato dall'autore, `PROGETTO-MLS`. Nessun altro repository dell'account deve essere modificato.

## 2. Riferimento Model X-Ray

Repository: [danigil/ModelXRay](https://github.com/danigil/ModelXRay).

Riferimento fissato per la replica:
- branch: `rev`;
- commit: `a880e332f556fc71faf8d3753931005d5d019339`;
- data del commit HEAD rilevato: 2026-07-05;
- branch `main` al momento dell'audit: `40727732eff829ef64583d9f30b0f54cabc4e139`;
- confronto GitHub: `rev` è 161 commit avanti rispetto a `main`, senza commit mancanti rispetto alla base comune.

Non usare `main` come riferimento della replica: non è la versione del codice descritta dai documenti aggiornati di riproduzione.

File upstream esaminati:
- `README.md`;
- `REPRODUCING.md`;
- `SETUP.md`;
- `requirements.txt`;
- `pyproject.toml`;
- codice GF, preprocessing, embedding X-LSB, training/evaluation few-shot;
- runner Exp 1, Exp 2 e Exp 2.5;
- loader dei dataset e schema dei CSV.

## 3. Licenza e separazione del codice

Il repository upstream dichiara **Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)**; la stessa informazione è riportata nel README upstream. Il repository di progetto ha invece una propria licenza MIT. La licenza MIT del progetto non sostituisce e non estende i diritti sul codice upstream.

Regola di lavoro:
1. mantenere un clone upstream separato, non modificato, fissato al commit indicato;
2. non copiare file upstream nel repository MLS;
3. non caricare nel repository MLS codice upstream modificato o derivati senza una verifica specifica dei diritti;
4. sviluppare nel repository MLS solo implementazioni originali, con attribuzione e riferimenti bibliografici;
5. conservare commit, licenza e istruzioni di installazione del clone upstream.

Riferimenti: [LICENSE upstream](https://github.com/danigil/ModelXRay/blob/rev/LICENSE), [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).

Questa è una regola di gestione del progetto, non un parere legale.

## 4. Paper pubblicato e preprint: versioni da non confondere

Articolo pubblicato:
- Daniel Gilkarov e Ran Dubin;
- *Model X-Ray: Detection of hidden malware in AI model weights using few shot learning*;
- Journal of Information Security and Applications, volume 101, settembre 2026, articolo 104517;
- DOI: [10.1016/j.jisa.2026.104517](https://doi.org/10.1016/j.jisa.2026.104517).

La pagina dell'editore indicizza abstract e metadati, ma il testo integrale dell'articolo pubblicato non è stato recuperato nel corso di questo audit. Per i dettagli metodologici, la fonte testuale esaminata è il preprint arXiv del 28 settembre 2024: [arXiv:2409.19310](https://arxiv.org/abs/2409.19310). Non si deve assumere che numeri, soglie e protocolli del preprint siano identici alla versione journal del 2026. La verifica puntuale contro il PDF/versione editoriale resta un'attività aperta.

L'abstract editoriale conferma i punti generali: rappresentazione GF, detector few-shot metric-learning, training con sei file modello, rilevamento X-LSB e trasferimento OOD a spread-spectrum. Queste affermazioni dell'editore non bastano da sole a verificare ogni tabella o dettaglio sperimentale.

## 5. GF e preprocessing: lettura del codice

Il codice `image_rep_procs.py`:
1. richiede valori a 4 byte per GF;
2. converte ogni peso `float32` nella sua sequenza di quattro byte;
3. ordina i byte dal più significativo al meno significativo (il codice di utilità esegue un flip dell'asse byte);
4. crea quattro piani `uint8`, uno per byte;
5. aggiunge padding fino al quadrato successivo;
6. compone i quattro piani in una singola immagine grayscale con disposizione 2×2, coerente con l'Algoritmo 3 del preprint.

GF non produce nativamente sempre un'immagine 100×100: la dimensione dipende dal numero di pesi e il preprocessing/runner la ridimensiona alla risoluzione scelta dal detector. Le configurazioni del paper considerate sono OSL CNN a 100×100 e SRNet a 256×256.

Il preprocessing non è un dettaglio intercambiabile: nel repository sono presenti backend e percorsi diversi (fra cui NumPy, scikit-image e Pillow). I runner possono applicare un ridimensionamento PIL specifico; in particolare il runner OOD converte eventuali cache RGB in grayscale e ridimensiona MaleficNet all'input del detector. In replica vanno registrati backend, filtro, dtype, range e shape effettivi.

Il mapping dei byte va validato con vettori di test noti su WSL: non assumere che una conversione generica `reshape` sia equivalente a GF.

## 6. Detector e protocollo osservato nel codice

Il repository implementa:
- OSL CNN (input 100×100);
- SRNet (input 256×256);
- apprendimento metrico con triplette, distanza L2 e embedding normalizzati;
- valutazione tramite centroid e 1-NN sui riferimenti few-shot.

Parametri dichiarati dal wrapper upstream `model_xray/fsl/train.py`:
- OSL batch size 16; SRNet batch size 32;
- learning rate 6e-5;
- dropout 0.5;
- modalità UB fino a 100 epoche;
- callback di arresto con intervallo di loss nel codice corrente pari a [0.1, 0.4].

Il preprint descrive la modalità UB come massimo 100 epoche e riporta come esempio un intervallo [0.5, 1.25]. Questa differenza va verificata contro il testo journal 2026 e non va “corretta” silenziosamente: per la replica della versione software fissata si annota il parametro effettivo del codice; per la replica del paper si risolve il valore richiesto dalla pubblicazione.

Le funzioni di valutazione producono accuracy centroid e 1-NN. Il Weighted Metric (WM) combina accuracy sul benigno e accuracy per X=1…23, assegnando peso maggiore agli X più bassi. Non sostituisce AUROC, FPR o TPR e non va confrontato direttamente con tali metriche.

## 7. Dataset e split

Il preprint descrive:
- D1: SCZ STL10, con circa 50.000 modelli nel preprint; 3 benigni e 3 attaccati nel training, e resto del model zoo per il test;
- D2: CNN pretrained Keras piccoli (fino a 10M pesi), con MobileNet, NASNetMobile e MobileNetV3Large nel training split;
- D3: CNN pretrained grandi (10M–100M pesi) come test OOD;
- D4: modelli attaccati con MaleficNet, per valutare il trasferimento da training X-LSB.

Nel repository `REPRODUCING.md`, D1 è descritto come un modello zoo di circa 5.000 modelli. Il runner Exp 1 corrente seleziona 6 modelli di training e fino a 300 host per il test per ripetizione. Questa divergenza rispetto ai circa 50.000 modelli e al “resto del zoo” descritti nel preprint deve essere spiegata e verificata prima di dichiarare replica esatta.

Il codice corrente indica inoltre:
- Exp 1: 30 ripetizioni;
- Exp 2: default 30 ripetizioni, mentre il preprint riporta 50;
- Exp 2.5 MaleficNet: default 10 ripetizioni, mentre il preprint presenta run numerati fino a 48 e seleziona risultati fra le ripetizioni;
- Exp 2.5 rigenera il training FSL con la stessa ricetta X-LSB, perché il pipeline pubblico non persiste il checkpoint Keras addestrato in Exp 2. Quindi non riutilizza letteralmente il checkpoint del training precedente.

Le discrepanze sono state registrate come questioni da risolvere, non come errori certi dell'articolo journal: il preprint è una versione precedente.

## 8. Interpretazione prudente di MaleficNet OOD

Il dataset descritto nel preprint ha un numero diverso di campioni benigni e attaccati per architettura: 1 benigno contro 2, 4 o 7 campioni attaccati per DenseNet121, ResNet50 e ResNet101. Il preprint indica che un'accuracy significativa rispetto al guessing pesato deve superare rispettivamente 66%, 80% e 87,5%.

Per questa ragione:
- non riportare soltanto l'accuracy aggregata;
- calcolare metriche per architettura e payload;
- rendere visibili prevalenza e baseline di classe;
- evitare di interpretare un'accuracy apparentemente alta come prova sufficiente di trasferimento.

## 9. Fattibilità computazionale

La guida upstream dichiara:
- ambiente verificato: Python 3.11.9, Ubuntu 20.04, CUDA 11.8;
- OSL CNN: compatibile con una GPU singola da 8 GB secondo la guida;
- SRNet a 256×256: circa 16 GB di VRAM; la guida documenta OOM su una GPU da 10 GB;
- stack primario: TensorFlow 2.15.1 e PyTorch 2.4.0, con possibili conflitti delle dipendenze CUDA se installati entrambi con GPU nella stessa environment;
- ambiente separato per la rigenerazione degli attacchi MaleficNet per conflitti di dipendenze.

La fattibilità sul computer dell'autore non è ancora nota: deve essere misurata con lo script diagnostico WSL prima di installare le dipendenze pesanti. Ridurre SRNet a 128×128 sarebbe una deviazione dal protocollo 256×256 e andrebbe dichiarata.

## 10. Stato dell'audit

Completato:
- accesso e stato iniziale del repository indicato;
- identificazione del branch e commit upstream da fissare;
- lettura di README, REPRODUCING, SETUP, requirements e parti core del codice;
- identificazione dei vincoli di licenza;
- prima riconciliazione tra preprint e repository.

Aperto:
- verifica del testo integrale e delle tabelle della versione journal 2026;
- verifica dei dataset effettivamente scaricabili e dei relativi conteggi/hash;
- diagnosi hardware WSL;
- installazione dell'ambiente;
- test empirici GF;
- qualsiasi replica end-to-end.

**Nessun esperimento è stato eseguito in questo audit e nessun risultato è stato prodotto.**
