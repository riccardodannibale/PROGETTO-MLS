# WP1 — riesame dello scope e go/no-go della replica Model X-Ray

> **Nota di stato (19 dicembre 2026):** questo documento conserva il ragionamento e i criteri del protocollo E0 originale. La decisione corrente è aggiornata in [docs/scope-revision-original-research-2026-12-19.md](scope-revision-original-research-2026-12-19.md): WP1 è chiuso con limitazioni, non si proseguono altre repliche Model X-Ray e WP2 è attivo sulla CNN D1 candidata. Le indicazioni storiche di blocco WP2 riportate più sotto sono superate.


Data: 18 dicembre 2026  
Stato del riesame al 18 dicembre: **DOCUMENTO STORICO — SUPERATO IL 19 DICEMBRE 2026**  
WP2: **ATTIVATO DALLA REVISIONE DELLO SCOPE DEL 19 DICEMBRE — CNN D1 SMALL**  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## 1. Perché la chiusura precedente viene revocata

Il piano sperimentale originale definisce un vero esperimento di replica prima del canale permutation-only:
- E0-A: X-LSB → X-LSB (in-distribution);
- E0-B: X-LSB → MaleficNet (out-of-distribution);
- E0-C: confronto dei risultati/baseline pubblicati su X-LSB e MaleficNet.

Il criterio dichiarato è un recupero qualitativo dell'AUROC e del vantaggio rispetto alle baseline, non uguaglianza numerica al decimale. Differenze importanti devono essere investigate prima di procedere. Il go/no-go dopo WP1 è esplicito: se la replica non è ragionevole, non si passa al nuovo canale.

La precedente scelta di chiudere WP1 come "riferimento selettivo" ha ristretto lo scope rispetto a questo piano. La decisione è quindi **superata**. Il file `docs/wp1-reference-closure-2026-12-18.md` resta nella storia Git, ma contiene un avviso che ne impedisce l'uso come stato corrente.

## 2. Cosa abbiamo davvero e cosa dimostra

### Evidenze riutilizzabili
- Upstream Model X-Ray fissato al commit indicato.
- Candidate D1 STL10 ricostruita con `hyp_fix + hyp_rand`, epoch 50, 4.693 stati retained, cache `weights.npy` shape `(4693,2864)` float32 e hash verificati.
- Pipeline FSL UB corrente eseguita per 23 severità × 30 repeat = 690 record, tutti strutturalmente validati.
- Audit dei CSV storici e del runner attuale completato.

### Limiti che impediscono il go attuale
1. **E0-A non ancora accettato come risultato comparabile.** Il run ha 690 record e copertura completa per il runner corrente, ma produce una singola balanced accuracy su test benign+attacked concatenato. Il CSV storico ha due righe per anchor: valutazione benign-side (`X=0`) e attacked-side (`X=X_hat`). Da un valore aggregato non si possono ricostruire le componenti class-specific né il Weighted Metric storico.
2. **Payload non allineato.** `MODELXRAY_PAYLOAD_FILE` era unset: il codice ha usato il payload pseudo-casuale predefinito; payload RNG e inizializzazione TensorFlow non sono pienamente fissati. La versione journal 2026 non espone in modo accessibile un payload esatto da confermare; non trasferire automaticamente i dettagli del preprint 2024.
3. **Provenienza D1 non author-confirmed.** Il candidato di 4.693 stati è la ricostruzione pubblica meglio supportata, ma il builder `stl10/dataset.pt` originale non è presente nel repository fissato.
4. **E0-B mancante.** X-LSB→MaleficNet OOD non è stato eseguito e la sua riproducibilità journal-era non è ancora stabilita.
5. **E0-C mancante.** Non è stato completato un confronto delle baseline/figure/tabelle del paper sul protocollo e sulle metriche appropriati.
6. **Baseline sample budget.** Il default 4.000 train + 1.000 test non si applica direttamente a N=4.693: il runner finisce con 693 test. Occorre dichiarare un budget adattato o recuperare una popolazione più fedele; non chiamare il budget adattato "identico al paper".

Questi punti non dimostrano che la replica sia impossibile. Dimostrano soltanto che il go non è ancora giustificato.

## 3. Prossimo lavoro: protocol audit prima di altri run

Non rilanciare la sweep FSL 690× e non avviare WP2. Prima produrre una matrice E0 che associ ogni target del progetto a codice, dato, output, metrica, riferimento pubblicato e gap:

| Condizione | Stato | Passo necessario |
|---|---|---|
| E0-A: X-LSB→X-LSB | Tecnico completo, scientificamente non comparabile | Verificare una valutazione class-specific/metriche storiche tramite adapter project-side; solo se necessario, un piccolo rerun diagnostico |
| E0-B: X-LSB→MaleficNet | Non eseguito | Identificare script, artefatti/cache, protocollo e metriche della versione journal; prima verifica read-only dei dati |
| E0-C: confronto baseline | Non completato | Mappare baseline e risultati pubblicati; definire un budget onesto e condividere il test set/metriche quando possibile |
| Provenienza/payload | Parziale | Tenere journal 2026 separato dal preprint 2024; non acquisire né eseguire malware sconosciuto. Usare un payload sintetico/inerto solo come deviazione esplicita, non come replica esatta |

**Regola anti-spreco:** nessuna nuova sweep lunga finché l'audit non mostra precisamente cosa corregge, quali metriche produrrà e come si confronterà con l'articolo. Verificare prima se si possono recuperare le due componenti class-specific senza rifare il training, ispezionando il punto in cui l'attuale runner concatena i due insiemi di test e scarta il modello FSL.

## 4. Criterio di go/no-go

WP1 può essere chiuso con limitazioni quando:
- E0-A ha metriche confrontabili con la versione journal (o una deviazione minima motivata) e il trend qualitativo è valutabile;
- E0-B è stato eseguito oppure la sua impossibilità pubblicamente documentabile è analizzata e una decisione di scope è concordata;
- E0-C confronta le baseline pertinenti su budget/split espliciti;
- ogni discrepanza importante è stata indagata rispetto a dataset, split, checkpoint, payload e seed;
- il risultato complessivo consente una replica ragionevole del comportamento principale del riferimento.

Un esito negativo è comunque utile se dimostra, con controlli, che le artefatti pubblici non consentono la replica. Ma non va deciso a tavolino prima di aver completato l'audit.

**Solo dopo un go positivo o una revisione esplicita e concordata dello scope WP1 si sblocca WP2.**

## 5. Elementi invariati

- I 690 record non vengono cancellati né rilanciati automaticamente: restano una prova tecnica del runner corrente.
- Nessun codice upstream viene modificato.
- Nessun payload malware sconosciuto viene scaricato o eseguito.
- La domanda centrale MLS e i disegni WP2–WP6 restano validi, ma temporaneamente non operativi.


## 6. Nuovo controllo tecnico delle trasformazioni — 19 dicembre 2026

Il D1 candidate è stato ulteriormente verificato:
- la cache weights.npy coincide bit-per-bit con la vectorizzazione di stl10/dataset.pt, shape (4693,2864), SHA256 21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b;
- tutti i 4.693 state_dict hanno una sola firma parametrica, indici [0,3,6,9,11], 2.864 parametri float32, zero record non canonici;
- il test preliminare delle trasformazioni function-preserving su quattro rappresentanti × cinque operatori ha superato 20/20 confronti in eval mode su input sintetici, errore assoluto massimo 9.54e-7.

Questo risultato valida l'implementazione dell'operatore per i quattro checkpoint rappresentativi e supporta la scelta dei tensori parametrici della coorte. Non valuta la rilevabilità di payload, non sostituisce E0-A/E0-B/E0-C e non costituisce da solo un go WP1.

**Stato formale invariato in base alla regola di sezione 4:** WP1 è ancora IN CORSO e WP2 resta BLOCCATO fino al go/no-go E0 o a una revisione esplicita dello scope. La prova 20/20 è registrata come controllo tecnico preparatorio in experiments/registry.csv e nel report reports/d1-function-preserving-permutation-validation-results-2026-12-19.md.


## 7. Esito della seconda validazione function-preserving — 19 dicembre 2026

La seconda esecuzione aggiornata del test, dopo l'aggiunta degli invarianti esatti, ha superato 20/20 casi (quattro checkpoint rappresentativi × cinque permutazioni). Per tutti i casi: `logits_allclose=True`, `classes_identical=True`, `schema_unchanged=True`, `bitpattern_multiset_unchanged=True`, `inverse_roundtrip_byte_exact=True`. Errore assoluto massimo delle logits: `9.53674316e-07` con ATOL `1e-5` e RTOL `1e-4`.

Il test rafforza la validazione implementativa dell'operatore, ma non testa la rilevabilità steganografica, non copre tutti i 4.693 checkpoint e non soddisfa i requisiti E0. **La decisione formale non cambia: WP1 IN CORSO, WP2 BLOCCATO** fino al go/no-go E0 o a una revisione esplicita e concordata dello scope. Nessun training è stato lanciato.


## 8. E0-A — esito audit di recuperabilità classwise del run da 690 righe (19 dicembre 2026)

Il runner pinned concatena `X_test_b` e `X_test_m`, concatena le rispettive label, esegue un'unica `evaluate_model` e salva esclusivamente `repeat,X_hat,X,centroid,nn` (`run_exp1_scz_oml.py`, righe 70–81). Non salva predizioni/score individuali, embeddings o checkpoint detector. Con test bilanciato, la metrica combinata è `(a0+ai)/2`; da questo scalare non si ricavano univocamente `a0` e `ai`. **Le 690 esecuzioni classwise non sono recuperabili post-hoc.**

Non si rilancia la sweep. I pilot classwise esistenti (X=1,22,23) sono basati su payload sintetico E1 A, split diversi e inizializzazioni non appaiate: sono diagnostica separata, non la scomposizione del run da 690. Report: `reports/e0a-690-classwise-recoverability-audit-2026-12-19.md`.

Questa evidenza non risolve il payload journal né la provenienza D1, quindi non supera E0-A. E0-B resta non eseguito con D2/D4 assenti localmente; E0-C resta descrittivo. Lo stato formale resta **WP1 IN CORSO — WP2 BLOCCATO** fino al go/no-go E0 o a una revisione esplicita concordata.
