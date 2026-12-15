# Neural Weight Steganalysis — MLS

Progetto di ricerca per l'esame *Machine Learning and Security*.

## Domanda di ricerca

> How detectable are permutation-coded payloads in pretrained neural network checkpoints when compared against host-matched, function-preserving benign permutations, and under which conditions can few-shot white-box detectors trained on value-changing embeddings generalize to this setting?

La direzione scientifica è subordinata a un requisito operativo: **prima si comprende e si valida la baseline Model X-Ray (Milestone 1)**. Non si implementano ancora encoder permutation-only o nuovi detector.

## Stato

- **Milestone 0 — audit e ambiente:** documentazione, provenance tracking e ambiente CPU isolato preparati. Plot-only upstream e GF sintetico smoke test superati; non sono risultati scientifici.
- **Milestone 1 — Model X-Ray originale:** in corso sulla replica D1 STL10. Il preprocessed zoo `seed` è stato caricato e il metodo GHRP originale ha estratto `(7650, 2864)` float32; il relativo audit conferma 1.000 trial distinti × 51 epoch, con split GHRP 700/150/150 senza overlap di trial. `hyp_fix` e `hyp_rand` sono stati verificati sui rispettivi raw; l'unico trial interamente escluso in `hyp_rand` supera la soglia originale in tutti i 51 checkpoint. La scelta più coerente con la guida journal-era è `hyp_fix + hyp_rand` con il solo epoch 50 (4.693 checkpoint conservati da 5.120 trial, contro i circa 5.000 dichiarati), ma resta provvisoria perché il downloader include anche `seed` e l'entry point non documenta la creazione di `stl10/dataset.pt`. Il conteggio epoch-50 supporta questa ricostruzione, ma non ne prova la provenienza esatta. La ricostruzione candidata adotta epoch 50, ma la scelta resta da confermare sul protocollo journal; non concateniamo i pickle per-zoo alla cieca. Il runner Exp 1 ricampiona singoli snapshot dopo la concatenazione; il possibile overlap cross-epoch train/test è registrato come comportamento upstream da preservare nella replica e valutare separatamente. Nessun detector è ancora stato addestrato.
- **Produzione sperimentale MLS:** non iniziata. Verrà dopo la replica della baseline, mantenendo distinti i risultati originali e le estensioni permutation-only.
- I risultati dell'articolo, i CSV pre-calcolati upstream, gli smoke test e i risultati che produrremo noi devono restare chiaramente distinti. Il registro aggiornato e le discrepanze D1 sono in `docs/m0-audit.md` e `docs/e0-reproduction-plan.md`.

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
