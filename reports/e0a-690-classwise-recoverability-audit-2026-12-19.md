# E0-A — audit di recuperabilità delle metriche classwise dal run FSL da 690 righe

Data: 19 dicembre 2026  
Esito: **READ-ONLY PASS — metriche classwise non recuperabili dai soli output aggregati**  
Project HEAD esaminato: `cec4c49b85c99f2b934683175f792a58ea1bce4bd369e8b1bba0592f956e0c0e`  
Upstream pinned: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Domanda

Si possono ricostruire `a0` (accuratezza sui test benigni) e `ai` (accuratezza sui test attaccati) per ognuna delle 690 esecuzioni già completate, senza riaddestrare i detector?

## Evidenza dal codice upstream pinned

In `scripts/experiments/run_exp1_scz_oml.py`, il percorso FSL:

1. costruisce separatamente `X_test_b` (test benigno, `x=0`) e `X_test_m` (test attaccato, `x=x`), righe 70–73;
2. concatena i due blocchi in `X_test` e le etichette in `y_test`, righe 74–75;
3. chiama una sola volta `evaluate_model(model, X_test, y_test)`, riga 79;
4. salva soltanto `repeat`, `X_hat`, `X`, `centroid` e `nn`, righe 80–81.

La funzione `model_xray/fsl/evaluate.py::evaluate_model` è un wrapper per `model.test_all(..., return_acc=True)` e restituisce il dizionario con le due accuratezze aggregate `centroid` e `nn` (righe 23–34). Il runner non salva predizioni individuali, score per esempio, embedding di test o checkpoint del detector che consentano una rivalutazione post-hoc.

Fonti pinned:
- [runner Exp1, righe 70–81](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/experiments/run_exp1_scz_oml.py#L70-L81)
- [wrapper evaluate_model, righe 23–34](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/model_xray/fsl/evaluate.py#L23-L34)

## Perché l'informazione non è invertibile

Il test set contiene lo stesso numero di esempi benigni e attaccati. Pertanto l'accuracy aggregata è la balanced accuracy:

\[ A_{combined} = \frac{a_0 + a_i}{2}. \]

Una singola osservazione `A_combined` fornisce un'equazione con due incognite. Per esempio, `A_combined=0.5` è compatibile sia con `(a0, ai)=(0.5,0.5)` sia con `(0.2,0.8)` (e con molte altre coppie). Il valore aggregato non identifica i due termini separati.

Il CSV consolidato locale delle 690 osservazioni ha schema `repeat,X_hat,X,centroid,nn`, 690 righe e SHA-256 `a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d`. L'output contiene quindi solo le due metriche aggregate per ciascuna coppia repeat/severità, non `a0` e `ai`.

**Conclusione:** le metriche classwise delle 690 esecuzioni non sono ricostruibili dai CSV/manifest aggregati attualmente conservati. Per ottenerle servirebbe rieseguire la valutazione con accesso al detector addestrato e alle predizioni/ai dati di test separati; il runner originale non ha salvato il detector. Un nuovo addestramento non è giustificato in assenza del payload e della popolazione D1 author-confirmed, perché produrrebbe ancora un risultato surrogate/non paper-faithful.

## Risultati classwise già disponibili: restano separati

Esiste già un pilot classwise separato su tre anchor `X=1,22,23`, tre split NumPy (seed 0,1,2), e payload sintetico inerte E1 A. Ha eseguito 9 training, verificato 9 identità balanced-accuracy e prodotto `a0`/`ai` espliciti. Tuttavia:
- usa il payload sintetico A, mentre il run da 690 righe aveva `MODELXRAY_PAYLOAD_FILE` unset e usava flussi di payload pseudo-casuali non seedati;
- copre solo tre anchor, non `X=1…23`;
- split e inizializzazioni non sono appaiati al run da 690 righe;
- usa la ricostruzione D1 locale da 4.693 vettori, non una popolazione journal author-confirmed.

Di conseguenza, quei valori sono diagnostica classwise autonoma e non possono essere attribuiti retroattivamente alle 690 esecuzioni o combinati con esse come se fossero una stessa condizione.

Report già disponibili:
- `reports/e0a-classwise-boundary-pilot-results-2026-12-18.md`
- `reports/e0a-classwise-seed-stability-2026-12-18.md`
- `reports/e0a-local-690-vs-cached-classbalanced-discrepancy-2026-12-19.md`

## Decisione operativa

- Nessuna nuova sweep 690× e nessun nuovo training per tentare di recuperare metriche che non sono state salvate.
- Il CSV aggregato resta valido per le accuratezze aggregate/BA che contiene; non va rietichettato come classwise.
- Il cache storico upstream resta classwise (`X=0` e `X=X_hat`), ma il suo confronto con il run locale rimane descrittivo e non appaiato.
- E0-A non supera il gate paper-faithful: payload e provenance D1 restano disallineati/non confermati.
- E0-B resta non eseguito per assenza locale documentata degli artefatti D2/D4; E0-C è un audit descrittivo, non un benchmark appaiato.
- **WP1 resta IN CORSO; WP2 resta formalmente BLOCCATO** fino a go/no-go E0 o a una revisione esplicita e concordata dello scope.

Questo audit è read-only. Nessun detector è stato addestrato, nessun checkpoint modificato e nessun payload malware acquisito o eseguito.
