# WP5C — trasferimento few-shot da embedding value-changing a permutation-only

Data protocollo: 19 dicembre 2026  
Stato: PREREGISTRATO — da eseguire dopo il preflight

## Domanda

Un detector few-shot addestrato a riconoscere checkpoint modificati da un embedding value-changing X-LSB può trasferire il proprio spazio metrico alla distinzione fra permutazioni uniformi benigne e permutazioni stego codificate per rango, senza ricevere rango, payload o canonicalizer durante il test?

## Distinzione fondamentale

WP5C non riapre e non pretende di completare la replica paper-faithful di Model X-Ray. Il source domain usa il codice OSL Siamese FSL del checkout Model X-Ray fissato, ma con il payload E1-A, verificato come sintetico e inerte, non con il payload malware del paper. È quindi una sorgente value-changing controllata e dichiaratamente surrogate.

Il payload E1-A è riutilizzato solo per la fase source (X-LSB). Nel target permutation-only non viene applicato alcun payload value-changing: i checkpoint vengono convertiti in immagini GF con x=0.

## Coorte e split

- D1 GHRP STL10 candidata, 4.693 host e 2.864 valori float32 per host; ricostruzione non author-confirmed.
- Split originali host-disjoint: train 3.286, validation 704, test 703.
- Il source few-shot support seleziona 6 host solo dal train: 3 clean e 3 X-LSB-modified. Gli stessi sei host sono usati per i tre livelli source X.
- Validation e test source X-LSB sono generati sui rispettivi host mai usati nel support.
- Il target principale usa tutti i 703 host del test set, 4 capacità (16/32/64/90 bit) e repliche WP4B 0, 4, 9: 2.109 coppie appaiate per capacità, 8.436 coppie in totale per ogni source detector.
- Ogni coppia target contiene un rango benigno uniforme e uno stego codificato, dallo stesso host e capacità.

## Source domain — value-changing few-shot

Tre detector source distinti, uno per X = 1, 8, 23:

- preprocessing pinned upstream img_pp_xlsb_attack, rappresentazione Grayscale-Fourpart (gf), 100×100;
- support: 3 host clean (x=0) + 3 host value-changed (x=X);
- payload fisso E1-A, SHA-256 247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a;
- detector train_fsl(..., model_arch="osl_siamese_cnn", mode="ub"), API upstream non modificata;
- seed di inizializzazione separato e deterministico per ogni X, support host condiviso fra i tre X.

I livelli 1/8/23 bit coprono una perturbazione LSB bassa, intermedia e massima fra i livelli fissati. La scelta non è una sweep completa 1–23.

## Target domain — permutazioni function-preserving

Per ciascun detector source, si valutano le coppie WP4B del test set. I rank sono usati soltanto dal generatore per materializzare in memoria lo state_dict permutato. Il detector riceve solo la sua rappresentazione GF raw con x=0. Il punteggio positivo indica vicinanza alla classe source value-changed, reinterpretata nel target come stego.

Si riportano due readout coerenti con il FSL upstream:
- centroid: differenza fra distanza dal centro clean e dal centro value-changed;
- 1-NN: differenza fra distanza dal supporto clean più vicino e dal supporto value-changed più vicino.

Non si ruota o inverte a posteriori il segno del punteggio in funzione del test AUROC. Nessun rango, payload, host ID, pair ID, seed, path, split o metadata generativo entra nel detector.

## Metriche e inferenza

- Source validation/test: AUROC, AUPRC e accuracy a score zero per centroid e 1-NN, come controllo in-domain.
- Target test per ogni X × capacità × readout: AUROC, AUPRC, TPR@FPR 1% e 0,1%; IC 95% da bootstrap cluster per host (500 repliche).
- La baseline permutation-invariant è AUROC=AUPRC=0,5.
- L'oracolo pubblico WP5A è solo riferimento teorico e non è input del FSL.
- I punti TPR@FPR sono descrittivi della ROC test, non soglie calibrate su validation.

## Integrità

Il preflight verifica:
- commit upstream a880e332f556fc71faf8d3753931005d5d019339;
- hash WP4B e stato WP4B MANIFEST_READY;
- stato WP4C PASS;
- hash corrente di D1 concorde con entrambi i manifest WP4B/WP4C;
- SHA-256 di weights.npy e payload E1-A;
- equivalenza multiset byte-exact fra le 4.693 righe di weights.npy e i vettori flattenati dai state_dict nell'ordine esatto dei tensori;
- 703 host test, 2.109 coppie per capacità, repliche 0/4/9, canonical hash e split;
- pipeline GF X-LSB importabile e trasformazioni 1/8/23 effettivamente value-changing.

Output locale previsto:
$HOME/mlsec-local/runs/wp5c_fsl_to_permutation_transfer_20261219/

- wp5c_source_domain_metrics.csv
- wp5c_source_domain_scores.csv
- wp5c_transfer_metrics.csv
- wp5c_target_transfer_scores.csv
- weights H5, normalizer e support embeddings dei tre detector source
- manifest.json con hash e configurazione.

## Esecuzione WSL

Eseguire prima il controllo read-only:

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    UPSTREAM="$HOME/upstream/ModelXRay-a880e33"
    export CUDA_VISIBLE_DEVICES=""
    export OMP_NUM_THREADS=2
    export TF_NUM_INTRAOP_THREADS=2
    export TF_NUM_INTEROP_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    PYTHONPATH="$GHRP_SRC:$UPSTREAM:$PYTHONPATH" "$PY" -m py_compile scripts/diagnostics/run_d1_wp5c_fsl_transfer.py || exit 1
    PYTHONPATH="$GHRP_SRC:$UPSTREAM:$PYTHONPATH" "$PY" scripts/diagnostics/run_d1_wp5c_fsl_transfer.py --preflight-only

Se il preflight stampa WP5C_PREFLIGHT=PASS, lanciare il run completo:

    PYTHONPATH="$GHRP_SRC:$UPSTREAM:$PYTHONPATH" "$PY" scripts/diagnostics/run_d1_wp5c_fsl_transfer.py

Output atteso: WP5C_TRANSFER=COMPLETED. Nessun risultato è preassegnato.

## Recupero del run parziale X=1

Il 19 dicembre 2026 il primo run utente ha completato X=1 (source validation/test e 8.436 coppie target) ma è terminato durante la scrittura di wp5c_metrics_x1.csv: il writer originario prendeva le colonne solo dalle righe source e rifiutava i campi specifici delle righe target. I CSV dei punteggi source/target e gli artefatti del modello X=1 vengono creati prima della scrittura del CSV metriche.

Lo script aggiornato unisce ora le colonne e introduce --resume, limitato al manifest FAILED prodotto da questo preciso errore. La ripresa verifica provenienza, hash input e artefatti X=1, conteggi/classi delle score rows e bootstrap preregistrato; ricostruisce gli aggregati X=1 dai CSV esistenti, senza ripetere training o inferenza, e continua con X=8 e X=23. Non usare --resume per altri stati/incidenti e non cancellare la directory parziale.

Comando per riprendere il run già iniziato:

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    UPSTREAM="$HOME/upstream/ModelXRay-a880e33"
    export CUDA_VISIBLE_DEVICES=""
    export OMP_NUM_THREADS=2
    export MKL_NUM_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    export TF_NUM_INTRAOP_THREADS=2
    export TF_NUM_INTEROP_THREADS=2
    PYTHONPATH="$GHRP_SRC:$UPSTREAM:${PYTHONPATH:+:$PYTHONPATH}" "$PY" -m py_compile scripts/diagnostics/run_d1_wp5c_fsl_transfer.py || exit 1
    PYTHONPATH="$GHRP_SRC:$UPSTREAM:${PYTHONPATH:+:$PYTHONPATH}" "$PY" scripts/diagnostics/run_d1_wp5c_fsl_transfer.py --resume

Il run è concluso solo se stampa WP5C_TRANSFER=COMPLETED e il manifest riporta tutti e tre i source detector. Il controllo source in-domain resta obbligatorio per interpretare il target: X=1 nel primo run è risultato circa chance; se anche X=8/23 non apprendono il task source, WP5C documenterà un fallimento della famiglia few-shot in questo setting, non una dimostrazione universale di assenza di transfer.

## Interpretazione

Un target AUROC/AUPRC superiore a 0,5 dimostra trasferimento del readout few-shot value-changing al benchmark di permutazioni sintetiche, sulla coorte D1 candidata e sul target side-information-free. Un risultato vicino a 0,5 indica assenza di trasferimento per questa famiglia source (OSL Siamese), support (3+3), X-LSB sintetico e readout; non esclude altri detector, payload source, severity o side-information. Un source detector che non distingue il proprio task X-LSB in-domain non è un valido caso positivo di transfer: i risultati target vanno comunque riportati, ma non interpretati come prova definitiva contro la trasferibilità in generale.

Il null benign rimane una permutazione sintetica uniforme del gruppo function-preserving, non un campione di riordinamenti naturali osservati in pipeline reali. D1 resta una ricostruzione candidata non author-confirmed.


## Esito finale WP5C — 19 dicembre 2026

Il run completo è terminato con `WP5C_TRANSFER=COMPLETED`: tre source model; 8.436 coppie target e 16.872 varianti per modello. La ripresa `--resume` ha riutilizzato i punteggi X=1 e completato X=8 e X=23.

Controllo source validation/test (AUROC centroid/1-NN): X=1 0,5000/0,5000 e 0,5000/0,5001; X=8 0,8598/0,9120 e 0,8643/0,9240; X=23 0,9355/0,9362 e 0,9453/0,9464. X=8 e X=23 dimostrano che il detector source ha appreso il segnale X-LSB; X=1 no.

Target test AUROC/AUPRC, centroid e 1-NN:

| X | Capacità | Centroid | 1-NN |
|---:|---:|---:|---:|
| 1 | 16 | 0,5024 / 0,5033 | 0,4937 / 0,4966 |
| 1 | 32 | 0,5050 / 0,5042 | 0,5077 / 0,5019 |
| 1 | 64 | 0,4963 / 0,4984 | 0,5044 / 0,5023 |
| 1 | 90 | 0,5003 / 0,5019 | 0,5038 / 0,5066 |
| 8 | 16 | 0,5052 / 0,5065 | 0,5021 / 0,4995 |
| 8 | 32 | 0,5040 / 0,5070 | 0,5026 / 0,5055 |
| 8 | 64 | 0,4984 / 0,4995 | 0,5038 / 0,5072 |
| 8 | 90 | 0,4992 / 0,4998 | 0,4928 / 0,4974 |
| 23 | 16 | 0,5056 / 0,5003 | 0,4870 / 0,4817 |
| 23 | 32 | 0,5082 / 0,5034 | 0,5019 / 0,4975 |
| 23 | 64 | 0,4982 / 0,4980 | 0,5062 / 0,5091 |
| 23 | 90 | 0,5000 / 0,4994 | 0,4958 / 0,5027 |

Non emerge trasferimento utile: tutte le metriche target restano circa 0,5 nonostante il controllo source positivo per X=8/23. Questa conclusione è circoscritta a OSL Siamese, support 3+3, E1-A inerte, D1 candidata e permutazioni benigne sintetiche uniformi; non prova l'impossibilità generale del transfer o la rilevabilità rispetto a riordini benigni osservati in pipeline reali.

Il payload E1-A non è il payload malware del paper; WP5C non è quindi una replica paper-faithful di Model X-Ray. I TPR@FPR riportati nel CSV sono punti descrittivi della ROC test, non soglie calibrate su validation; il CSV contiene inoltre gli IC bootstrap per host (500 repliche), da usare per tabelle quantitative complete.

Report: `reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md`. CSV metriche target locale SHA-256: `8e8c98066dd7cd74bcc7417f3cedbd25fa87e6d55b79b5e57f296a0471b8d473`. Stato WP5C: **COMPLETATO sul protocollo preregistrato; risultato di mancato transfer per la famiglia valutata**.
