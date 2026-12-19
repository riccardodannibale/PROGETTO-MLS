# Stato progetto MLS — decisione corrente

Data aggiornamento: 19 dicembre 2026

## Revisione dello scope adottata

**WP1 Model X-Ray: CHIUSO CON LIMITAZIONI. WP2–WP5 COMPLETATI sullo scope D1. WP6 COMPLETATO: teoria e relazione finale integrate.**

| WP | Stato corrente |
|---|---|
| WP0 — setup e provenienza | COMPLETATO |
| WP1 — replica Model X-Ray | CHIUSO CON LIMITAZIONI (NO-GO per replica esatta) |
| WP2 — permutazioni function-preserving | OPERATOR GATE PASS: 300/300 su 12 host D1 small CNN |
| WP3 — audit ordinamenti nativi | COMPLETATO — H1 positivo su 8/8 test primari |
| WP4A — canonicalizer pubblico | COMPLETATO — 4.693/4.693 host, 23.465/23.465 controlli |
| WP4B — manifest coppie benign/stego | COMPLETATO — 187.720 coppie, 375.440 varianti ricostruibili |
| WP4C — decoding e funzione | COMPLETATO — 288/288 varianti, zero errori |
| WP5A — oracle pubblico e baseline invariant | COMPLETATO — 187.720/187.720 support checks benign e 187.720/187.720 decoding stego; report PASS |
| WP5B — detector position-sensitive | COMPLETATO — AUROC test 0,7815/0,7278 a 16/32 bit; circa 0,5 a 64/90 bit |
| WP5C — transfer da embedding value-changing | COMPLETATO — 3 source detector; X=8/23 source-positive; nessun transfer target (AUROC circa 0,5) |
| WP6 — limite teorico e scrittura | COMPLETATO — teorema support gap, discussione integrata e relazione finale |

### Ultimo risultato — WP4C

Il test host-stratified ha verificato 12 host, 144 coppie e 288 varianti in memoria (repliche 0/4/9, capacità 16/32/64/90 bit). Il rango applicato è stato recuperato dai tensori del checkpoint 288/288 volte; decoding del payload stego e support check benigno 288/288; canonical round-trip byte-exact, canonical hash, schema, multiset globale dei bit-pattern float32, logits allclose e classi argmax identiche 288/288. Zero failure e zero collisioni esatte benign/stego nel campione.

CPU FP32, eval mode, input sintetici deterministici. Nessun checkpoint modificato è stato scritto su disco e nessun detector è stato addestrato. Il risultato è un controllo tecnico su 12 host, non una validazione di tutte le 375.440 varianti né una misura di rilevabilità.

Report: reports/wp4c-materialized-pair-validation-results-2026-12-19.md. CSV varianti locale SHA256 863e1e2e9dbb313e2e5084922dc773f3d9e5941eccb7b3adec2b13759175ef18.

### WP5A — risultato PASS

L'evaluator full-manifest ha completato 187.720/187.720 verifiche del supporto benign e 187.720/187.720 decoding dei payload stego. Sul testset (703 host, 7.030 coppie per capacità):

| Payload | q=2^b/N | TPR support | FPR support | AUROC | AUPRC | TPR @ 1% | TPR @ 0,1% |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 3,8663e-23 | 1,000 | 0,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| 32 bit | 2,5338e-18 | 1,000 | 0,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| 64 bit | 1,0883e-08 | 1,000 | 0,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| 90 bit | 0,730316 | 1,000 | 0,737269 | 0,631366 | 0,575616 | 0,013693 | 0,001369 |

Per 16/32/64 bit il FPR=0 è empirico sul campione finito, non il valore teorico: q è piccolo ma positivo. A 90 bit l'overlap del supporto è ampio e l'oracolo ha TPR massima circa 0,1369% a FPR 0,1%. La baseline basata solo sul multiset globale dei bit-pattern è esattamente invariata fra benign/stego e ha AUROC=AUPRC=0,5; TPR attesa alpha solo con tie-breaking randomizzato.

CSV locale SHA256 `6b797262d6251381bf30e836d49d0e3e7eea8ce8eccff561af5e7c9bb3e7041e`. Nessun checkpoint caricato/materializzato e nessun detector addestrato. Report: reports/wp5a-oracle-and-invariant-baseline-results-2026-12-19.md.


### WP5B — risultato del primo detector learned

Il run è terminato con `WP5B_POSITION_SENSITIVE=COMPLETED`. Tutti i 4.693 host sono stati canonicalizzati; preflight WP4B/WP4C PASS; i quattro modelli SGD logistic sono stati addestrati su 3.286 host e valutati su 704 validation e 703 test host disgiunti.

| Payload | AUROC validation | AUPRC validation | AUROC test | AUPRC test | TPR ROC @ 1% FPR | TPR ROC @ 0,1% FPR |
|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 0,7832 | 0,7724 | 0,7815 | 0,7782 | 0,0962 | 0,0477 |
| 32 bit | 0,7359 | 0,7259 | 0,7278 | 0,7274 | 0,0856 | 0,0410 |
| 64 bit | 0,4997 | 0,5010 | 0,4960 | 0,4971 | 0,0073 | 0,0006 |
| 90 bit | 0,4965 | 0,4970 | 0,4967 | 0,4985 | 0,0100 | 0,0014 |

Il segnale learned è positivo per 16/32 bit e assente per 64/90 bit. L'oracolo WP5A, invece, separava perfettamente il supporto nel campione a 16/32/64 bit: l'apprendimento dai soli pesi grezzi non recupera il vantaggio della side-information esatta. Baseline permutation-invariant: AUROC=AUPRC=0,5.

Nota: le TPR@FPR riportate sono punti della ROC costruita sul test set; sono descrittive, non soglie fissate su validation e poi applicate al test. AUROC/AUPRC sono i confronti threshold-free primari. Lo script ha calcolato anche IC bootstrap cluster per host (500 repliche), ma i valori numerici non sono nel log condiviso e restano nel CSV locale.

Metrics CSV locale SHA256 `052cbc0c370fbe9a3ab2b149283b4dfbc4d524b5626d2284ce8776c3bda3e619`. Output: `$HOME/mlsec-local/runs/wp5b_position_sensitive_d1_20261219/`. Report: `reports/wp5b-position-sensitive-detector-results-2026-12-19.md`.

### WP5C — trasferimento few-shot preregistrato

**Esito preflight eseguito dall'utente — PASS (19 dicembre 2026, 14:22 CET).** `py_compile` completato; lo script ha ispezionato 4.693/4.693 checkpoint. Hash D1 dataset/weights e payload E1-A verificati; WP4B/WP4C manifest e CSV cross-check PASS; uguaglianza multiset tra vettori flattenati e `weights.npy` PASS; split 3.286/704/703 e selezione delle 8.436 coppie target PASS. Il run è terminato con `WP5C_PREFLIGHT=PASS`. Il preflight non ha addestrato detector e non ha creato l'output dir del run.
Protocollo: `docs/wp5c-fsl-to-permutation-transfer-protocol-2026-12-19.md`. Script: `scripts/diagnostics/run_d1_wp5c_fsl_transfer.py`.

Source: tre detector OSL Siamese FSL distinti, addestrati con supporto 3 clean + 3 X-LSB-modified host dal solo train GHRP, per X=1/8/23. Il payload source è E1-A sintetico/inerto, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`; non è il payload malware né un risultato paper-faithful di Model X-Ray.

Target: tutti i 703 host test, 4 capacità 16/32/64/90 bit e repliche WP4B 0/4/9, per 8.436 coppie host-matched per detector. Il modello riceve solo la rappresentazione GF raw del checkpoint permutato con x=0. Rango, payload target, canonicalizer, host/pair ID e metadata non entrano nell'embedding/detector. Readout source fissati: centroid e 1-NN, senza inversione post-hoc del segno.

Il protocollo include un controllo source in-domain su validation e test per verificare che ciascun detector abbia imparato X-LSB prima di interpretare il transfer. Il target riporta AUROC/AUPRC, TPR ROC descriptive e bootstrap cluster per host (500 repliche). Null benign resta la permutazione sintetica uniforme, D1 è candidate not author-confirmed.

**Prima fase obbligatoria — preflight read-only:** controllo py_compile e comando `--preflight-only`; deve verificare commit upstream, hash payload/weights/CSV, stati e conteggi dei manifest WP4B/WP4C, equivalenza multiset tra 4.693 vettori flattenati e `weights.npy`, split e copertura del target. Nessun training viene avviato dal preflight.

Comandi WSL completi nel protocollo. Il training parte solo dopo `WP5C_PREFLIGHT=PASS`.

### WP5C — primo run parziale e diagnosi (19 dicembre 2026)

Il run effettivo ha superato i controlli di input e ha completato il source detector X=1: source validation/test su 704/703 host e target su tutte le 8.436 coppie (703 host × 4 capacità × 3 repliche). Non sono stati avviati X=8 e X=23.

Source X=1: validation centroid AUROC/AUPRC 0,5000/0,5020; 1-NN 0,5000/0,5009. Test centroid 0,5000/0,5007; 1-NN 0,5001/0,5013. Il controllo source in-domain è quindi circa chance e non supporta l'affermazione che il detector X=1 abbia appreso il task X-LSB.

Target X=1 (AUROC/AUPRC): 16 bit centroid 0,5024/0,5033 e 1-NN 0,4937/0,4966; 32 bit 0,5050/0,5042 e 0,5077/0,5019; 64 bit 0,4963/0,4984 e 0,5044/0,5023; 90 bit 0,5003/0,5019 e 0,5038/0,5066. Nessun segnale di transfer evidente. TPR e IC bootstrap non sono stati emessi nel log perché il crash è avvenuto durante l'aggregazione finale del primo blocco.

Il crash è un bug di schema CSV: il writer derivava le colonne dalla prima riga source e poi incontrava colonne specifiche delle righe target. I file wp5c_source_scores_x1.csv, wp5c_target_scores_x1.csv e gli artefatti del modello X=1 erano già stati scritti prima dell'errore. WP5C resta INCOMPLETO; non dichiarare il transfer negativo in generale, perché gli altri livelli source X=8/23 non sono stati testati e X=1 non ha superato il proprio controllo in-domain.

Fix pubblicato nello script: unione stabile delle colonne CSV e opzione --resume, limitata al caso esatto di questo errore; verifica manifest, hash D1/WP4B/WP4C/payload, support host, hash dei tre artefatti source e conteggio/classi delle score rows; ricostruisce le metriche X=1 senza rifare training/inferenza e prosegue con X=8/23. Commit di fix: 6fad2a541a351db1b3f41eb254fe20f8605d39d4ddf148ce2a70cd23ae93ca6a. La nuova versione non è ancora stata verificata dall'utente con py_compile/--resume.

### WP5C — esito finale (19 dicembre 2026, 15:07 CET)

La ripresa è stata eseguita dall'utente dopo pull del fix. `py_compile` PASS; `--resume` ha recuperato X=1 dai CSV esistenti, verificato provenance e artefatti, ricalcolato gli aggregati senza riaddestrare né rieseguire inferenza su X=1, quindi ha addestrato e valutato X=8 e X=23. Tutti e tre i modelli hanno processato 8.436 coppie target ciascuno (16.872 varianti); il processo termina con `WP5C_TRANSFER=COMPLETED`.

Controllo sorgente test (AUROC centroid/1-NN): X=1 0,5000/0,5001; X=8 0,8643/0,9240; X=23 0,9453/0,9464. X=8 e X=23 riconoscono quindi il cambiamento X-LSB nel source domain; X=1 resta al caso. Source validation: X=1 0,5000/0,5000; X=8 0,8598/0,9120; X=23 0,9355/0,9362.

Target test (AUROC centroid/1-NN): X=1 — 16 bit 0,5024/0,4937; 32 bit 0,5050/0,5077; 64 bit 0,4963/0,5044; 90 bit 0,5003/0,5038. X=8 — 16 bit 0,5052/0,5021; 32 bit 0,5040/0,5026; 64 bit 0,4984/0,5038; 90 bit 0,4992/0,4928. X=23 — 16 bit 0,5056/0,4870; 32 bit 0,5082/0,5019; 64 bit 0,4982/0,5062; 90 bit 0,5000/0,4958. AUPRC target ugualmente prossime a 0,5 (range console 0,4817–0,5091).

Conclusione: nessun transfer utile del detector few-shot value-changing al benchmark permutation-only, anche per X=8/23 con forte controllo source. L'evidenza è circoscritta all'OSL Siamese, support 3+3, E1-A sintetico/inerto, livelli X testati, D1 candidata e benign null uniforme sintetico; non dimostra l'impossibilità generale del transfer o la rilevabilità contro riordini naturali di pipeline reali. E1-A non è il payload malware del paper, quindi WP5C non è paper-faithful Model X-Ray.

Report: `reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md`. CSV target locale: `$HOME/mlsec-local/runs/wp5c_fsl_to_permutation_transfer_20261219/wp5c_transfer_metrics.csv`; SHA-256 `8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473`. Il CSV contiene anche TPR e IC bootstrap host-clustered (500 repliche), non trascritti dal log console; per i numeri puntuali fare riferimento al file locale. Manifest locale: `manifest.json`.

**WP5C è chiuso sul protocollo preregistrato. Nessuna altra sweep Model X-Ray è necessaria. WP6 — teoria e relazione — è il prossimo lavoro.**


---

# Snapshot storico del progetto MLS (18 dicembre 2026; superato dalla decisione seguente)

Data aggiornamento: 18 dicembre 2026  
Repository: `riccardodannibale/PROGETTO-MLS`  
Upstream fissato: `danigil/ModelXRay`, commit `a880e332f556fc71faf8d3753931005d5d019339`

## Avanzamento complessivo

**Stima gestionale aggiornata: circa 19% completato, circa 81% rimanente.**

È una stima orientativa ponderata per work package, non una metrica sperimentale. Pesi: WP0 10%, WP1 25%, WP2 15%, WP3 10%, WP4 15%, WP5 20%, WP6 5%. WP0 è completato; WP1 è in corso (stima gestionale interna ~35% del WP), perché il run FSL UB corrente è tecnicamente completo ma non ancora comparabile al protocollo storico e mancano E0-B/E0-C. Calcolo orientativo: 10% + (25% × 35%) = 18,75%, arrotondato a circa 19%. Non è una metrica scientifica.

| Work package | Peso progetto | Stato | Completamento stimato |
|---|---:|---|---:|
| WP0 — setup, provenienza e audit | 10% | COMPLETATO | 100% |
| WP1 — replica controllata Model X-Ray | 25% | IN CORSO — E0 GO/NO-GO NON SUPERATO | ~35% |
| WP2 — validazione permutation function-preserving | 15% | BLOCCATO IN ATTESA DEL GO WP1 | 0% |
| WP3 — audit degli ordinamenti nativi | 10% | DA INIZIARE | 0% |
| WP4 — dataset benign-vs-stego appaiato | 15% | DA INIZIARE | 0% |
| WP5 — detector, transfer e valutazione ROC/AUPRC/TPR@FPR | 20% | DA INIZIARE | 0% |
| WP6 — limite teorico e scrittura scientifica | 5% | DA INIZIARE | 0% |

## Completato

### WP0
- Ambiente CPU e checkout upstream fissato.
- Audit sorgente e protocollo E0 documentati; preprint 2024 e versione journal 2026 tenuti distinti.
- Dataset GHRP STL10 sottoposto ad audit e ricostruzione D1 candidata costruita/validata.
- `dataset.pt` candidato e `weights.npy` generati con compiler upstream originale e validati.

### WP1 — replica controllata Model X-Ray: IN CORSO
- Il 18 dicembre è stata registrata una chiusura selettiva; la decisione è stata riesaminata rispetto al documento di progetto originale e **superata**. Il criterio originale richiede E0-A X-LSB→X-LSB, E0-B X-LSB→MaleficNet ed E0-C confronto con le baseline/risultati del paper.
- D1 candidato: `hyp_fix + hyp_rand`, epoch 50, 4.693 vettori `float32` × 2.864; cache e hash validati. È la ricostruzione pubblica meglio supportata, ma non author-confirmed.
- E0-A: 23 severità × 30 repeat = 690 record FSL UB verificati sul D1 candidato. **Completamento tecnico, non accettazione scientifica**: la metrica è aggregata. L'audit sorgente dimostra che si possono recuperare a0/ai con un solo nuovo training per (repeat,X), valutando separatamente benigno e attaccato. Pilot project-side pronto; non ancora eseguito.
- E0-B: test OOD MaleficNet non ancora eseguito. Il runner pinned si allena su D2 Famous Small CNN, non su D1; richiede HDF5 D2 e cache immagini/metadati MaleficNet GF50.
- E0-C: confronto quantitativo completo con baseline/figure/tabelle journal non ancora eseguito. Audit: Exp1 supporta B1/B3–B7; B2 è implementata ma non cablata nel runner Exp1; Exp2 Famous CNN supporta B3/B4–B7; Exp2.5 MaleficNet esegue FSL, non una matrice baseline.
- Baseline B1/B3/B4–B7: i default 4.000/1.000 non si adattano direttamente a N=4.693. Serve definire un confronto con budget esplicito, senza presentarlo come identico al paper.
- Il criterio di successo resta quello del progetto: recupero qualitativo del comportamento/ vantaggio rispetto alle baseline, non uguaglianza al decimale; discrepanze importanti vanno investigate prima di passare al canale permutation-only.
- Report di riesame: `docs/wp1-scope-reassessment-2026-12-18.md`; gli artefatti tecnici già ottenuti restano validi per ciò che effettivamente misurano.

## Cosa manca

### WP1 — attività necessarie prima del go/no-go
1. E0-A: predisporre una valutazione compatibile con le metriche/separazioni richieste dagli artefatti storici (almeno class-specific; verificare quali metriche journal siano il riferimento primario) e confrontarla con le curve/risultati pubblicati. Non rilanciare automaticamente la griglia 690×: prima capire se un adapter project-side può separare le due classi/ricostruire le metriche senza rifare il training.
2. E0-B: identificare e verificare dataset/cache MaleficNet e il protocollo journal; eseguire il test OOD solo quando input, payload e split sono documentati. Non scaricare né eseguire campioni malware sconosciuti.
3. E0-C: selezionare le baseline rilevanti e definire una strategia di campionamento che espliciti il mismatch N=4.693 vs budget storico 4.000+1.000; confrontare metriche e risultati sullo stesso protocollo quando possibile.
4. Registrare per ogni condizione differenze di versione (journal 2026 vs preprint 2024), dataset, split, payload, seed, metriche e budget.
5. Applicare il go/no-go: se la replica recupera qualitativamente i risultati attesi e il vantaggio baseline, chiudere WP1 con deviazioni dichiarate e sbloccare WP2; se non è possibile, documentare cosa impedisce una replica ragionevole e concordare la modifica di scope prima di procedere.

### WP2–WP6 — contributo originale MLS
- WP2: validare P1/P2/P3 permutation-only su MLP, CNN sequenziale e (se applicabile) CNN residuale; preservazione funzione/logits, accuratezza, multiset dei parametri e hash/round-trip.
- WP3: audit statistico degli ordinamenti nativi.
- WP4: benchmark benign/stego appaiato, separazione per host/checkpoint e controlli anti-leakage.
- WP5: baseline invarianti, detector permutation-specific e transfer D1–D4; AUROC, AUPRC, TPR@FPR 1% e 0,1%, intervalli di confidenza host-clustered.
- WP6: formalizzare il support-gap/limite teorico, interpretare i risultati e completare la scrittura.

## Vincoli e caveat permanenti

- Il progetto prevede esplicitamente una replica controllata di Model X-Ray prima del nuovo canale. Non è richiesta uguaglianza numerica esatta, ma serve un confronto qualitativo credibile con il paper e le baseline prima del go/no-go.
- Non confondere plot cached, smoke test, pilot di fattibilità, risultati sperimentali originali e risultati MLS.
- `MODELXRAY_PAYLOAD_FILE` era unset nei run FSL UB: payload pseudo-casuale predefinito, non payload reale. Il preprint 2024 descrive lo stesso payload MalwareBazaar per i modelli SCZ small-CNN; questa evidenza va tenuta separata dalla versione journal 2026. Non scaricare né eseguire malware.
- Il seed 0 e il driver preservano/verificano le selezioni NumPy train/test; TensorFlow initialization e RNG del payload non sono fissati, quindi non c'è riproducibilità bitwise completa.
- **Audit D1 aggiornato:** `hyp_fix + hyp_rand` è la ricostruzione più supportata per la versione journal (5.120 trial grezzi, 4.693 checkpoint retained all'epoch 50), coerente con la guida ufficiale `REPRODUCING.md` che descrive D1 come circa 5.000 modelli. Il candidato `dataset.pt` e il `weights.npy` sono stati costruiti e validati. Tuttavia, il builder originale di `stl10/dataset.pt` non è nel repository pubblico e la scelta esatta di root/epoch non è dichiarata nel testo journal accessibile: provenienza molto ben supportata, ma non author-confirmed.
- UB è configurato fino a 100 epoche con early stopping; numero effettivo di epoche non dimostrato dai log disponibili.
- Il manifest X=2…22 certifica 126 worker e 630 righe validate; i tre CSV e la copertura 690/690 sono stati poi verificati dallo script di consolidamento. Le metriche aggregate sono descrittive e non sostituiscono CI o test inferenziali.
- Artefatti grezzi, CSV e manifest restano localmente; nel repository si registrano report, configurazioni, hash e stato.
- Nel nostro test bilanciato FSL UB, X=1…22 risulta vicino a 0,5 e X=23 mostra un valore più alto, soprattutto per 1-NN. Non confrontare queste accuratezze aggregate con le accuratezze class-specific del CSV storico. L'interpretazione del confine di mantissa X=22→23 resta una spiegazione strutturale plausibile del canale X-LSB, non un risultato sulle permutazioni.

## Prossimo gate operativo

**WP1 resta aperto; WP2 è bloccato.** Audit dei sorgenti E0 completato; nessun nuovo training lanciato.

1. **COMPLETATO — inventario read-only 2026-12-18:** D1 `stl10/weights.npy` presente (53.763.136 byte); D2 `famous_le_10m/mcwa.h5` assente; D3 `famous_le_100m/mcwa.h5` assente; `MODELXRAY_MALEFICNET_DIR`, `MODELXRAY_MALEFICNET_DOWNLOADS`, `MODELXRAY_MALEFICNET_PAYLOADS` e `MODELXRAY_PAYLOAD_FILE` non configurate. Output registrato in `docs/e0-local-artifact-inventory-2026-12-18.md`.
2. **E0-A payload gate — fingerprint preprint trovato, journal non confermato:** la guida upstream pinned richiede un payload reale tramite `MODELXRAY_PAYLOAD_FILE`; se unset, il codice usa payload pseudo-casuale. Il preprint 2024 indica per SCZ/STL10 il campione MalwareBazaar SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30` (`m_6054_f`), ma non abbiamo conferma che il journal 2026 mantenga lo stesso file. La dichiarazione dati journal precisa che le varianti attaccate sono rigenerate dal software e non redistribuite. Prossimo: cercare localmente il fingerprint per nome e, se trovato, verificare SHA-256 soltanto; altrimenti richiedere conferma/protocollo agli autori o decidere una deviazione sintetica dichiarata. E1 A/B restano sintetici inerti, non originali.
3. Eseguire il pilot E0-A class-specific con un repeat e X=1…23 mediante `scripts/diagnostics/run_exp1_fsl_classwise_pilot.py`; confrontare a0/ai e Weighted Metric con il CSV storico.
4. Se D2+D4 sono già disponibili, preparare E0-B dal runner Exp2.5. Non generare attacchi MaleficNet o acquisire malware durante il solo audit.
5. Definire il budget baseline E0-C (4.000/693 oppure 3.693/1.000) prima del run.
6. Solo dopo il confronto qualitativo E0-A/B/C applicare il go/no-go. WP2 resta sospeso fino ad allora.


## Aggiornamento di provenienza E0-A — cross-check del journal integrale (18 dicembre 2026)

Questa nota supersede le formulazioni precedenti secondo cui il fingerprint SCZ/STL10 del preprint non era confermato dal journal. Il testo completo JISA 2026 §4.4.1 riporta lo stesso SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30` (`m_6054_f`). La ricerca locale appena eseguita per nomi file non ha restituito corrispondenze; non è stata eseguita una scansione hash del contenuto dei file, e il payload non è stato scaricato.

Resta una nuova discrepanza di provenienza da risolvere: l'articolo journal §4.4.1 dichiara circa 50.000 modelli SCZ, mentre la guida upstream pinned dichiara circa 5.000 e il nostro candidato locale ha `weights.npy` shape `(4693, 2864)`. La ricostruzione locale è coerente con la guida software, ma non è ancora riconciliata con la cardinalità del testo journal. Non avviare il pilot come replica paper-faithful finché payload e provenienza della popolazione non sono chiariti.

Ultimo comando utente: checkout aggiornato a `db19d93`; `git status --short` mostra il file non tracciato `reports/figures/gf_synthetic_smoke.png`. Non è stato aggiunto né cancellato. Il comando `--help` del pilot è terminato correttamente; nessun training avviato. WP1 resta aperto, WP2 bloccato.


## Aggiornamento E0-A — ricerca SHA-256 locale (18 dicembre 2026)

L'utente ha cercato il fingerprint journal 6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30 nei file regolari <64 MiB sotto i root disponibili fra $HOME/data, $HOME/mlsec-local, $HOME/consegna e $HOME/Downloads, escludendo .git, .venvs, upstream, ghrp_zoos e filesystem diversi. Nessuna corrispondenza SHA-256 è stata trovata. Il risultato è limitato a questo perimetro e non prova assenza globale. Nessun malware scaricato/eseguito. E0-A payload gate aperto; pilot non avviato; WP1 aperto e WP2 bloccato.


## Rettifica della verifica fonti — distinzione journal/preprint (18 dicembre 2026)

La nota precedente che attribuiva direttamente al §4.4.1 del journal 2026 il fingerprint SCZ `6054f328…a6289c30` e la cardinalità ~50.000 è **da considerare non verificata** sulla base delle fonti direttamente consultabili in questo audit. La versione arXiv v1 del 28/09/2024 riporta esplicitamente entrambi i dettagli in §IV-C1 (SCZ); la scheda ufficiale ScienceDirect accessibile qui espone invece i metadati, l'abstract e la dichiarazione di disponibilità dati, non il testo del §4.4.1. La pagina journal conferma il rilascio del framework e la rigenerazione delle varianti attaccate, ma non permette in questa verifica di certificare il fingerprint o il conteggio della versione journal.

Fonte preprint: https://arxiv.org/html/2409.19310v1 (IV-C1). Fonte journal: https://www.sciencedirect.com/science/article/pii/S221421262600147X (Data availability). Vedere `docs/wp1-journal-preprint-version-reconciliation-2026-12-18.md`.

Conseguenza: non equiparare automaticamente il preprint 2024 al journal 2026. La discrepanza resta: preprint ~50.000, guida upstream ~5.000, candidato locale 4.693. Richiesta di chiarimento agli autori preparata; non inviata. WP1 resta aperto, WP2 bloccato; nessun training.


## Nuovo piano sperimentale — E0-A classwise diagnostic (18 dicembre 2026)

Per non lasciare il progetto fermo in attesa di chiarimenti esterni, è stato registrato un pilot diagnostico ristretto, separato dalla replica paper-faithful:
- protocollo: `docs/e0a-classwise-diagnostic-pilot-protocol-2026-12-18.md`;
- payload: E1 `payload_A.bin`, sintetico e inerte, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`;
- D1: candidato locale `weights.npy` shape `(4693, 2864)`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`;
- un repeat, seed NumPy 0, split 3+3, 300 test per classe; tre anchor X=1,22,23; 3 training job CPU, 2 thread;
- output: metriche classwise a0/ai, accuracy combinata e controlli dell'identità balanced-accuracy.

**Stato: pianificato, non ancora eseguito.** Questo pilot misura il comportamento del wrapper classwise sul surrogato e sugli anchor scelti; non è replica del payload originale, non produce la curva completa/Weighted Metric e non supera il gate E0. Dopo i risultati si deciderà se completare gli altri 20 anchor con lo stesso surrogate.

WP1 resta in corso; WP2 resta bloccato. Nessuna comunicazione agli autori inviata.


## Risultati E0-A classwise boundary diagnostic — 18 dicembre 2026

Il run `E0A-CLASSWISE-20261218T103442Z` è COMPLETATO: 3/3 training (X=1,22,23), 6 righe class-specific, 3 controlli balanced-accuracy superati. Input hash e split sono registrati nel report `reports/e0a-classwise-boundary-pilot-results-2026-12-18.md`.

Balanced accuracy:
- X=1: centroid 0.4983; 1-NN 0.5000.
- X=22: centroid 0.6550; 1-NN 0.6183.
- X=23: centroid 0.6683; 1-NN 0.7833.

L'errore massimo dell'identità `BA=(a0+ai)/2` è 5.55e-17. Lo stesso split NumPy (seed 0) è stato riutilizzato per tutti gli anchor. TensorFlow initialization non seeded; un solo repeat; payload A è sintetico e inerte; D1 è la ricostruzione locale da 4.693 vettori. Si tratta di un pilot diagnostico, non di una replica fedele e non di una conferma del go/no-go.

Decisione: ripetere gli stessi tre anchor con due ulteriori split seed (1 e 2), sei training in totale. Solo se il pattern qualitativo regge valutare la curva completa 23-anchor con lo stesso surrogate. WP1 resta IN CORSO; WP2 BLOCCATO.


## E0-A — stability check across NumPy split seeds (18 December 2026)

Three completed diagnostic runs (NumPy split seeds 0,1,2; TensorFlow initialization unseeded) each evaluated X=1,22,23 on the same local D1 candidate and the same synthetic inert payload A. All 9 training jobs and all 9 balanced-accuracy identity checks passed.

Descriptive mean ± sample SD across the three runs:
- X=1: centroid 0.4994 ± 0.0010; 1-NN 0.5000 ± 0.0000.
- X=22: centroid 0.6250 ± 0.1098; 1-NN 0.5822 ± 0.0669.
- X=23: centroid 0.6267 ± 0.1071; 1-NN 0.6983 ± 0.1663.

At seed 2, both detectors are near chance at X=22 and X=23 and classwise scores are strongly collapsed toward predicting one class (benign a0 about 0.81–0.83, attacked ai about 0.18–0.20). Thus the previously observed X=23 advantage is not robust across the three runs. Since NumPy split and TensorFlow initialization both varied, their effects are confounded. Full summary: `reports/e0a-classwise-seed-stability-2026-12-18.md`.

Next diagnostic: the 10-job one-factor-at-a-time seed design on X=22,23, holding NumPy split at 0 while varying TF seed 0/1/2, and holding TF seed at 0 while varying split seed 0/1/2. Protocol: `docs/e0a-split-init-decomposition-protocol-2026-12-18.md`. Runner updated with optional `--tf-seed`, recorded in manifest. No jobs for this controlled design have been run yet.

WP1 remains IN PROGRESS; E0 GO/NO-GO not passed. WP2 remains BLOCKED.


## E0-A — controlled split / TF initialization screen (18 December 2026)

The user executed all five planned configurations (10 trainings total) for X=22,23:
- split 0 with TF seeds 0,1,2;
- splits 1,2 with TF seed 0;
- shared reference split 0 / TF seed 0.

All five runs printed `COMPLETE: 2 jobs, 4 class-specific rows`. The console-transcribed BA values are in `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

Interpretation: both host split and TF initialization affect detector outputs. At fixed split 0, centroid BA ranges 0.675–0.999 at X=22 and 0.817–0.994 at X=23; 1-NN BA ranges 0.652–0.764 and 0.752–0.847 respectively. At fixed TF seed 0, centroid BA ranges 0.505–0.832 at X=22 and 0.505–0.883 at X=23; 1-NN BA ranges 0.512–0.652 and 0.519–0.782. Split 2 remains near chance. No one-factor can be declared the sole cause; this small screen does not estimate split×initialization interactions.

The console log is available, but raw classwise CSVs and manifests for these five runs have not yet been supplied/inspected; report values are explicitly provisional transcriptions pending artifact/hash verification.

Decision: no full 23-anchor sweep. Inspect all five CSVs/manifests first. Then consider a support-size sensitivity experiment (e.g. 10 or 20 support models per class) to assess the high sensitivity to the original 3+3 training support. All work remains diagnostic with synthetic inert payload A and local 4,693-row D1 candidate. WP1 open; WP2 blocked.


## E0-A controlled-seed output audit — verified (18 December 2026)

The user ran the five-directory integrity script. All five decomposition runs passed:
- manifest status complete;
- NumPy and TensorFlow seed values match planned configuration;
- TensorFlow seed flag true;
- X anchors exactly [22,23];
- SHA-256 of classwise and balance-check CSVs match hashes in each manifest.

The exact BA table recomputed from the verified CSVs:
| Split | TF seed | X22 centroid | X22 1-NN | X23 centroid | X23 1-NN |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |

Conclusion: detector initialization and host split both materially affect scores. The high values under split0/TF1 or TF2 should not be read as stable performance; split2/TF0 remains near chance. All values use one run per cell, synthetic inert payload A and local D1 reconstruction. Do not treat as journal-faithful Model X-Ray replication.

Recommended next bounded experiment: fill the four missing cells of a 3×3 split × TF seed design — (1,1), (1,2), (2,1), (2,2) — for X=22,23 (8 additional trainings). This screens for split×initialization interaction around the existing 5 cells. No full 23-anchor sweep yet.


## Completamento matrice 3×3 split × TensorFlow seed — protocollo registrato (18 dicembre 2026)

La verifica utente delle cinque configurazioni esistenti è passata (manifest completi, seed/X coerenti, SHA256 dei due CSV corrispondenti al manifest). È stato registrato il protocollo per completare le quattro celle mancanti:
- split 1 / TF 1;
- split 1 / TF 2;
- split 2 / TF 1;
- split 2 / TF 2.

Saranno 8 ulteriori training su X=22,23; la matrice finale avrà 9 combinazioni split×TF e 18 job totali. Le prime cinque celle restano già verificate. Protocollo e comando: `docs/e0a-full-3x3-completion-protocol-2026-12-18.md`.

Dopo validazione delle quattro nuove directory, analizzeremo la matrice completa. Se l'instabilità rimane, si passerà a un pilot sulla dimensione del support set (3,10,20 per classe) prima della curva X=1…23. Tutto resta diagnostico con payload E1 sintetico-inerte e D1 locale da 4.693 vettori; nessuna replica paper-faithful dichiarata. WP1 aperto; WP2 bloccato.


## Matrice 3×3 split × TensorFlow seed — tutte le 18 esecuzioni terminate (18 dicembre 2026)

Le quattro celle mancanti sono state eseguite dall'utente: (split1,TF1), (split1,TF2), (split2,TF1), (split2,TF2). Tutti e quattro i run hanno stampato `COMPLETE: 2 jobs, 4 class-specific rows`; la matrice è completa per console, 18 training totali su X=22,23.

Le prime cinque celle erano già verificate su CSV/manifest. Le quattro nuove sono ancora da validare sugli artefatti raw. Tabella BA completa, con nuove celle calcolate dai valori console a tre decimali, in `reports/e0a-split-init-decomposition-results-2026-12-18.md`.

Pattern: split 2 produce BA ~0.5 indipendentemente dal TF seed; split 0 ha centroid molto alto con TF seed 1/2; split 1 mostra risposte differenti fra TF seed. Questo è compatibile con effetti di split, inizializzazione e possibile interazione, ma una sola osservazione per cella non consente inferenza statistica. X=23 spesso migliora rispetto a X=22, ma non in modo abbastanza uniforme da dimostrare un confine stabile.

Prossimo gate: validare manifest, seed, X, hash input/output, row counts e balanced identity delle quattro nuove directory. Dopo il freeze della matrice si passerà a un pilot sulla dimensione del support set, prima di una curva X completa. Nessun training aggiuntivo avviato dopo il completamento dei 18 job. D1 e payload restano rispettivamente candidate locale 4.693 e surrogato sintetico inerte; nessuna replica paper-faithful dichiarata. WP1 aperto; WP2 bloccato.


## Analisi completa della matrice 3×3 — 18 job completati (18 dicembre 2026)

Le quattro nuove configurazioni (split1/TF1, split1/TF2, split2/TF1, split2/TF2) hanno terminato due job ciascuna. La matrice dei 18 training è completa secondo il log console. I valori per le quattro celle nuove sono trascritti dalle righe di avanzamento e sono da validare contro CSV e manifest; le prime cinque configurazioni risultano già sottoposte a verifica hash.

Balanced accuracy:
| Split NumPy | TF seed | X22 centroid | X22 1-NN | X23 centroid | X23 1-NN |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 1 | 1 | 0.5050 | 0.5750 | 0.7085 | 0.8215 |
| 1 | 2 | 0.7870 | 0.6300 | 0.8685 | 0.8285 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |
| 2 | 1 | 0.5000 | 0.5000 | 0.5000 | 0.4985 |
| 2 | 2 | 0.5030 | 0.5035 | 0.5000 | 0.5035 |

Il pattern mostra una marcata sensibilità alla composizione dei sei host di training e alla inizializzazione TensorFlow. Lo split 2 produce risultati prossimi al caso casuale sotto tutti i TF seed; lo split 0 dà centroid quasi perfetto con TF 1/2; lo split 1 è intermedio/variabile. Possibile interazione fra split e inizializzazione, non dimostrata statisticamente con una sola osservazione per cella.

Decisione: non procedere ancora con tutti i 23 anchor. Prima verificare output grezzi delle ultime quattro celle; quindi pilotare l'effetto della dimensione del supporto. Restano payload sintetico e D1 locale ricostruito; niente affermazioni paper-faithful.


## Verifica grezza completata della matrice split × TensorFlow — 18 dicembre 2026

L'utente ha eseguito il validatore sulle quattro directory rimanenti `split1/TF1`, `split1/TF2`, `split2/TF1`, `split2/TF2`. Tutte stampano `VERIFIED`; il programma termina con `ALL FOUR NEW RUNS VERIFIED`. Per ciascuna sono stati verificati stato manifest, seed NumPy/TF, flag TensorFlow seeded, X=[22,23], hash input D1/payload A, numero host/job, righe CSV, SHA-256 dei due CSV contro il manifest e identità balanced accuracy entro 1e-8.

La matrice 3×3 è ora completa e sottoposta ad audit raw per tutte le nove configurazioni: 18 training, 9 manifest, 18 file CSV (9 classwise + 9 checks) verificati. Valori esatti di BA da CSV:

| Split NumPy | TF seed | X22 centroid | X22 1-NN | X23 centroid | X23 1-NN |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.6750 | 0.6517 | 0.8167 | 0.7817 |
| 0 | 1 | 0.9983 | 0.6917 | 0.9933 | 0.7517 |
| 0 | 2 | 0.9867 | 0.7633 | 0.9767 | 0.8467 |
| 1 | 0 | 0.8317 | 0.5667 | 0.8833 | 0.7583 |
| 1 | 1 | 0.5050 | 0.5750 | 0.7083 | 0.8217 |
| 1 | 2 | 0.7867 | 0.6300 | 0.8683 | 0.8283 |
| 2 | 0 | 0.5050 | 0.5117 | 0.5050 | 0.5183 |
| 2 | 1 | 0.5000 | 0.5000 | 0.5000 | 0.4983 |
| 2 | 2 | 0.5033 | 0.5033 | 0.5000 | 0.5033 |

I valori esatti sostituiscono le approssimazioni ottenute dalle righe console nella sezione precedente. L'interpretazione resta descrittiva: split 2 è vicino al caso per ogni TF seed; split 0 mostra centroid molto alti con TF1/TF2; split 1 è variabile. Una sola osservazione per cella non consente inferenza statistica né quantificazione formale dell'interazione.

**Prossimo test scelto:** support-size sensitivity, solo X=22,23; supporti nested K=3,10,20 per classe; stesso pool massimo 20+20 e stessi indici held-out per ogni K/X. Prima del codice/run va controllato il training function upstream per confermare che accetti K variabile. Non avviare ancora la sweep completa X. Questo pilot usa D1 locale ricostruito e payload sintetico A; non è paper-faithful.

WP1 resta **IN CORSO — E0 GO/NO-GO NON SUPERATO**. WP2 resta **BLOCCATO**.


## Audit del trainer upstream per il prossimo pilot — 18 dicembre 2026

Prima di fissare il protocollo sul support size è stato ispezionato il codice upstream pinned `a880e332f556fc71faf8d3753931005d5d019339`. `train_fsl` imposta `triplets_per_class=10` di default e passa `size=10` al generatore `make_triplets`. Il generatore campiona al massimo 10 elementi per classe per formare le triplette, ma l'oggetto Siamese conserva gli embeddings di tutti gli esempi di training per il successivo centroid/1-NN.

Con K=3 per classe vengono generate 18 triplette; K=10 genera 900; K=20 continua a generare 900 triplette perché ne campiona 10 per classe, ma usa tutti e 20 i riferimenti in centroid/1-NN. Il confronto K=20 va quindi descritto come aumento del reference bank, non come training della rete su 20 per classe. Anche K=3 vs K=10 modifica molto il numero di triplette e quindi il budget di ottimizzazione.

Protocollo bounded preparato: un pool massimo fisso di 20+20 host, supporti nested K=3,10,20, stessi 300 host held-out e stessi X=22,23 in tutte le condizioni; TF seed 0 e 1 (12 job totali). Nessun training ancora lanciato. L'implementazione deve conservare questi caveat nei manifest/report. WP1 resta aperto; WP2 bloccato.


## E0-A support-size runner implemented — preflight pending (18 December 2026)

A project-side runner was added at scripts/diagnostics/run_exp1_fsl_support_size_pilot.py. The upstream Model X-Ray checkout remains untouched and pinned to a880e332f556fc71faf8d3753931005d5d019339.

Implementation properties:
- one NumPy-seeded maximum support pool of 20 benign + 20 attacked identities;
- nested K=3,10,20 supports and one fixed 300-identity held-out set reused for every job;
- X=22,23 and TensorFlow seeds 0,1 (12 jobs);
- strict SHA-256 checks for the audited D1 candidate and inert payload A;
- per-job manifests with K, X, TF seed, train/test/support-pool hashes and triplet counts;
- output hashes for split indices, per-job manifests, classwise CSV and balanced-check CSV;
- process-isolated jobs and fail-closed checks for overlap, nesting, completeness and balanced-accuracy identity.

Triplet-count semantics were clarified against the pinned source: each make_triplets call creates 18 triplets for K=3 or 900 for K=10/20. fit_and_keep_refs creates separate training and validation triplet datasets, so the total generated in both datasets is 36 or 1,800, respectively. For K=20 the model retains all 20 references/class, although only 10/class are sampled in each triplet-generation call.

**Current state: runner committed; preflight not yet run; no new training launched.** Next action is the documented --dry-run. Only after its checks and output are reviewed should the same command be executed without --dry-run. This remains a diagnostic using the local 4,693-row D1 candidate and synthetic inert payload A; it is not a paper-faithful reproduction and does not pass the E0 gate. WP1 remains IN PROGRESS; WP2 remains BLOCKED.


## E0-A support-size runner — preflight superato (18 dicembre 2026)

L'utente ha ripristinato l'ambiente corretto `$HOME/.venvs/modelxray-cpu` (Python 3.11.9, NumPy 1.26.4, TensorFlow 2.15.1; nessuna GPU visibile) ed eseguito il runner con `--dry-run`. Esito verificato: `DRY RUN OK: no output directory created and no training launched`.

Input:
- D1 candidate SHA-256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`;
- payload A SHA-256: `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`;
- split hashes: benign support pool `0cf02cd4852fef4f5227b1c74e0363a16d748e6638e74196fb47220c0061b77c`, attacked support pool `826c8efa82045e0fa36ee281a6fc3a291b08758e9877b3b12e763f1d63c8731e`, test indices `3f0e30da9e5dbefa610bb4ffc9a29cda809d29360e402c484ed4b4d8b02cee88`.

The exact 12-job matrix K=3/10/20 × X=22/23 × TF seed=0/1 was emitted. No output directory, manifest or training run was created by the dry-run. Next action: launch the 12 jobs using the same interpreter, inputs and output root, then audit all manifests/CSV hashes and classwise metrics.

Project focus reminder: this diagnostic does not replace the main objective. WP1 is still the controlled reproduction/verification of original Model X-Ray and its E0 go/no-go; only after that gate can WP2 permutation-preserving transformations proceed, followed by benign/stego dataset construction and detector/transfer evaluation (WP3–WP5), then theoretical limits and writing (WP6). WP1 IN PROGRESS; WP2 BLOCKED.


## E0-A nested support-size sensitivity pilot — completato e validato (19 dicembre 2026)

L'utente ha completato il pilot `e0a_support_size_nested_20261218`: **12/12 training**, 24 righe classwise e 12 controlli di balanced accuracy. La validazione raw ha superato:
- manifest top-level `complete`, 12/12 job;
- input D1 e payload A SHA-256 corretti;
- pool benign/attacked e test-index hash conformi al preflight;
- 12 manifest per-job verificati, con K/X/TF seed e metadati di triplette coerenti;
- hash dei due CSV corrispondenti al manifest, 24 + 12 righe, copertura completa senza duplicati;
- identità BA combinata = media delle due metriche classwise per centroid e 1-NN, errore massimo ammesso 1e-8.

Report dettagliato e tabella BA esatta: `reports/e0a-support-size-sensitivity-results-2026-12-19.md`.

BA (centroid / 1-NN):
- K=3: media descrittiva sulle quattro condizioni X×TF 0.5000 / 0.5200; tutte le centroid BA sono 0.5. Le metriche classwise sono fortemente sbilanciate verso benigno.
- K=10: media descrittiva 0.7671 / 0.7988.
- K=20: media descrittiva 0.8029 / 0.8279.

Le medie sono descrittive su un unico support/test pool e due seed, non stime inferenziali. Il vantaggio di K10/K20 su K3 è chiaro in questo pool, ma K20 non domina K10 a ogni anchor: mediando sui seed, K10 è migliore a X=22 e K20 a X=23.

Caveat aggiuntivo: il confronto K10/K20 non è una pura ablation del reference bank. Per K20, `make_triplets` campiona casualmente 10 identità da 20 per classe ad ogni generatore pass, e il trainer genera train e validation triplets con campionamenti separati. La composizione dei triplets e il numero di riferimenti disponibili in centroid/1-NN cambiano entrambi.

Decisione: congelare il pilot; non fare sweep X=1…23 o altre varianti support-size adesso. Tornare ai gate WP1 E0 originali: provenienza della popolazione/payload, replica X-LSB e confronto con condizioni di riferimento disponibili. Non scaricare né eseguire malware. Questo risultato diagnostico non è paper-faithful e non supera E0. WP1 IN PROGRESS; WP2 BLOCKED.


## E0-C — cached Exp1 baseline audit completed (19 December 2026)

A read-only audit was performed on the four cached Exp1 CSVs in the pinned upstream commit `a880e332f556fc71faf8d3753931005d5d019339`. Row counts and Git blob SHAs:
- FSL OSL: 1,380 rows, blob `f0433e9c111aea9b608384489d81b4a8c7b3ac7d`;
- B1 Gilkarov: 207 rows, blob `e898a075e413ca5afd63deb6687cfb6ef569dfc4`;
- B3 MalConv-lite: 230 rows, blob `9619e958ee5ab07e865a04d1702c00bd8c7e8105`;
- B4–B7 thresholds: 920 rows, blob `b695d587e3f663ab5d105a4dc68719cd35dd7ef7`.

A reproducible 23-anchor summary is saved in `reports/data/e0c-exp1-cached-per-x-means-2026-12-19.csv`; audit: `reports/e0c-cached-exp1-baseline-audit-2026-12-19.md`.

Important source finding: pinned Figure 4 plotting code filters FSL to `X_hat == X`, i.e. attacked-only test rows, while the y-axis says “Benign + Malicious”. The B1 runner explicitly concatenates equal-sized benign and X-LSB-attacked populations, then uses a stratified split, so its recorded accuracy is from a balanced mixed test set. The plotted FSL and B1 lines are therefore not identical metric definitions. A class-balanced FSL curve can be derived from both cached FSL rows per (repeat,X) as (a0+ai)/2, and is included alongside the attacked-only curve in the summary CSV. B3/B4–B7 cached accuracy values are recorded descriptively; their split alignment with FSL is not demonstrated by the CSVs.

No baseline training was launched. Cache repeats differ (FSL n=30, B1 n=3, B3/B4–B7 n=10), so these are unpaired descriptive reference curves, not a common split-level comparison.

Next: keep E0-C as a source/cache comparison until test split and payload provenance are reconciled; do not run new baselines yet. Resume original WP1 requirements, including the unresolved E0-A payload/population provenance and missing E0-B D2/D4 artifacts. WP1 IN PROGRESS; WP2 BLOCKED.


## E0-A — local 690-run vs cached FSL discrepancy quantified (19 December 2026)

A read-only per-anchor comparison was added between the complete local 690-row FSL UB run and the pinned historical `results/exp1/fsl_osl.csv` cache. The comparison uses the same class-balanced metric form:
- local 690 run: one balanced accuracy from a concatenated equal benign+attacked test set;
- historic cache: derive `(a0+ai)/2` from its separate benign-only and attacked-only rows.

The difference is substantial from X=8 onward. At X=22 the local 690 run has centroid/1-NN 0.5023/0.5094, while the historical derived class-balanced reference is 0.9844/0.9514. At X=23 the local run is 0.5547/0.6446 versus historical 0.9931/0.9798. At X=1 the two are close to chance.

Full per-X comparison: `reports/data/e0a-local-690-vs-cached-classbalanced-per-x-2026-12-19.csv`; report: `reports/e0a-local-690-vs-cached-classbalanced-discrepancy-2026-12-19.md`.

Do not interpret this as an error in the paper or a definitive cause. The local 690 run used unseeded pseudo-random payload bytes, a candidate D1 population of 4,693 models, and different/unpaired run randomness; historical cache payload/data/runtime provenance is not fully established. The K=3/10/20 diagnostic also used a different deterministic inert payload A. This is now a material open E0-A reproduction gap, not a reason to run more synthetic training.

Decision: freeze further surrogate/payload support tests. Next WP1 work is read-only provenance reconciliation of D1 builder inputs/counts, local artifact manifests and reproduction-guide assumptions; E0-B remains unavailable because D2/D4 are absent. E0-C is audited descriptively with the metric mismatch recorded. WP1 IN PROGRESS; WP2 BLOCKED.


## D1 loader source audit — where the 4,693-row count comes from (19 December 2026)

A read-only check of the pinned D1 builder narrowed the population-provenance question:
- `scripts/data_creation/01_create_scz_stl10.py` calls `compile_mz_weights("stl10")` and writes the returned matrix to `stl10/weights.npy`.
- `model_xray/data/ghrp_zoos.py::compile_mz_weights` loads `stl10/dataset.pt` and concatenates the GHRP `trainset`, `testset`, and optional `valset` weights.
- The Model X-Ray loader does not perform an epoch filter, `hyp_fix/hyp_rand` selection, or 50k→5k downsampling. Those choices, if present, must already be encoded in the GHRP `dataset.pt` that was supplied.

Pinned source blob IDs:
- `01_create_scz_stl10.py`: `8b260899f854bea68349bd0ab290be08a7a6634b`;
- `ghrp_zoos.py`: `488a7b944a3e0274940170b9762a1e759470a3d5`.

The local `weights.npy` shape (4693,2864) therefore reflects the concatenated contents of the particular local `dataset.pt`; it does not by itself tell us how many rows were in each source split or which upstream GHRP archive/revision created that object.

Next read-only check: inventory `stl10/dataset.pt` and any other local GHRP `dataset.pt` candidates by path, size, mtime and SHA-256, without calling `torch.load` or unpickling. Then compare those file identities with local build logs/manifests. This is the next D1 provenance task; no training or file modification.


## E0-A — identità del dataset.pt locale acquisita (19 dicembre 2026)

Dopo il pull a `9affdc4`, l'utente ha eseguito un inventario filesystem read-only sotto `$HOME/data/modelxray/ghrp_zoos`. Risultati:

| File | Dimensione | mtime locale |
|---|---:|---|
| `stl10/dataset.pt` | 140,732,850 byte | 2026-12-15 10:49:43.651819845 |
| `tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt` | 122,409,051 byte | 2021-09-20 11:19:27 |
| `tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt` | 122,409,051 byte | 2021-09-20 11:17:02 |
| `tune_zoo_stl_small_uniform/dataset.pt` | 122,409,879 byte | 2021-09-27 09:47:57 |

Hash verificati:
- D1 `stl10/dataset.pt`: `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.
- D1 `stl10/weights.npy`: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

Il file `stl10/dataset.pt` risulta modificato circa quattro minuti prima di `weights.npy` (mtime). Questo è coerente con una compilazione vicina nel tempo, ma i timestamp da soli non provano il comando effettivamente eseguito, la provenienza degli split o la selezione degli epoch. Non è stato eseguito `torch.load`, unpickle o alcun caricamento del dataset durante l'inventario.

Stato interpretativo: abbiamo ora l'identità byte-level del file sorgente locale di D1, ma non sappiamo ancora se sia stato costruito dai tre archivi GHRP elencati, quale loro combinazione sia entrata in `stl10/dataset.pt`, né come si arrivi alla cardinalità 4.693. Servono log/manifest di creazione o metadati di provenienza già esistenti. Nessun training nuovo.

## Aggiornamento verificato — ricostruzione D1 e payload E0-A (19 dicembre 2026)

- **D1:** il manifest locale e l'audit globale dei percorsi sono coerenti con la ricostruzione candidata `hyp_fix+hyp_rand`: 5.120 trial directory, nessuna collisione, split globale per directory 3.584/768/768, filtro successivo su epoch 50 e 4.693 checkpoint retained (3.286/704/703). Il criterio di shuffle è `random.Random(42).shuffle`, ma l'enumerazione usa `Path.iterdir()` senza ordinamento: il seed da solo non rende lo split portabile tra filesystem/estrazioni. Audit locale globale SHA-256 `09379a8e07eafb665b34b12d2496d475889249df77735a4c96e5616d37884c07`; D1 resta una ricostruzione supportata, non author-confirmed. Dettagli: `docs/wp1-d1-candidate-population-reconstruction-audit-2026-12-19.md`.
- **E0-A payload:** l'audit del sorgente upstream conferma che `MODELXRAY_PAYLOAD_FILE` unset seleziona `PayloadType.RANDOM`; `MalBytes` crea un generatore NumPy senza seed per ciascuna richiesta di bytes. Il runner Exp1 attacca separatamente batch train e test, quindi il precedente 690-run ha usato flussi di payload casuali indipendenti, non un payload binario condiviso come richiesto dalla procedura documentata per la riproduzione paper-protocol. È una discrepanza metodologica importante e una spiegazione plausibile della divergenza dai CSV storici, non una causa esclusiva dimostrata.
- **Artefatti upstream:** `REPRODUCING.md` menziona CSV `*_repro.csv` con payload malware reale, ma la directory `results/exp1/` al commit pinned non contiene tali file. Il cache FSL ha 1.380 righe class-specifiche; il runner corrente produce una metrica combinata per anchor, mentre l'adapter project-side classwise permette il confronto a0/ai con un solo detector per (repeat,X).
- **Prossima attività circoscritta:** non ripetere il 690-run. Eseguire il probe di due job con payload E1 A inerte e deterministico, X=1 e X=8, split seed 0 e TF seed 0, per verificare se la stabilità del payload condiviso è sufficiente a spiegare una parte del gap. È un surrogate diagnostic, non una replica paper-faithful e non supera E0-A.
- **Decisione:** WP1 resta IN CORSO; E0-A non superato; WP2 BLOCCATO. Nessun malware scaricato/eseguito. Nessun nuovo training durante gli audit di provenienza/payload del 19 dicembre.

## E0-A fixed-payload surrogate diagnostic (19 dicembre 2026)

Il run `e0a_fixed_payload_x1_x8_20261219` è stato completato a livello console: 2/2 job (X=1,8), un repeat, NumPy split seed 0, TF seed 0, payload sintetico inerte E1 A esplicito, OSL UB, 3+3 support e 300 test per classe. Risultati verificati dai CSV: X1 centroid a0/ai .823333/.176667 (BA .500000), 1-NN .293333/.700000 (BA .496667); X8 centroid .823333/.190000 (BA .506667), 1-NN .243333/.940000 (BA .591667). Il segnale 1-NN a X8 è modesto e una singola ripetizione non consente inferenza. Il probe non recupera le alte prestazioni della cache storica e non usa il payload originale; non passa E0-A. Audit grezzo completato e PASS: manifest complete, 2/2 job; SHA-256 D1 e payload A corrispondenti; entrambi gli hash CSV corrispondono al manifest; 4 righe classwise, 2 controlli BA e massimo errore identità BA 0.0. Report: `reports/e0a-fixed-payload-x1-x8-diagnostic-2026-12-19.md`. WP1 resta IN CORSO, WP2 BLOCCATO.

## Verifica della disponibilità del payload originale (19 dicembre 2026)

La versione preprint arXiv v1, §IV-C1, riporta per SCZ/STL10 il payload MalwareBazaar `m_6054_f`, SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, circa 50.000 modelli e split FSL 3 benigni + 3 attaccati. La pagina ufficiale journal 2026 accessibile espone la dichiarazione di disponibilità dati (framework software, zoos benigni da fonti pubbliche, varianti attaccate rigenerate invece di essere redistribuite), ma non il sottoparagrafo SCZ né una conferma del fingerprint per la versione journal. Le due versioni restano distinte. Il repository upstream pinned richiede un payload reale tramite `MODELXRAY_PAYLOAD_FILE` per la riproduzione paper-protocol; nel ramo pinned non risultano file `*_repro.csv` né il sample binario. Il precedente hash-scan locale non ha trovato il payload nell'ambito esaminato. L'hash da solo non consente di ricostruire i byte. Nessun malware scaricato o eseguito. Report: `docs/wp1-payload-source-availability-audit-2026-12-19.md`.

Il probe con payload E1 A è stato validato integralmente: manifest complete 2/2; hash D1, payload e CSV corretti; identità BA esatta. Risultati: X1 centroid/1NN BA .500000/.496667; X8 .506667/.591667. È un surrogate diagnostic, non una replica paper-faithful e non recupera le alte prestazioni della cache. Decisione: non ripetere ulteriori training surrogate senza quesito mirato; E0-A resta NON SUPERATO; WP1 APERTO; WP2 BLOCCATO.



## Aggiornamento D1 e validazione preliminare permutation operator — 19 dicembre 2026

### D1 — provenienza e consistenza interna rafforzate
- Il candidato hyp_fix + hyp_rand / epoch 50 conserva 4.693 record da 5.120 trial directory.
- Le 427 esclusioni sono state riconciliate con gli helper GHRP originali: 1 checkpoint NaN, 426 oltre soglia 5. Tutti avevano lo snapshot epoch 50 presente.
- Tutti i 4.693 path sono unici, corrispondono a trial source, e hanno l'epoch 50 registrato.
- weights.npy shape (4693,2864) float32 coincide bit-per-bit con la vectorizzazione di stl10/dataset.pt nell'ordine del loader upstream train/test/validation; SHA256 21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b.
- Tutti i 4.693 state_dict memorizzati nel dataset preprocessato hanno una singola firma parametrica: indici [0,3,6,9,11], 2.864 parametri float32, zero record non canonici. La firma è uniforme anche nei gruppi con path dropout=0.5. Il motivo storico per cui questi checkpoint presentano gli stessi indici pur avendo params.json con dropout=0.5 resta non identificato.
- La shape author-side 5.000×2.864 riportata nel commit upstream non è ancora riconciliata con la coorte locale. Il D1 resta una ricostruzione candidata internamente verificata, non author-confirmed.

### Test preliminare permutation operator
- L'utente ha eseguito il test su quattro modelli rappresentativi (hyp_fix/hyp_rand × dropout 0/0.5) e cinque operatori ciascuno.
- 20/20 confronti delle logits in eval mode su input sintetici sono passati; errore assoluto massimo 9.53674316e-7, con ATOL 1e-5 e RTOL 1e-4.
- Questo è un test implementativo preliminare, non un esperimento di rilevabilità e non un test su tutta la coorte.

### Controlli esatti — PASS (19 dicembre 2026)
La seconda esecuzione dell'utente ha verificato tutti gli invarianti aggiunti allo script: per ciascuna delle 20 trasformazioni, logits allclose, classi argmax identiche, schema invariato (chiavi/shape/dtype/numero elementi), multinsieme globale dei bit-pattern float32 invariato e ricostruzione dello state_dict originale byte-per-byte applicando le permutazioni inverse.

Esito: 20/20 controlli, zero fallimenti; errore assoluto massimo delle logits 9.53674316e-7 (ATOL 1e-5, RTOL 1e-4). Il risultato resta limitato a quattro checkpoint rappresentativi e input sintetici in eval mode; non dimostra l'equivalenza sull'intera coorte o la rilevabilità di payload. Script con controlli esatti: commit 28b6214c97078b47b3b8089e7caef9d450b791ea50818b392d0dbccc320e6f6f; esecuzione registrata dal commit 83ec093ce16b2b09daf33f1be1345c58495ec650d819a5495e3c06b1ab90e5f4. Protocollo: reports/d1-function-preserving-exact-invariants-protocol-2026-12-19.md; output: reports/d1-function-preserving-permutation-validation-results-2026-12-19.md.

### Gate e decisione
Il test operator 20/20 non chiude E0 e non sostituisce il go/no-go. In base allo scope reassessment approvato:
- WP1 resta IN CORSO;
- E0-A non accettato come replica paper-faithful;
- E0-B non eseguito perché D2/D4 non disponibili;
- E0-C è soltanto audit descrittivo, non benchmark appaiato;
- WP2 resta formalmente BLOCCATO fino al go/no-go WP1 o a revisione esplicita dello scope.

Non è stato lanciato alcun training né scaricato/eseguito malware per questi controlli.


## E0-A — recuperabilità classwise del run da 690 righe (19 dicembre 2026)

Audit read-only del runner pinned e degli output locali: le metriche classwise `a0` (benigno) e `ai` (attaccato) **non sono recuperabili** dalle 690 righe già prodotte. Il runner crea `X_test_b` e `X_test_m`, li concatena, effettua una sola `evaluate_model` sul test combinato e salva soltanto `repeat,X_hat,X,centroid,nn` (upstream `run_exp1_scz_oml.py`, righe 70–81). L'evaluator restituisce solo le due accuratezze aggregate centroid/1-NN; non vengono salvati predizioni per esempio, score, embeddings o checkpoint detector.

Poiché il test è bilanciato, `A_combined=(a0+ai)/2`: una misura aggregata non determina i due valori separati. Non eseguire un'altra sweep per tentare di recuperarli.

I pilot classwise già disponibili su X=1,22,23 usano payload sintetico E1 A e split separati; restano evidenza diagnostica autonoma, non possono essere attribuiti retroattivamente alle 690 esecuzioni o confrontati come run appaiati. Report: `reports/e0a-690-classwise-recoverability-audit-2026-12-19.md`.

Decisione invariata: E0-A paper-faithful non superato (payload e D1 non allineati/confermati); E0-B non eseguito per D2/D4 mancanti nell'inventario locale; E0-C descrittivo e non appaiato. WP1 resta IN CORSO; WP2 BLOCCATO. Nessun training nuovo.


WP3/H1 è stato pre-registrato in docs/wp3-native-order-content-prediction-protocol-2026-12-19.md e implementato in scripts/diagnostics/audit_d1_native_order_content_prediction.py. Il test usa i 3.286 host GHRP train per il fit, 704 validation e 703 test; due probe (logistico e HistGradientBoosting), quattro layer, null entro-host a 1.000 permutazioni, bootstrap per host a 2.000 repliche e correzione Holm sugli otto confronti. Nessun detector steganografico o modello CNN viene addestrato.


### WP6 — esito finale e chiusura progetto (19 dicembre 2026)

WP6 è completato. La relazione finale integra domanda di ricerca, background, modello formale del gruppo di permutazioni, codec affine, derivazione del limite oracle mediante Neyman–Pearson, baseline permutation-invariant, metodi, risultati WP2–WP5, discussione, limiti e bibliografia.

Il risultato teorico centrale è il limite \\(\\operatorname{TPR}_{\\max}(\\alpha)=\\min(1,\\alpha/q)\\), con \\(q=2^b/N\\), per il modello di benign uniforme sul gruppo e stego uniforme su un supporto pubblico di cardinalità \\(2^b\\). È inclusa anche la dimostrazione condizionale dell'indistinguibilità marginale quando il supporto è estratto uniformemente e resta segreto; tale regime è teorico e non è stato testato sperimentalmente.

**Stato conclusivo:** WP0 completato; WP1 chiuso con limitazioni (nessuna pretesa di replica paper-faithful); WP2, WP3, WP4A/B/C e WP5A/B/C completati; WP6 completato. La ricerca sperimentale è chiusa per il perimetro D1 CNN small GHRP STL10. MLP/ResNet, riordinamenti benigni empirici da pipeline reali e valutazione con chiave segreta restano future work, non prerequisiti della consegna corrente.

Relazione sorgente: `report/final-report.md`. Versioni di consegna generate: `relazione_finale.docx` e `relazione_finale.pdf` (fornite separatamente). La relazione dichiara esplicitamente che la coorte D1 è una ricostruzione candidata non author-confirmed, che WP1 non è una replica riuscita e che il null benigno è sintetico e uniforme.

Il completamento del repository non implica l'approvazione formale del docente né la consegna amministrativa sulla piattaforma d'esame: questi passaggi restano esterni al progetto tecnico.
