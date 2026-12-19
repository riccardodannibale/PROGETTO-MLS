# WP5B — detector position-sensitive sui tensori raw

Data protocollo: 19 dicembre 2026  
Stato: **COMPLETATO — primo detector learned position-sensitive eseguito; WP5C prossimo**

## Domanda

Un detector addestrato su checkpoint permutati può distinguere le permutazioni stego da quelle benigne host-matched quando riceve soltanto i valori dei parametri nelle loro coordinate osservate, senza canonicalizer, rango o payload come side-information?

## Prerequisiti e coorte

- WP3/H1 positivo su 8/8 probe host-held-out.
- WP4A canonicalizer equivariant verificato su 4.693 host e 23.465 trasformazioni.
- WP4B manifest di 187.720 coppie.
- WP4C decoding e preservazione funzione verificati su 288/288 varianti campionate.
- WP5A oracle pubblico e baseline invariant completati; report dei risultati disponibile.

D1 è la CNN small GHRP STL10 candidata (4.693 host, 2.864 parametri), non author-confirmed. Split host-disjoint: train 3.286, validation 704, test 703. Ogni host ha 10 coppie per capacità (16/32/64/90 bit).

## Input del detector e controlli anti-leakage

Per ogni variante si materializza in memoria lo state_dict corrispondente al rango WP4B e si passa al detector solo il vettore ordinato dei 2.864 valori float32, concatenando i tensori secondo un ordine fisso:

1. module_list.0.weight, module_list.0.bias
2. module_list.3.weight, module_list.3.bias
3. module_list.6.weight, module_list.6.bias
4. module_list.9.weight, module_list.9.bias
5. module_list.11.weight, module_list.11.bias

Il rango è letto solo dal generatore per materializzare i tensori e non entra mai nella feature vector. Sono esplicitamente esclusi: payload, rango, host ID, pair ID, seed, path, split, root, dropout, nonlinearity e qualunque metadata di generazione. I metadati restano disponibili solo per raggruppamento, controllo degli split e output delle metriche.

Il detector non riceve il checkpoint originale/canonico insieme alla variante: vede un singolo vettore di valori ordinati. Le due classi vengono costruite da coppie dello stesso host, ma tutte le varianti dello stesso host rimangono nel suo split.

## Modello fissato prima del run

Un classificatore lineare logistico ottimizzato con SGD:

- SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-4, learning_rate="optimal", average=True);
- standardizzazione coordinata con StandardScaler, stimata esclusivamente sui dati train;
- 3 epoche, batch di 32 host, seed 20261222;
- un modello separato per ciascuna capacità;
- validation riportata in modo descrittivo; nessuna selezione di iperparametri sul test.

Questa è una baseline learned position-sensitive semplice e riproducibile, non una replica di Model X-Ray e non ancora il transfer WP5C.

## Metriche

Per ogni capacità si riportano sul test set:

- AUROC e AUPRC;
- TPR@FPR 1% e 0,1% come punti descrittivi della ROC empirica sul test. Non sono soglie calibrate su validation e poi fissate sul test; per un operating point deployment-ready occorrerà una calibrazione validation-only separata;
- intervalli al 95% da bootstrap cluster per host (500 repliche).

La baseline permutation-invariant resta AUROC=AUPRC=0,5. L'oracolo WP5A viene riportato come riferimento superiore e non è una feature del detector.

## Integrità e output

Lo script controlla gli hash SHA-256 attesi dei due CSV WP4B e confronta l'hash corrente del D1 candidate dataset.pt con i digest registrati indipendentemente nei manifest WP4B e WP4C. Richiede WP4B=MANIFEST_READY e WP4C=PASS; verifica anche conteggi e corrispondenza state_dict/canonical hash, oltre a 10 coppie per host/capacità. Tutte le varianti vengono materializzate soltanto in memoria.

Output locale previsto:
$HOME/mlsec-local/runs/wp5b_position_sensitive_d1_20261219/

- wp5b_detector_metrics.csv
- wp5b_test_scores.csv
- un file .npz con coefficienti e scaler per ogni capacità
- manifest.json con hash e configurazione.

Il test set di 703 host non viene usato per fit, scalatura o selezione. Il suo uso è limitato alla valutazione dopo il completamento del training.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    export OMP_NUM_THREADS=2
    export MKL_NUM_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    PYTHONPATH="$GHRP_SRC" "$PY" -m py_compile scripts/diagnostics/train_d1_wp5b_position_sensitive.py || exit 1
    PYTHONPATH="$GHRP_SRC" "$PY" scripts/diagnostics/train_d1_wp5b_position_sensitive.py

Output atteso: WP5B_POSITION_SENSITIVE=COMPLETED. Nessun risultato è pre-assegnato: le metriche verranno riportate soltanto dal run effettivo.

## Interpretazione

Se il detector supera la baseline invariant sul test host-held-out, dimostra che le coordinate raw contengono segnale trasferibile tra host per distinguere il null benign sintetico dalle permutazioni stego del codec pubblico. Non dimostra rilevabilità contro riordinamenti naturali reali né generalizzazione ad architetture diverse. Un risultato vicino al caso indica che questa baseline lineare non cattura il segnale; non esclude detector non lineari o side-information diverse.

Il null benign rimane una permutazione sintetica uniforme sul gruppo function-preserving. Non va descritto come campione di permutazioni prodotte da training o deployment reali.


### Nota di correzione del preflight

La prima versione dello script conteneva due stringhe di hash copiate in modo errato (l'hash host aveva 66 caratteri e quello D1 62, quindi non erano digest SHA-256 validi). Il run si è fermato prima di caricare i checkpoint o addestrare. La versione corretta mantiene i digest CSV verificati e lega il digest D1 ai valori concordi nei manifest WP4B e WP4C, evitando una nuova trascrizione manuale.

## Esito dell'esecuzione — 19 dicembre 2026

Il run è terminato con `WP5B_POSITION_SENSITIVE=COMPLETED`. I quattro detector SGD logistic hanno usato solo il vettore raw di 2.864 float32, con scaler train-only e split host-held-out 3.286/704/703.

| Payload | AUROC validation | AUPRC validation | AUROC test | AUPRC test | TPR ROC @ FPR 1% | TPR ROC @ FPR 0,1% |
|---:|---:|---:|---:|---:|---:|---:|
| 16 bit | 0,7832 | 0,7724 | 0,7815 | 0,7782 | 0,0962 | 0,0477 |
| 32 bit | 0,7359 | 0,7259 | 0,7278 | 0,7274 | 0,0856 | 0,0410 |
| 64 bit | 0,4997 | 0,5010 | 0,4960 | 0,4971 | 0,0073 | 0,0006 |
| 90 bit | 0,4965 | 0,4970 | 0,4967 | 0,4985 | 0,0100 | 0,0014 |

Le TPR@FPR sono punti della ROC del test e non stime a soglia fissata a priori. AUROC/AUPRC costituiscono i confronti threshold-free primari. IC bootstrap cluster per host (500 repliche) sono calcolati e salvati nel metrics CSV locale; il log condiviso non stampa i valori.

Metrics CSV locale SHA256 `052cbc0c370fbe9a3ab2b149283b4dfbc4d524b5626d2284ce8776c3bda3e619`; output directory `$HOME/mlsec-local/runs/wp5b_position_sensitive_d1_20261219/`. Report: `reports/wp5b-position-sensitive-detector-results-2026-12-19.md`.

Conclusione: baseline learned positiva a 16/32 bit, circa casuale a 64/90 bit. Nessuna pretesa di detection operativa a soglia calibrata. WP5B completato; WP5C transfer è il prossimo passo.