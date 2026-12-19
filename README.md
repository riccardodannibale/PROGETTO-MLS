# Neural Weight Steganalysis — MLS

Progetto di ricerca per l'esame *Machine Learning and Security*.

## Domanda di ricerca

> How detectable are permutation-coded payloads in pretrained neural network checkpoints when compared against host-matched, function-preserving benign permutations, and under which conditions can few-shot white-box detectors trained on value-changing embeddings generalize to this setting?

La replica Model X-Ray è archiviata come riferimento metodologico con limitazioni documentate; non è più il prerequisito che blocca la ricerca originale. Il progetto procede sul contributo permutation-only usando una coorte primaria D1 CNN dichiarata come ricostruzione candidata, non author-confirmed. La revisione è documentata in docs/scope-revision-original-research-2026-12-19.md.

## Stato corrente — 19 dicembre 2026

- **WP0 — setup e provenienza:** COMPLETATO.
- **WP1 — Model X-Ray:** CHIUSO CON LIMITAZIONI. E0-A/B/C non certificano una replica paper-faithful con gli artefatti correnti; nessuna nuova sweep Model X-Ray è prevista.
- **WP2 — permutazioni function-preserving:** ATTIVO sulla CNN small GHRP D1. Il test iniziale ha superato 20/20 verifiche su quattro host; è pronto un test esteso su 12 host × 5 seed × 5 trasformazioni (300 verifiche), senza training.
- **WP3 — ordinamenti nativi:** PROSSIMO esperimento scientifico dopo il gate tecnico WP2.
- **WP4 — benchmark benign-vs-stego:** da costruire dopo WP2/WP3, con coppie host-matched e split per checkpoint.
- **WP5 — detector e trasferimento:** dopo WP4; metriche primarie AUROC, AUPRC, TPR@FPR 1% e 0,1%, con bootstrap per host.
- **WP6 — limite teorico e scrittura:** in parallelo.

**Perimetro consegnabile:** una sola famiglia primaria, la CNN small GHRP STL10 (4.693 checkpoint candidati, 2.864 parametri). MLP/ResNet e ulteriori dataset sono estensioni, non prerequisiti.

**Regola operativa:** nessun altro training di replica Model X-Ray; nessun detector prima del benchmark benign-vs-stego appaiato. Report e piano: docs/scope-revision-original-research-2026-12-19.md.
## Aggiornamento verifiche D1 e trasformazioni (19 dicembre 2026)

La ricostruzione candidata locale hyp_fix + hyp_rand / epoch 50 è stata riconciliata internamente:
- 5.120 trial directory sorgente; 427 checkpoint esclusi dai filtri GHRP originali (1 NaN, 426 oltre soglia 5); 4.693 conservati.
- weights.npy coincide bit-per-bit con la vectorizzazione di stl10/dataset.pt nell'ordine upstream train/test/validation, shape (4693,2864), float32.
- tutti i 4.693 state_dict hanno una firma parametrica uniforme: indici [0,3,6,9,11], 2.864 parametri.
- quattro rappresentanti × cinque trasformazioni hidden-unit hanno superato 20/20 test di equivalenza in eval() su input sintetici; errore assoluto massimo 9.54e-7.

Queste sono verifiche di provenienza locale e correttezza dell'operatore, non risultati di rilevabilità steganografica e non una replica esatta del dataset author-side. In base alla revisione dello scope del 19 dicembre, WP1 è chiuso con limitazioni e WP2 procede sulla sola CNN D1 candidata. Il controllo esteso su 12 host è il gate tecnico attuale. Dettagli in docs/scope-revision-original-research-2026-12-19.md e reports/d1-function-preserving-permutation-validation-results-2026-12-19.md.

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
