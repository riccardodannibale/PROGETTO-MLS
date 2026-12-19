# Revisione dello scope — dalla replica al contributo originale

Data decisione: 19 dicembre 2026  
Progetto: Beyond Value-Based Neural Weight Steganalysis: Detectability of Permutation-Coded Payloads in Pretrained Checkpoints

## Decisione

**La replica esatta di Model X-Ray esce dal percorso critico del progetto. WP1 è chiuso con limitazioni documentate; la ricerca originale permutation-only procede con una revisione esplicita dello scope.**

Questa è una decisione gestionale sul perimetro del progetto, non l'affermazione che la replica sia impossibile in assoluto e non una certificazione di equivalenza ai risultati del paper. Gli esperimenti già eseguiti restano archiviati come diagnostica tecnica e confronto limitato; non verranno ripetuti per inseguire la riproduzione paper-faithful con gli artefatti attualmente disponibili.

La revisione va resa esplicita al docente/supervisore se la consegna richiede formalmente la replica integrale come prerequisito. Il lavoro sperimentale originale qui definito non deve però restare fermo in attesa di nuove sweep Model X-Ray.

## Perché fermare WP1

Evidenze verificate:
- D1 candidato locale hyp_fix + hyp_rand, epoch 50: 4.693 state_dict, internamente coerenti e con un'unica firma parametrica; resta una ricostruzione candidata non author-confirmed.
- Run FSL UB da 690 osservazioni: esecuzione tecnicamente completa, ma usa il ramo random-payload perché MODELXRAY_PAYLOAD_FILE non era configurato.
- Le accuratezze classwise a0 e ai non sono ricostruibili dai CSV aggregati: il runner pinned concatena benigno e attaccato, valuta una volta e salva solo centroid e nn; non salva predizioni, embeddings o detector checkpoint.
- Pilot classwise separati disponibili solo per X=1,22,23 usano il payload sintetico inerte E1 A e non sono appaiati al run da 690 righe.
- E0-B MaleficNet non è stato eseguito perché gli artefatti D2/D4 necessari non sono presenti nell'inventario locale registrato.
- E0-C è un audit descrittivo delle cache, non un confronto completo e appaiato delle baseline.

Conclusione: **NO-GO per dichiarare una replica paper-faithful con i materiali e gli output correnti.** Nessun'altra sweep Model X-Ray è autorizzata nel piano corrente.

## Nuovo perimetro sperimentale consegnabile

Si concentra la tesi su una coorte primaria e una domanda falsificabile: distinguere una permutazione steganografica da una permutazione benigna function-preserving applicata allo stesso host.

| WP | Nuovo stato | Deliverable |
|---|---|---|
| WP0 — ambiente e provenance | COMPLETATO | repository, ambiente e manifest |
| WP1 — Model X-Ray | CHIUSO CON LIMITAZIONI | report dei limiti e dei risultati diagnostici, nessuna pretesa di replica |
| WP2 — permutazioni function-preserving | ATTIVO, scope D1 CNN | operatori CNN verificati su host multipli; MLP/ResNet rinviati |
| WP3 — ordinamenti nativi | COMPLETATO — H1 positivo | audit contenuto-posizione host-held-out; 8/8 test sopra chance e null |
| WP4 — benchmark benign-vs-stego | COMPLETATO — WP4A/WP4B/WP4C PASS | decoding, preservazione funzione, baseline e controlli anti-leakage |
| WP5 — detection/transfer | COMPLETATO sul perimetro D1 — WP5A oracle, WP5B position-sensitive, WP5C few-shot senza segnale target | oracle, detector position-sensitive e trasferimento value-changing |
| WP6 — teoria e scrittura | COMPLETATO | teorema support gap, interpretazione dei risultati e relazione finale in report/final-report.md |

### Restrizione architetturale

La coorte primaria è la CNN piccola GHRP STL10 osservata in D1 (4.693 checkpoint candidati, 2.864 parametri per stato). Non si promettono risultati su MLP o ResNet18 nel nucleo consegnabile. La generalizzazione ad altre architetture diventa estensione/future work, salvo tempo e disponibilità di coorti comparabili.

Il motivo è metodologico: prima si vuole costruire un benchmark appaiato e privo di leakage su una geometria reale completamente ispezionata, anziché combinare checkpoint eterogenei senza poter controllare la provenienza.

## Piano di esecuzione aggiornato

1. **WP2 — estendere il test operator:** 12 host selezionati (due radici GHRP × tre split × due strati dropout), cinque seed di permutazione per host, cinque casi (quattro layer singoli più combinazione), 300 verifiche totali. Tutti i test in FP32/eval, con logits, classi, schema, multiset bitwise e round-trip byte-exact. È un controllo tecnico, non training.
2. **WP3 — audit H1:** definire un canonicalizer pubblico e deterministico per ogni layer; misurare se il contenuto del neurone predice la posizione nativa con split per host. Usare il test GHRP predefinito e confrontare col caso uniforme. Nessun detector steganografico in questa fase.
3. **WP4 — costruzione appaiata:** per ciascun host, generare varianti benigne e stego a partire dallo stesso state_dict; non separare mai varianti dello stesso host tra train e test. Codificare payload con una mappa di rango verificabile e registrare side-information/chiavi.
4. **WP5 — valutazione:** baseline permutation-invariant, detector permutation-specific e trasferimento value-based; metriche primarie AUROC, AUPRC, TPR@FPR 1% e 0,1%, con bootstrap raggruppato per host.
5. **WP6 — interpretazione:** confrontare risultati empirici col limite support-gap e distinguere rilevazione di un riordino dalla rilevazione del payload.

## Regole anti-dispersione

- Nessun altro training/replica Model X-Ray senza una nuova domanda scientifica che lo giustifichi.
- Nessun detector prima che WP4 produca un benchmark benign-vs-stego appaiato.
- Nessuna espansione a MLP/ResNet prima di avere risultati validi sulla coorte CNN primaria.
- Nessun confronto originale-vs-stego come test primario: il controllo negativo primario è la permutazione benigna host-matched.
- Nessuna variante dello stesso host può comparire in più split.
- I parametri non si modificano: si riordinano solo unità e assi consumer corrispondenti.
- La baseline basata sul multiset dei pesi deve essere al caso; altrimenti c'è leakage o un errore nella costruzione dei dati.
- Ogni esperimento ha manifest, seed, hash, commit, script, output grezzo e report.

## Stato WP2 al momento della revisione

La validazione preliminare D1 ha superato 20/20 casi su quattro checkpoint rappresentativi, incluse:
- logits allclose (errore assoluto massimo 9.53674316e-7; ATOL=1e-5, RTOL=1e-4);
- classi argmax identiche;
- schema parametri invariato;
- multiset globale dei bit-pattern float32 invariato;
- inverse round-trip byte-exact.

Questo PASS preliminare non è esteso a tutta la coorte. Il test pianificato su 12 host × 5 seed × 5 trasformazioni è il gate tecnico successivo prima di costruire il dataset WP4.

## Tracciamento e approvazione

Questa decisione aggiorna la pianificazione tecnica sulla base della richiesta esplicita di procedere con il contributo originale. Se il docente richiede ancora E0-A/B/C come prerequisito, la deviazione va comunicata e approvata; non si deve però descrivere il lavoro svolto come replica riuscita.

## Esito WP2 esteso — 19 dicembre 2026

La validazione estesa è stata eseguita: **12 host × 5 seed × 5 trasformazioni = 300/300 PASS, zero failure**. Per tutti i casi sono passati i controlli su logits (ATOL 1e-5, RTOL 1e-4), argmax, schema, multiset dei bit-pattern float32 e round-trip byte-exact. Errore assoluto massimo riportato 2.3841858e-6. Dettagli in `reports/d1-expanded-function-preserving-validation-results-2026-12-19.md`.

Questo risultato chiude il gate dell'operatore per la CNN small D1 candidata sul campione stratificato selezionato; non equivale a testare tutti i 4.693 host né dimostra rilevabilità steganografica. WP3/H1 è il prossimo esperimento.


## WP3/H1 — protocollo registrato (19 dicembre 2026)

Il protocollo non usa la distribuzione della permutazione residua dopo un canonicalizer basato sugli stessi pesi. Testa direttamente se la posizione nativa è predicibile cross-host da firme content-only (pesi entranti e uscenti ordinati + bias), con split GHRP host-disjoint. Probe lineare e non lineare; test primario top-1 position accuracy, null Monte Carlo da permutazione delle etichette dentro ciascun host, bootstrap cluster per host e correzione Holm. Script: scripts/diagnostics/audit_d1_native_order_content_prediction.py. Protocollo: docs/wp3-native-order-content-prediction-protocol-2026-12-19.md. Un risultato negativo vale soltanto per questa famiglia di firme/probe e non dimostra uniformità assoluta.

## Esito WP3/H1 — 19 dicembre 2026

L'audit pre-registrato è stato eseguito sul cohort candidato D1 con split GHRP host-disjoint (3.286 train, 704 validation, 703 test). La predizione della posizione nativa è stata valutata su conv1, conv2, conv3 e fc1, con LogisticRegression e HistGradientBoosting, usando firme di pesi entranti ordinati + pesi uscenti del consumer ordinati + bias.

Nel test set le accuracy top-1 lineari/non lineari sono rispettivamente: conv1 0,2043/0,2621 (chance 0,1250); conv2 0,2477/0,2888 (chance 0,1667); conv3 0,3499/0,3748 (chance 0,2500); fc1 0,0896/0,1963 (chance 0,0500). Tutti gli otto test hanno p empirico 0,000999 su 1.000 permutazioni null; IC bootstrap per host al 95% sopra chance in tutti i casi. Il limite conservativo per otto confronti è 0,007992.

Conclusione: H1 riceve supporto positivo per la famiglia di firme/probe pre-registrata. La posizione nativa è predicibile cross-host da descrittori content-only nella coorte candidata. Ciò non dimostra che tutte le dipendenze siano recuperabili e non equivale a distinguere stego da benigno.

Report completo: reports/wp3-h1-native-order-content-prediction-results-2026-12-19.md. Metriche CSV SHA256 68d4e3c013a04d5481e555096131335c588931a0b02d0f8123a735bd9b14a68e. Le analisi per sottogruppo root/dropout/attivazione e l'estrazione delle top-3 dal CSV restano da esaminare.

**Decisione:** WP3 è chiuso; WP4 è il prossimo gate. Nessun detector viene addestrato prima della costruzione e validazione del benchmark appaiato benign-vs-stego.
## WP4A — preflight canonicalizer pubblico registrato

Prima della generazione del benchmark benign-vs-stego, si verifica che il canonicalizer basato sulla stessa firma content-only di WP3 (pesi entranti ordinati + pesi uscenti del consumer ordinati + bias) produca un rappresentante unico e indipendente dall'ordine corrente. Le firme duplicate bloccano l'host: non si usa l'indice nativo come spareggio.

Il controllo copre tutti i 4.693 host D1 e cinque permutazioni casuali per host (23.465 controlli attesi). Per ciascuno si richiedono mapping inverso esatto, canonical state_dict byte-exact, schema invariato e multiset bitwise invariato. Nessun payload viene codificato e nessun detector è addestrato.

Spazio di permutazione: S8 × S6 × S4 × S20, ordine N=1.695.074.842.996.107.116.544.000.000, log2(N)=90,4534. Le capacità WP4B iniziali sono 16/32/64/90 bit, con q=2^b/N. Protocollo e script: docs/wp4-canonicalizer-preflight-protocol-2026-12-19.md e scripts/diagnostics/audit_d1_canonicalizer_equivariance.py.

WP4B è subordinato al PASS di WP4A. Il rango e il payload verranno mantenuti nei metadati di audit, non nelle feature dei detector. La condizione pubblica con canonicalizer noto sarà distinta dalle condizioni con chiave o side-information nascosta.
## WP4A — esito del canonicalizer preflight (19 dicembre 2026)

Il preflight full-cohort è stato eseguito con PASS: **4.693/4.693 host**, zero firme duplicate, zero tie totali; **23.465/23.465** permutazioni verificate (cinque per host), zero failure. Il test copre recupero dell'inversa, identità byte-exact del rappresentante canonico, schema e multiset dei bit-pattern float32.

Report: reports/wp4a-canonicalizer-equivalence-results-2026-12-19.md. CSV host locale SHA256 364bbad598680ebb4751607ea3a50be60c7b62709f7419099af0e408882da21b.

Questo PASS sblocca WP4B ma non costituisce un risultato di steganalisi: non sono ancora stati creati payload, coppie benign/stego materializzate o detector.

## WP4B — schema di benchmark registrato

Il prossimo esperimento crea un manifest riproducibile con 10 coppie per host e per capacità b=16/32/64/90 bit: benign rank uniforme in [0,N), stego rank codificato da un payload inerte uniforme tramite una trasformazione affine pubblica e invertibile modulo N. N=8!×6!×4!×20!=1.695.074.842.996.107.116.544.000.000. Le coppie rimangono nel rispettivo split host GHRP; si attendono 187.720 coppie e 375.440 varianti, definite da ranghi e non da checkpoint salvati in duplicato. Il payload e i ranghi non sono feature per i detector.

Protocollo: docs/wp4b-paired-permutation-manifest-protocol-2026-12-19.md; script: scripts/diagnostics/build_d1_paired_permutation_manifest.py. WP5 resta bloccato fino a rank/decoder validation, materializzazione con preservazione della funzione, controllo split, baseline permutation-invariant e anti-leakage.
## WP4B — esito del manifest appaiato (19 dicembre 2026)

Il generatore ha completato con `PAIR_MANIFEST=MANIFEST_READY`: 4.693 host, 4.693 canonical groups unici, 187.720 coppie e 375.440 varianti ricostruibili. Dieci repliche con reinserimento per host e capacità 16/32/64/90 bit. Coppie per split: train 131.440, validation 28.160, test 28.120; 46.930 per ciascuna capacità.

Self-test: 1.003 rank/unrank e 1.011 payload encode/decode; `gcd(A,N)=1`. I benigni ricadono nel supporto stego in 0/46.930 casi per 16/32/64 bit e 34.435/46.930 per 90 bit (q teorico 0,730315859). CSV host SHA256 545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c; pair CSV SHA256 8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf.

Il deliverable è un manifest compatto e ricostruibile, non 375.440 file modello. Nessun detector o checkpoint permutato è stato scritto. Report: reports/wp4b-paired-permutation-manifest-results-2026-12-19.md.

**Decisione:** WP4B completato come generazione manifest; WP4C deve verificare mapping ranghi dai checkpoint trasformati, decoding esatto, preservazione della funzione, invarianti e baseline permutation-invariant prima di sbloccare WP5.
## WP4C — validazione di varianti materializzate registrata

Il prossimo run verifica il codec dai tensori trasformati, senza prendere il rango del manifest come risultato: canonicalizza la variante, inverte l'ordine osservato, ricostruisce il group rank e decodifica il payload. Il campione predefinito è 12 host stratificati × 4 capacità × 3 repliche × 2 classi = 288 varianti in memoria.

Per ogni variante si controllano canonical round-trip byte-exact, schema, multiset bit-pattern float32, logits `allclose` e classi argmax identiche. Il multiset globale è una baseline esattamente permutation-invariant: se la sua hash coincide per benign e stego dello stesso host, qualunque metodo basato solo su questa feature riceve input identici.

Protocollo: docs/wp4c-materialized-pair-validation-protocol-2026-12-19.md. Script: scripts/diagnostics/validate_d1_wp4c_materialized_pairs.py. Gli hash SHA-256 dei CSV WP4B sono fissati nello script per impedire di validare accidentalmente un manifest differente. WP5 resta bloccato fino al risultato di WP4C.

**Limite del controllo benigno WP4B:** benigno è qui definito come permutazione sintetica uniforme del gruppo function-preserving, host-matched al checkpoint canonico. Non è un campione empirico di riordinamenti prodotti da training, esportazione o trasformazioni operative di modelli. La tesi deve delimitare le conclusioni a questo null sintetico; controlli naturali sono un'estensione separata.
## WP4C — esito della validazione delle varianti materializzate

PASS su 12 host stratificati, 144 coppie e 288 varianti in memoria. Recupero del rango dai tensori trasformati 288/288; decoding stego/support benigno 288/288; canonical round-trip byte-exact, canonical hash, schema, multiset bit-pattern, logits allclose e classi identiche 288/288; zero failure. CSV varianti locale SHA256 `863e1e2e9dbb313e2e5084922dc773f3d9e5941eccb7b3adec2b13759175ef18`.

Questo è un controllo tecnico campionario su 12 host con input sintetici CPU FP32/eval; non dimostra risultati di detection e non copre tutte le 375.440 varianti. Report: reports/wp4c-materialized-pair-validation-results-2026-12-19.md.

## WP5 — ordine degli esperimenti

WP5A quantifica il support-membership oracle con canonicalizer/codec pubblici e formalizza il baseline permutation-invariant esatto. WP5B sviluppa detector position-sensitive usando le coordinate native, con split rigoroso per host e testset GHRP bloccato. WP5C valuta il transfer da detector addestrati su embedding value-changing. Nessun ID host, rank, payload, seed, path o metadata di generazione può essere usato come feature del detector.
## WP5A — oracle e baseline invariant pre-registrati

WP5A valuta sul manifest completo l'oracle di support-membership nel regime pubblico canonicalizer+codec: per ogni rango benign/stego si verifica la membership nel supporto `2^b`, si ricontrollano i flag del manifest e si decodifica il payload stego. Il risultato viene riportato per split e capacità con AUROC/AUPRC della score binaria, FPR/TPR empirici e bootstrap cluster per host del FPR benigno; i limiti randomized TPR@FPR sono calcolati analiticamente da `q=2^b/N`.

Il controllo permutation-invariant usa il multiset globale dei bit-pattern float32. Essendo identico per benign e stego dentro ogni coppia appaiata, il baseline ha AUROC=AUPRC=0,5 e non è un detector addestrato.

Protocollo e script: docs/wp5a-oracle-and-invariant-baseline-protocol-2026-12-19.md e scripts/diagnostics/evaluate_d1_wp5a_oracle_baselines.py. Nessun detector viene addestrato in WP5A; WP5B/WP5C seguiranno dopo la sua esecuzione.
## WP5A — risultati dell'oracolo pubblico e baseline invariant (19 dicembre 2026)

WP5A è stato eseguito sull'intero manifest WP4B: 187.720/187.720 verifiche benign e 187.720/187.720 decodifiche stego. Testset host-held-out: 703 host e 7.030 coppie per capacità. Le metriche per 16/32/64/90 bit sono riportate nel report `reports/wp5a-oracle-and-invariant-baseline-results-2026-12-19.md`.

Risultati testset: 16 bit q=3.86625996e-23, AUROC/AUPRC=1/1, FPR empirico=0; 32 bit q=2.53379213e-18, AUROC/AUPRC=1/1, FPR=0; 64 bit q=1.08825543e-08, AUROC/AUPRC=1/1, FPR=0; 90 bit q=0.730315859, support FPR=0.737269, AUROC=0.631366, AUPRC=0.575616. Il limite randomized oracle a 90 bit è TPR=0.013693 a FPR 1% e TPR=0.001369 a FPR 0,1%. FPR=0 a 16/32/64 bit è empirico sul campione finito, mentre q teorico resta positivo.

Il baseline basato soltanto sul multiset globale dei bit-pattern float32 è identico per i due membri di ogni coppia host-matched: AUROC=AUPRC=0,5, con TPR attesa alpha soltanto tramite randomizzazione dei pareggi. Nessun detector è stato addestrato.

WP5B è il prossimo esperimento: detector position-sensitive da tensori raw in ordine nativo, con divieto di usare rank/payload/host ID/pair ID/seed/path/split o altri metadati di generazione come feature. Il test di 703 host resta sigillato fino alla valutazione finale. Si mantiene il limite del null benign sintetico uniforme e della coorte D1 candidata non author-confirmed.
## WP5B — protocollo del detector position-sensitive preregistrato

Il passo successivo è un classificatore logistico lineare SGD sui soli 2.864 valori float32 dei tensori nell'ordine osservato, con standardizzazione train-only e un modello per payload capacity. Lo script genera le varianti dai ranghi manifest ma non passa rango, payload, host/pair ID, seed, path, split o altri metadati all'estimatore. Train/validation/test restano host-disjoint (3.286/704/703). Le metriche primarie sono AUROC, AUPRC, TPR@FPR 1% e 0,1%, con bootstrap cluster per host.

Protocollo: `docs/wp5b-position-sensitive-detector-protocol-2026-12-19.md`. Script: `scripts/diagnostics/train_d1_wp5b_position_sensitive.py`. Questo esperimento misura una baseline learned position-sensitive semplice, non una replica di Model X-Ray né il transfer WP5C.
## WP5B — esito del detector position-sensitive (19 dicembre 2026)

Il run host-held-out è terminato con `WP5B_POSITION_SENSITIVE=COMPLETED`. Il classificatore SGD logistic riceve soltanto i 2.864 valori float32 grezzi in ordine di tensore; scaler stimato solo sui 3.286 host train. Validation: 704 host; test indipendente: 703 host, 7.030 coppie per capacità.

| b | AUROC validation | AUPRC validation | AUROC test | AUPRC test | TPR ROC @ FPR 1% | TPR ROC @ FPR 0,1% |
|---:|---:|---:|---:|---:|---:|---:|
| 16 | 0,7832 | 0,7724 | 0,7815 | 0,7782 | 0,0962 | 0,0477 |
| 32 | 0,7359 | 0,7259 | 0,7278 | 0,7274 | 0,0856 | 0,0410 |
| 64 | 0,4997 | 0,5010 | 0,4960 | 0,4971 | 0,0073 | 0,0006 |
| 90 | 0,4965 | 0,4970 | 0,4967 | 0,4985 | 0,0100 | 0,0014 |

Il detector lineare mostra separazione cross-host a 16/32 bit, ma non a 64/90 bit. Rispetto all'oracolo pubblico WP5A, resta un divario sostanziale: la separabilità con side-information esatta non implica che il segnale sia facilmente apprendibile dai soli tensori.

Le TPR@FPR sono massimi empirici sulla ROC del test e quindi descrittivi, non stime ottenute applicando una soglia calibrata su validation. AUROC/AUPRC sono i confronti threshold-free primari. IC bootstrap cluster per host (500 repliche) sono nel CSV locale; il log condiviso non ne mostra i valori.

Metrics CSV SHA256: `052cbc0c370fbe9a3ab2b149283b4dfbc4d524b5626d2284ce8776c3bda3e619`. Report: `reports/wp5b-position-sensitive-detector-results-2026-12-19.md`.

WP5B è chiuso come prima baseline learned. WP5C è il prossimo esperimento: trasferimento da embedding/detector value-changing, mantenendo esclusi i metadati di rango/payload e gli identificativi come feature.
## WP5C — protocollo preregistrato di trasferimento few-shot (19 dicembre 2026)

WP5C valuterà se l'embedding FSL OSL Siamese addestrato nel source value-changing X-LSB trasferisce alla distinzione permutation-only. Sono previsti tre source detector separati con X=1/8/23 e supporto 3 clean + 3 value-changed host scelti dal solo train GHRP. Si usa il payload E1-A (358 byte, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`), documentato come sintetico e inerte, non payload malware e non replica paper-faithful.

Target: 703 host test × quattro capacità 16/32/64/90 bit × WP4B repliche 0/4/9 = 8.436 coppie host-matched per source detector. Il target riceve solo GF images a x=0 dei checkpoint permutati; il rank è usato esclusivamente nel generatore offline e non è feature o input del modello. Readout predefiniti centroid e 1-NN, senza segno ricalibrato post-hoc. Source-domain validation/test è riportato come controllo di apprendimento X-LSB in-domain.

Metriche target: AUROC/AUPRC principali, TPR punti della ROC test solo descrittivi e bootstrap cluster per host (500 repliche). TPR@FPR non sono soglie calibrate su validation. La conclusione, qualunque sia il risultato, resta circoscritta a OSL Siamese, support 3+3, E1-A source, D1 candidato e null benign uniforme sintetico.

Protocollo: `docs/wp5c-fsl-to-permutation-transfer-protocol-2026-12-19.md`. Script: `scripts/diagnostics/run_d1_wp5c_fsl_transfer.py`. Prima del training si richiede py_compile e preflight read-only `--preflight-only`; nessun training inizia se `WP5C_PREFLIGHT=PASS` non è stampato.
### WP5C — esito preflight (19 dicembre 2026)

Preflight read-only eseguito dall'utente: `py_compile` PASS e `WP5C_PREFLIGHT=PASS`. Lo script ha ispezionato 4.693/4.693 host; verifiche hash D1, weights.npy, payload E1-A, manifest e CSV WP4B/WP4C, concordanza di canonical hash e split, multiset dei vettori flattenati, 703 host test e 8.436 coppie target tutte superate. Nessun detector addestrato e nessuna output directory di training creata. Stato WP5C: **preflight superato, run few-shot da avviare**.

### WP5C — primo run parziale (19 dicembre 2026)

L'esecuzione utente ha completato X=1 e inferito 8.436/8.436 coppie target. Il controllo source in-domain è vicino al caso: validation AUROC centroid/1-NN 0,5000/0,5000; test 0,5000/0,5001. Target AUROC centroid/1-NN: 16 bit 0,5024/0,4937; 32 bit 0,5050/0,5077; 64 bit 0,4963/0,5044; 90 bit 0,5003/0,5038. AUPRC anch'esse circa 0,5.

Il run si è fermato mentre scriveva il CSV combinato delle metriche: csv.DictWriter aveva inferito i fieldnames solo dalle righe source e ha rifiutato i campi presenti nelle righe target. Le score CSV source/target e i pesi/support del modello X=1 risultano precedenti al punto di crash nel flusso dello script; X=8/23 non sono stati addestrati. Quindi non è un risultato conclusivo di transfer e WP5C resta aperto.

Lo script è stato aggiornato con writer a unione dei campi e ripresa controllata --resume: accetta solo un manifest FAILED con la firma di questo errore, esattamente il solo modello X=1, score CSV completi, provenienza e hash degli artefatti validi; ricalcola gli aggregati X=1 dai punteggi salvati e continua con X=8/23 senza ripetere l'inferenza X=1. Fix registrato nel commit 6fad2a541a351db1b3f41eb254fe20f8605d39d4ddf148ce2a70cd23ae93ca6a; la correzione deve ancora superare il py_compile e il comando --resume nell'ambiente utente.

### WP5C — completamento del run (19 dicembre 2026)

L'utente ha verificato la versione corretta con `py_compile` e ha eseguito `--resume`. X=1 è stato recuperato dai punteggi esistenti; X=8 e X=23 sono stati poi addestrati e valutati. Il run ha prodotto tre modelli, 8.436 coppie target per modello e termina con `WP5C_TRANSFER=COMPLETED`.

Il controllo source è positivo per X=8 (test AUROC centroid/1-NN 0,8643/0,9240) e X=23 (0,9453/0,9464); X=1 è al caso (0,5000/0,5001). Tuttavia tutti i risultati target AUROC/AUPRC sono prossimi a 0,5 nelle capacità 16/32/64/90 bit e con entrambi i readout. Range AUROC target 0,4870–0,5082; range AUPRC 0,4817–0,5091.

Conclusione: il detector few-shot OSL Siamese addestrato su segnali value-changing X-LSB non si trasferisce in modo utile al task permutation-only, anche quando il controllo sorgente X=8/23 è forte. È un risultato negativo circoscritto alla famiglia, support 3+3, E1-A sintetico/inerto, D1 candidata e null benign uniforme; non è una dimostrazione universale. Il payload sorgente non è quello malware del paper e WP5C non è una replica paper-faithful.

Report: `reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md`. SHA-256 CSV target `8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473`. WP5C è chiuso secondo protocollo; il progetto passa a WP6 — derivazione teorica e scrittura della relazione.


## Chiusura del progetto — 19 dicembre 2026

Il progetto sperimentale è chiuso per il perimetro concordato: CNN small GHRP STL10, coorte candidata D1 (4.693 checkpoint, 2.864 parametri), codec affine pubblico e null benign uniforme sintetico. WP2–WP5 sono completati; WP6 ha integrato la derivazione del support gap, il confronto fra oracle, detector position-sensitive e transfer few-shot, la discussione e la relazione finale.

Il teorema centrale stabilisce che, se il benigno è uniforme su uno spazio di cardinalità N e lo stego è uniforme su un supporto pubblico di cardinalità M=2^b, allora q=M/N e il miglior detector di support membership soddisfa TPR_max(alpha)=min(1, alpha/q). La relazione include la dimostrazione e l'estensione condizionale per un supporto segreto uniforme. L'estensione con chiave è teorica e non è stata validata sperimentalmente.

Conclusione empirica: WP5A quantifica l'oracle pubblico; WP5B rileva un segnale learned a 16/32 bit ma non a 64/90; WP5C mostra che i modelli X=8/23 apprendono il task X-LSB sorgente ma non trasferiscono in modo utile al task permutation-only. Questo non dimostra l'impossibilità universale del transfer.

**Limitazioni non negoziabili nella consegna:** D1 è una ricostruzione candidata non author-confirmed; WP1 Model X-Ray è chiuso con limitazioni e non si dichiara una replica paper-faithful; il benign null è sintetico e uniforme, non una raccolta empirica di riordinamenti di pipeline reali; i risultati non si estendono automaticamente ad architetture diverse. WP1 richiede comunicazione trasparente al docente se la replica integrale è un prerequisito formale.

Relazione completa: `report/final-report.md`. Il repository contiene il sorgente Markdown; le versioni Word e PDF sono distribuite come allegati separati.

La chiusura tecnica del progetto non equivale a valutazione o accettazione formale da parte del docente.
