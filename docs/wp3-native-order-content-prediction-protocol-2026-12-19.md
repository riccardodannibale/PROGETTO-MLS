# WP3 / H1 — audit non circolare della dipendenza contenuto-posizione

Data: 19 dicembre 2026  
Stato: **COMPLETATO — esito positivo su tutti gli otto test primari; nessun detector steganografico**

## Domanda

Il contenuto dei neuroni contiene un segnale che permette di predire la loro posizione nativa in una CNN small GHRP STL10, su checkpoint host mai visti?

Non testiamo l'uniformità della permutazione residua dopo aver ordinato i neuroni con un canonicalizer basato sullo stesso contenuto: quel test sarebbe circolare. Testiamo direttamente la predicibilità della posizione nativa da una firma del contenuto.

## Coorte e split

- Coorte: D1 candidata locale, file stl10/dataset.pt, 4.693 state_dict, provenienza interna verificata ma non author-confirmed.
- Unità indipendente: checkpoint/trial host.
- Fit: split GHRP trainset (3.286 host).
- Validazione descrittiva: valset (704 host).
- Test primario: testset (703 host).
- Lo script verifica che gli insiemi di path dei tre split siano disgiunti; tutti i neuroni di un host rimangono nello stesso split.

## Firme content-only

Per ciascun neurone nei quattro layer hidden:
- conv1: filtri di output di module_list.0, consumer module_list.3;
- conv2: filtri di output di module_list.3, consumer module_list.6;
- conv3: filtri di output di module_list.6, consumer module_list.9 (FC1, rispettando i blocchi NCHW 3x3);
- fc1: righe di module_list.9, consumer module_list.11.

Feature di ciascun neurone: valori dei pesi entranti ordinati, valori dei pesi uscenti del consumer ordinati, bias. L'ordinamento dei valori rende la firma invariante al riordino del vicino asse nascosto. La firma non contiene l'indice nativo né l'identità dell'host.

## Probe predefiniti

- Logistic regression con StandardScaler (probe lineare).
- HistGradientBoostingClassifier con iperparametri fissati nel codice (probe non lineare).
- Nessun tuning sulla test set e nessun dato dello stesso host in train e test.

Metriche:
- top-1 position accuracy (primaria);
- top-3 accuracy (secondaria), con chance reference `min(3,width)/width`;
- baseline casuale top-1 1 / width per ogni layer;
- IC 95% bootstrap per host;
- null Monte Carlo da permutazione indipendente delle etichette di posizione dentro ciascun host held-out (1.000 repliche);
- p-value corretti Holm per gli otto test (4 layer × 2 probe).

## Interpretazione pre-registrata

- Accuracy test significativamente sopra il null entro-host dopo correzione Holm: evidenza che la posizione nativa è predicibile cross-host dalla firma contenuto scelta.
- Accuracy non sopra il null: nessuna evidenza con questi probe e queste firme; non dimostra uniformità assoluta e non esclude segnali nei pattern coordinati o nelle coordinate non invarianti.
- Differenza tra probe lineare/non lineare: suggerisce se il segnale è prevalentemente lineare o richiede una frontiera non lineare.
- Eventuali risultati devono essere riportati separatamente per layer; non aggregare layer con width differenti senza normalizzazione.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    PYTHONPATH="$GHRP_SRC:$PYTHONPATH" "$PY" -m py_compile scripts/diagnostics/audit_d1_native_order_content_prediction.py
    PYTHONPATH="$GHRP_SRC:$PYTHONPATH" "$PY" scripts/diagnostics/audit_d1_native_order_content_prediction.py

Output predefinito:
$HOME/mlsec-local/runs/wp3_native_order_audit_20261219/

Lo script rifiuta di sovrascrivere una directory esistente. Per un nuovo run specificare un altro --out-dir.

## Limiti

La firma usa distribuzioni dei pesi in entrata/uscita, non coordinate grezze. Questo riduce confondimento da permutazioni di layer vicini ma può perdere segnali dipendenti dalla corrispondenza tra singole connessioni. Un risultato negativo è quindi circoscritto alla famiglia di feature e ai probe pre-registrati. La coorte è la ricostruzione locale candidata, non la popolazione journal author-confirmed.

## Risultati dell'esecuzione — 19 dicembre 2026

| Layer | Probe | Validation top-1 | Test top-1 | Chance | Bootstrap 95% CI | Null 95% | p empirico |
|---|---|---:|---:|---:|---:|---:|---:|
| conv1 | Logistic | 0,2145 | 0,2043 | 0,1250 | [0,1876; 0,2216] | 0,1318 | 0,000999 |
| conv1 | HistGradientBoosting | 0,2601 | 0,2621 | 0,1250 | [0,2425; 0,2831] | 0,1323 | 0,000999 |
| conv2 | Logistic | 0,2427 | 0,2477 | 0,1667 | [0,2319; 0,2646] | 0,1752 | 0,000999 |
| conv2 | HistGradientBoosting | 0,3007 | 0,2888 | 0,1667 | [0,2700; 0,3094] | 0,1766 | 0,000999 |
| conv3 | Logistic | 0,3402 | 0,3499 | 0,2500 | [0,3307; 0,3684] | 0,2632 | 0,000999 |
| conv3 | HistGradientBoosting | 0,3540 | 0,3748 | 0,2500 | [0,3524; 0,3962] | 0,2632 | 0,000999 |
| fc1 | Logistic | 0,0915 | 0,0896 | 0,0500 | [0,0828; 0,0967] | 0,0531 | 0,000999 |
| fc1 | HistGradientBoosting | 0,2094 | 0,1963 | 0,0500 | [0,1762; 0,2159] | 0,0531 | 0,000999 |

Tutti gli otto p empirici sono al minimo risolvibile con 1.000 null permutation. Il limite conservativo per otto test è 8 × 0,000999 = 0,007992, quindi tutti restano significativi a α = 0,05 anche dopo correzione familiare. Il codice applica Holm agli otto p-value; poiché tutti sono al minimo 1/1001, ogni p-value aggiustato è 8/1001 = 0,007992.

**Esito:** posizione nativa predicibile cross-host per tutti e quattro i layer e per entrambi i probe, rispetto alla firma content-only pre-registrata. H1 è supportata nel cohort D1 candidato.

Il log console non riporta le top-3 benché siano registrate nel CSV; non vengono riportate qui. Il CSV per-host e il manifest sono locali e non sono ancora stati esaminati per eterogeneità root/dropout/attivazione. La coorte resta una ricostruzione candidata non author-confirmed.

Report: reports/wp3-h1-native-order-content-prediction-results-2026-12-19.md. Metriche CSV locali SHA256: 68d4e3c013a04d5481e555096131335c588931a0b02d0f8123a735bd9b14a68e.

## Decisione

WP3 è completato. WP4 è il prossimo gate: costruire e verificare il benchmark benign-vs-stego appaiato per host. Non addestrare detector prima dei controlli anti-leakage e della baseline permutation-invariant.