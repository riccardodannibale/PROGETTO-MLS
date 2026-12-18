# Exp1 FSL UB — griglia completa X=1…23, 30 ripetizioni

Data: 18 dicembre 2026  
Upstream: `danigil/ModelXRay`, checkout fissato a `a880e332f556fc71faf8d3753931005d5d019339`

## Esito

**PASS — copertura completa della griglia FSL UB: 23 severità × 30 ripetizioni = 690 righe.**

Il risultato appena comunicato dall'utente riguarda il run process-isolated X=2…22:

- configurazione: UB, OSL, immagini 100×100, CPU, seed NumPy 0, chunk-size 5;
- intervallo: X=2…22, repeat 0…29;
- worker pianificati e validati: 126/126;
- righe validate nel manifest: 630/630;
- stato manifest: `complete`;
- directory locale: `$HOME/data/modelxray/exp1_fsl_process_isolated_x2_x22_30repeats_chunk5_run01`;
- SHA-256 CSV consolidato: `8a9c89bc143478f02a6ec8f68e3a7aa29393fe5e94d694abfe52aa46c52941a5`.

La griglia completa si compone di tre run process-isolated distinti:
- X=1: 30/30 ripetizioni, documentate in precedenza;
- X=2…22: 630/630 righe, risultato di questo report;
- X=23: 30/30 ripetizioni, documentate in precedenza.

Totale: 690 osservazioni repeat-severity, tutte coperte. Non è stato prodotto un unico processo globale: X=1, X=2…22 e X=23 hanno directory e manifest separati.

## Interpretazione corretta dello stato

Questo chiude la **copertura tecnica** del blocco FSL UB nel nostro setup (23 severità × 30 repeat), non una replica paper-equivalente dell'Exp1 journal. Il report di riconciliazione in `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md` documenta le differenze di output, metriche e payload rispetto al CSV storico.

Il driver certifica copertura e validazione strutturale dei nostri 690 record. Non certifica la corrispondenza del protocollo storico. I CSV e il manifest restano locali; gli hash e la sintesi sono nel repository.

## Caveat metodologici da mantenere

- `MODELXRAY_PAYLOAD_FILE` non era impostato: il ramo upstream ha usato il payload pseudo-casuale predefinito, non un payload reale fornito dagli autori.
- Il seed 0 e l'audit del driver preservano/verificano le selezioni NumPy train/test; inizializzazione TensorFlow e RNG del payload non sono fissati. Non si tratta quindi di riproducibilità bitwise dell'intera esecuzione.
- Dataset D1 candidato: 4.693 vettori checkpoint ottenuti dalla ricostruzione hyp_fix+hyp_rand, epoch 50. La corrispondenza definitiva con la popolazione e il protocollo journal 2026 resta da riconciliare.
- UB è configurato per un massimo di 100 epoche con early stopping; il numero effettivo di epoche non è stato registrato in modo verificabile.
- Il run usa CPU. Non sono state riportate metriche di qualità del modello o valori aggregati di detection in questo report.

## Prossimi passi

La riconciliazione del protocollo è ora riportata in `docs/exp1-fsl-protocol-reconciliation-2026-12-18.md`. Non avviare una seconda sweep da 690 repeat né baseline con budget default 4.000/1.000 sul candidato N=4.693: entrambi aggiungerebbero costo senza produrre un confronto fedele.

La matrice resta un risultato tecnico sul setup candidato. La priorità scientifica rimane il progetto MLS sulle permutazioni function-preserving e la distinzione benign-vs-stego. WP1 va chiuso come **riferimento selettivo con deviazioni esplicite**, non come riproduzione esatta dell'articolo.
