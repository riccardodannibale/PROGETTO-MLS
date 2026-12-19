# Neural Weight Steganalysis — MLS

Progetto di ricerca per l'esame *Machine Learning and Security*.

## Consegna finale

**Progetto sperimentale completato sul perimetro dichiarato.** La relazione finale e l'indice delle evidenze sono pubblicati in [report/README.md](report/README.md); il [testo completo](report/final-report.md) è disponibile direttamente su GitHub.

## Domanda di ricerca

> How detectable are permutation-coded payloads in pretrained neural network checkpoints when compared against host-matched, function-preserving benign permutations, and under which conditions can few-shot white-box detectors trained on value-changing embeddings generalize to this setting?

La replica Model X-Ray è archiviata come riferimento metodologico con limitazioni documentate; non è più il prerequisito che blocca la ricerca originale. Il progetto procede sul contributo permutation-only usando una coorte primaria D1 CNN dichiarata come ricostruzione candidata, non author-confirmed. La revisione è documentata in docs/scope-revision-original-research-2026-12-19.md.

## Stato corrente — 19 dicembre 2026

- **WP0 — setup e provenienza:** COMPLETATO.
- **WP1 — Model X-Ray:** CHIUSO CON LIMITAZIONI. E0-A/B/C non certificano una replica paper-faithful con gli artefatti correnti; nessuna nuova sweep Model X-Ray è prevista.
- **WP2 — permutazioni function-preserving:** GATE OPERATORE SUPERATO, 300/300 controlli su 12 host e 5 seed, nessun training.
- **WP3 — ordinamenti nativi:** COMPLETATO, H1 positivo su 8/8 test (4 layer × 2 probe), host-held-out; report dei risultati registrato.
- **WP4 — benchmark benign-vs-stego:** WP4A/WP4B/WP4C COMPLETATI; 4.693 host canonicalizzati, 187.720 coppie, 288/288 varianti campionate validate.
- **WP5A — oracle pubblico e baseline invariant:** COMPLETATO. 187.720/187.720 verifiche benign e 187.720/187.720 decoding stego; risultati del test per 16/32/64/90 bit registrati.
- **WP5B — detector position-sensitive:** COMPLETATO. AUROC test 0,7815 (16 bit), 0,7278 (32 bit), circa 0,5 (64/90 bit); report registrato.
- **WP5C — transfer value-changing:** COMPLETATO. Tre detector OSL Siamese valutati; controlli source positivi per X=8/23 (test AUROC fino a 0,9464), ma target permutation-only circa chance su tutte le capacità (AUROC 0,4870–0,5082). Report completo registrato.
- **WP6 — limite teorico e relazione finale:** COMPLETATO. Teorema del support gap, discussione integrata e relazione completa in `report/final-report.md`.

**Perimetro consegnabile:** una sola famiglia primaria, la CNN small GHRP STL10 (4.693 checkpoint candidati, 2.864 parametri). MLP/ResNet e ulteriori dataset sono estensioni, non prerequisiti.

**Chiusura progetto:** WP2–WP6 completati sullo scope concordato; WP1 resta chiuso con limitazioni e non è dichiarato paper-faithful. Relazione finale: [report/final-report.md](report/final-report.md).

**H1 (WP3):** nel test host-held-out, top-1 = 20,43–37,48% nei layer convoluzionali e 8,96–19,63% in fc1, contro chance 5–25%; tutti gli otto test hanno p empirico 0,000999. Il segnale indica predicibilità cross-host della posizione dalla firma content-only, non rilevamento steganografico. Report: reports/wp3-h1-native-order-content-prediction-results-2026-12-19.md.

**WP4A:** PASS su 4.693 host e 23.465 permutazioni; zero firme duplicate e zero errori. Report: reports/wp4a-canonicalizer-equivalence-results-2026-12-19.md.

**WP4B:** MANIFEST_READY, 4.693 host, 187.720 coppie e 375.440 varianti. Report: reports/wp4b-paired-permutation-manifest-results-2026-12-19.md.

**WP4C:** PASS su 288/288 varianti; recupero rango/payload, round-trip canonico, schema, multiset bit-pattern, logits e classi tutti superati. Report: reports/wp4c-materialized-pair-validation-results-2026-12-19.md.

**WP5A:** PASS. L'oracolo sul testset ottiene AUROC/AUPRC=1/1 a 16/32/64 bit (FPR empirico 0 sul campione); a 90 bit FPR=0,737269, AUROC=0,631366, AUPRC=0,575616 e TPR oracle a FPR 0,1%=0,001369. La baseline permutation-invariant è esattamente AUROC=AUPRC=0,5. Report: reports/wp5a-oracle-and-invariant-baseline-results-2026-12-19.md.

**WP5B:** primo detector learned completato. Sul test host-held-out, AUROC/AUPRC = 0,7815/0,7782 a 16 bit; 0,7278/0,7274 a 32 bit; circa 0,5 a 64/90 bit. I punti TPR@FPR sono descrittivi della ROC test, non soglie calibrate su validation. Report: reports/wp5b-position-sensitive-detector-results-2026-12-19.md.

**WP5C preregistrato:** tre detector OSL Siamese source (X-LSB a 1/8/23), supporto 3+3 host dal solo train; target su 8.436 coppie host-matched per detector. Source E1-A è sintetico e inerte, non il payload del paper. Il run completo è terminato con WP5C_TRANSFER=COMPLETED. X=8/23 hanno controlli source forti (test AUROC 0,8643–0,9464) ma target AUROC/AUPRC circa 0,5 per tutte le capacità. X=1, ripreso dai punteggi già salvati, è circa chance anche nel source. Risultato: nessun transfer utile per la famiglia few-shot valutata. Protocollo: docs/wp5c-fsl-to-permutation-transfer-protocol-2026-12-19.md; script: scripts/diagnostics/run_d1_wp5c_fsl_transfer.py. Report: reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md. SHA-256 metriche target: 8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473.

**Regola operativa:** nessun altro training di replica Model X-Ray; nessun detector prima del benchmark benign-vs-stego appaiato e dei controlli anti-leakage.
## Aggiornamento verifiche D1 e trasformazioni (19 dicembre 2026)

La ricostruzione candidata locale hyp_fix + hyp_rand / epoch 50 è stata riconciliata internamente:
- 5.120 trial directory sorgente; 427 checkpoint esclusi dai filtri GHRP originali (1 NaN, 426 oltre soglia 5); 4.693 conservati.
- weights.npy coincide bit-per-bit con la vectorizzazione di stl10/dataset.pt nell'ordine upstream train/test/validation, shape (4693,2864), float32.
- tutti i 4.693 state_dict hanno una firma parametrica uniforme: indici [0,3,6,9,11], 2.864 parametri.
- quattro rappresentanti × cinque trasformazioni hidden-unit hanno superato 20/20 test di equivalenza in eval() su input sintetici; errore assoluto massimo 9.54e-7.

Queste sono verifiche di provenienza locale e correttezza dell'operatore, non risultati di rilevabilità steganografica e non una replica esatta del dataset author-side. In base alla revisione dello scope del 19 dicembre, WP1 è chiuso con limitazioni e WP2 procede sulla sola CNN D1 candidata. Gli esiti successivi sono registrati nei report WP2, WP3/H1 e WP4A: WP2 ha superato 300/300 controlli, WP3/H1 ha dato risultato positivo su 8/8 test, WP4A ha superato 23.465/23.465 controlli. Il prossimo gate è la generazione del manifest WP4B. Dettagli in docs/scope-revision-original-research-2026-12-19.md e reports/d1-expanded-function-preserving-validation-results-2026-12-19.md.

## Fonti e codice upstream

Il riferimento software è [danigil/ModelXRay](https://github.com/danigil/ModelXRay), branch `rev`, commit fissato in [docs/m0-audit.md](docs/m0-audit.md).

Il codice upstream **non viene copiato né modificato** in questo repository. Deve essere clonato separatamente in WSL, mantenuto al commit documentato e usato secondo la licenza CC BY-NC-ND 4.0 e le altre condizioni applicabili.

## Primo avvio in WSL

Dopo aver aggiornato il clone locale di questo repository:

```bash
bash scripts/diagnostics/wsl_environment.sh
```

Inviare l'output diagnostico prima di scegliere la configurazione TensorFlow/PyTorch e decidere quali esperimenti siano sostenibili sull'hardware disponibile. Lo script non installa pacchetti e non modifica il sistema.

La procedura E0, comprese le differenze da risolvere tra preprint, articolo e repository, è in [docs/e0-reproduction-plan.md](docs/e0-reproduction-plan.md).

## Struttura

- `docs/`: audit, protocollo di replica e regole di tracciamento.
- `configs/`: configurazioni esplicite degli esperimenti.
- `experiments/registry.csv`: registro delle esecuzioni.
- `scripts/diagnostics/`: diagnostica locale WSL.
- `reports/figures/`: figure scientifiche rigenerabili da dati e script.
- `reports/tables/`: tabelle scientifiche rigenerabili.
- `reports/screenshots/`: screenshot di evidenza delle esecuzioni reali.
- `reports/logs/`: log delle esecuzioni.
- `report/`: materiale della relazione finale.

## Principi di riproducibilità

Ogni esecuzione deve avere configurazione, seed, manifest dei dati, commit del codice, hardware, comando, log, output e note sulle deviazioni. Le varianti dello stesso checkpoint non devono finire in split diversi quando l'unità indipendente è il checkpoint host. Non si inseriscono risultati non misurati, screenshot simulati o metriche ricopiate come se fossero nostre.
