# Avvio Exp1 FSL UB: X=2–22, 30 repeat, chunk 5

Data: 15 dicembre 2026  
Stato: **RUNNING — avvio confermato dall'utente, completamento non ancora verificato**  
Upstream pinned: `a880e332f556fc71faf8d3753931005d5d019339`

## Configurazione

- Severità: X=2…22 (21 valori).
- Repeat: 30 per severità.
- Chunk size: 5 repeat per worker.
- Pianificazione: 6 chunk per severità × 21 severità = **126 worker sequenziali**.
- Modalità UB, OSL image size 100, seed NumPy 0, CPU.
- Dataset pesi: `weights.npy`, shape (4693, 2864), SHA256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- `payload_filepath=null`: il payload resta quello pseudo-casuale predefinito upstream, non un payload reale del paper.
- Il driver verifica gli hash degli split train/test e le righe CSV per ogni worker.

## Dry-run e avvio osservati

Dry-run PASS: configurazione stampata con `jobs=126`, X=2…22 e sei chunk repeat (0–4, 5–9, 10–14, 15–19, 20–24, 25–29).

L'utente ha avviato il driver con `nohup` sulla nuova directory:

- PID parent: `621720`
- Output: `$HOME/data/modelxray/exp1_fsl_process_isolated_x2_x22_30repeats_chunk5_run01`
- Log: `$HOME/data/modelxray/exp1_fsl_x2_x22_30repeats_chunk5_run01.log`
- PID file: `$HOME/data/modelxray/exp1_fsl_x2_x22_30repeats_chunk5_run01.pid`

Un controllo `ps` eseguito dall'utente ha mostrato PID 621720 in stato `Sl`, elapsed 10:34. Le letture di `tail -f` non hanno mostrato output; il buffering dello stdout reindirizzato è una spiegazione plausibile. Questo non è prova di blocco né prova di completamento dei worker. Al momento della registrazione non sono stati comunicati conteggio dei job nel manifest, righe CSV o worker PASS.

## Vincoli di interpretazione

- Stato RUNNING, non PASS: non dichiarare completato alcun job senza verificarne il manifest e il relativo CSV.
- La cartella dry-run precedente era diversa dalla directory `..._run01`; il lancio effettivo è stato indirizzato alla nuova directory.
- Se il processo si interrompe, ispezionare manifest e job completati prima di riprendere; usare `--resume` solo con la stessa configurazione e la stessa directory di run.
- I risultati X=1 e X=23, 30 repeat ciascuna, restano completati separatamente. La copertura confermata è quindi 2/23 severità (60/690 coppie repeat×X) prima di questo run; nessun incremento di copertura è ancora attribuito al nuovo run.
- TensorFlow initialization e RNG del payload upstream non sono fissati; il driver riproduce e verifica gli split NumPy, non l'intero run bitwise.

## Monitoraggio

Il driver aggiorna `manifest.json` dopo ogni worker completato. Il log può restare temporaneamente vuoto per buffering. Per misurare lo stato reale, leggere il numero di record `jobs` nel manifest e verificare `status`, CSV e hash; non usare il solo PID o il solo log come misura di avanzamento.


## Checkpoint di monitoraggio

Dopo circa 11m45s dall'avvio, il controllo dell'utente ha rilevato:
- parent PID 621720 ancora attivo (`STAT Sl`);
- un worker figlio PID 621723 attivo con configurazione `jobs/x02_r000_004/worker_config.json`;
- il primo worker è quindi X=2, repeat 0–4;
- manifest `in_progress`, 0/126 job registrati, 0/630 righe validate.

Questo è coerente con il comportamento del driver: il manifest viene aggiornato soltanto dopo la conclusione e validazione del worker. A questo checkpoint non c'è ancora alcun worker completato. Il log vuoto può dipendere dal buffering dello stdout rediretto. Non interrompere o rilanciare il run sulla sola base del manifest ancora a zero.


## Secondo checkpoint: worker X=2 attivo

Al tempo elapsed 14:49 il controllo dell'utente mostra:
- PID worker 621723 ancora vivo, stato `Sl`;
- CPU media `196%` dall'avvio, compatibile con circa due core equivalenti di utilizzo medio e indicazione forte che il processo ha svolto calcolo;
- RSS 3,389,080 KiB (circa 3.23 GiB);
- WCHAN `futex_wait_queue` per il thread riportato in quella istantanea;
- nessun processo figlio di 621723, comportamento normale per il worker Python/TensorFlow;
- nessuna riga di manifest completata al checkpoint precedente (0/126).

Interpretazione: worker ancora in esecuzione e ha consumato CPU in modo sostanziale. Il singolo WCHAN non è prova di hang; il manifest rimane la prova di completamento. Nessun worker è dichiarato PASS finché il processo non termina e il driver non valida CSV e split.
