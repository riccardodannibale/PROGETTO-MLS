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

Questo chiude il blocco **Exp1 FSL UB** della replica selettiva di Model X-Ray. Non chiude WP1 e non equivale a una replica completa dell'intero articolo.

Il conteggio/manifest dimostra copertura e validazione strutturale secondo il driver; in questo aggiornamento non si riportano metriche aggregate centroid/1-NN perché non sono state ancora estratte e riesaminate dai CSV. Il CSV consolidato del run X=2…22 va conservato localmente insieme al manifest.

## Caveat metodologici da mantenere

- `MODELXRAY_PAYLOAD_FILE` non era impostato: il ramo upstream ha usato il payload pseudo-casuale predefinito, non un payload reale fornito dagli autori.
- Il seed 0 e l'audit del driver preservano/verificano le selezioni NumPy train/test; inizializzazione TensorFlow e RNG del payload non sono fissati. Non si tratta quindi di riproducibilità bitwise dell'intera esecuzione.
- Dataset D1 candidato: 4.693 vettori checkpoint ottenuti dalla ricostruzione hyp_fix+hyp_rand, epoch 50. La corrispondenza definitiva con la popolazione e il protocollo journal 2026 resta da riconciliare.
- UB è configurato per un massimo di 100 epoche con early stopping; il numero effettivo di epoche non è stato registrato in modo verificabile.
- Il run usa CPU. Non sono state riportate metriche di qualità del modello o valori aggregati di detection in questo report.

## Prossimi passi

1. Verificare indipendentemente hash, righe, copertura X/repeat, finitezza delle metriche e riepiloghi per severità dei tre artefatti CSV.
2. Chiudere o dichiarare esplicitamente le incertezze di provenienza D1.
3. Scegliere le sole baseline indispensabili al confronto scientifico e verificarne la fattibilità/capacità campionaria prima di lanciarle.
4. Eseguire una replica mirata di Exp2 FamousCNN solo nella misura in cui aggiunge un controllo di generalizzazione utile. MaleficNet OOD resta opzionale.
5. Dichiarare WP1 chiuso solo dopo aver completato il sottoinsieme selettivo concordato e aver documentato tutte le deviazioni.

La priorità scientifica rimane il progetto MLS sulle permutazioni function-preserving e la distinzione benign-vs-stego. Non iniziare WP2–WP5 prima del gate di chiusura WP1.
