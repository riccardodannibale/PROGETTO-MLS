# WP3 / H1 — audit non circolare della dipendenza contenuto-posizione

Data: 19 dicembre 2026  
Stato: **PRONTO PER ESECUZIONE — probe statistici, nessun detector steganografico**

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
