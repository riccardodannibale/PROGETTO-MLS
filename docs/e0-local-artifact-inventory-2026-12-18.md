# E0 — inventario locale degli artefatti

Data: 18 dicembre 2026  
Metodo: esecuzione utente di \`scripts/diagnostics/audit_e0_local_artifacts.py\`  
Nessun file modello/dato aperto; nessun payload eseguito.

| Artefatto / variabile | Esito |
|---|---|
| \`MODELXRAY_GHRP_DIR\` | \`/home/ricca/data/modelxray/ghrp_zoos\` |
| D1 \`stl10/weights.npy\` | presente, 53.763.136 byte |
| D2 \`famous_le_10m/mcwa.h5\` | assente |
| D3 \`famous_le_100m/mcwa.h5\` | assente |
| \`MODELXRAY_MALEFICNET_DIR\` | non configurata |
| \`MODELXRAY_MALEFICNET_DOWNLOADS\` | non configurata |
| \`MODELXRAY_MALEFICNET_PAYLOADS\` | non configurata |
| \`MODELXRAY_PAYLOAD_FILE\` | non configurata |

## Implicazioni per WP1

1. **E0-A è il percorso immediatamente praticabile lato dataset.** D1 \`weights.npy\` esiste. Rimane il payload gate: il protocollo pubblico descrive un payload reale, ma l'inventario non trova una variabile/file esplicito. Non assumere che il payload random usato nei 690 run sia quello degli autori. Prima di una replica class-specific, verificare se un payload di protocollo è già presente in una posizione locale autorizzata. Se non è disponibile, un file sintetico deterministico inerte può essere usato solo per un pilot diagnostico, marcato come deviazione e non come riproduzione fedele.
2. **E0-B è bloccato da input assenti.** Mancano D2 Famous Small e le cache D4 MaleficNet GF50; inoltre non sono configurati i path per gli eventuali checkpoint/payload MaleficNet. Il runner Exp2.5 richiede D2 per training/ID evaluation e D4 per il test OOD. Nessun download o esecuzione di malware è autorizzato da questo audit.
3. **D3 manca**, ma non blocca il runner Exp2.5 MaleficNet. Serve per gli esperimenti Famous Large OOD di Exp2.
4. L'inventario controlla solo i percorsi definiti dallo script; non prova che nessun file equivalente esista altrove.

## Prossime azioni

- Non rilanciare la griglia 690×.
- Risolvere il payload gate E0-A prima del pilot class-specific.
- Separatamente, verificare come ottenere in modo legittimo e riproducibile D2; D4 deve essere già presente oppure la sua indisponibilità va documentata. Non eseguire injector o payload sconosciuti.
- WP2 resta bloccato fino al go/no-go complessivo WP1.

## Ricerca aggiuntiva dei nomi payload/malware — eseguita dall'utente, 18 dicembre 2026

Comando:
```bash
find "$HOME/data/modelxray" -maxdepth 5 -type f \
  \( -iname '*payload*' -o -iname '*malware*' \) \
  -printf '%p (%s bytes)\\n'
```

**Esito:** nessuna riga restituita. Nell'albero `$HOME/data/modelxray`, fino a profondità 5, non sono stati trovati file i cui nomi contengano `payload` o `malware`.

**Limite dell'evidenza:** ricerca limitata al percorso indicato, alla profondità indicata e ai nomi dei file; non esclude un payload in un'altra directory o con nome non corrispondente ai due pattern. Nessun contenuto è stato aperto o eseguito. Il payload gate E0-A resta quindi **irrisolto**; il classwise pilot non è stato avviato.

## Ricerca estesa nella home — eseguita dall'utente, 18 dicembre 2026

Comando utente: `find "$HOME" -maxdepth 6 -type f \( -iname '*payload*' -o -iname '*malware*' \)`.

La ricerca ha restituito, tra gli altri, questi candidati rilevanti:

| Percorso/insieme | Risultato osservato | Stato interpretativo |
|---|---|---|
| `~/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin` e `payload_B.bin` | entrambi 358 byte | candidati E1 da verificare; directory label non prova origine dal paper |
| `~/mlsec-local/runs/e1/paper_distinct_smoke_20261208/payload_A.bin` e `payload_B.bin` | entrambi 358 byte | candidati smoke E1; non assumere equivalenza con full |
| `~/mlsec-local/runs/e1_payload_correlation_pilot_20261208/payload_A.bin` e `payload_B.bin` | entrambi 358 byte | candidati di un precedente pilot E1 |
| `~/consegna/PROGETTO-MACHINE-LEARNING-SECURITY/results/e1/payload_correlation_paper_distinct_20261209/payload_A.bin` e `payload_B.bin` | entrambi 358 byte | copie nel progetto di consegna; identità con i file di origine non ancora verificata |
| `~/mlsec-local/runs/e5/.../synthetic_inert_payload.bin` | file esplicitamente nominati synthetic/inert, 256 byte | surrogati sintetici; non payload originali |
| `~/mlsec-local/runs/e1*/**/payload_manifest.csv` | manifest multipli, incluse copie molto grandi | metadati sperimentali, non file payload |

La ricerca include anche nomi non pertinenti (ad es. `huggingface_hub/_webhooks_payload.py` e lo script di generazione `create_inert_payload.py`). Il criterio di ricerca è basato su nomi file, non sul contenuto.

### Interpretazione e gate

- I file da 358 byte sono **candidati da verificare**, non ancora accettati come input del runner Model X-Ray.
- Il nome `paper_distinct` è un'etichetta della cartella/run; da solo non prova che i byte coincidano con il payload del paper né che provengano dagli autori.
- Occorre verificare documentazione E1, manifest, hash e uguaglianza tra copie. L'analisi deve restare read-only: non eseguire i binari, non caricarli come codice e non lanciarli in alcun ambiente.
- Fino a quando la provenienza e la semantica non sono confermate, non impostare `MODELXRAY_PAYLOAD_FILE` e non avviare il pilot class-specific.

## Verifica provenienza dei candidati A/B — eseguita dall'utente, 18 dicembre 2026

L'utente ha consultato `~/consegna/PROGETTO-MACHINE-LEARNING-SECURITY/docs/PAYLOAD_CORRELATION_EXPERIMENT.md`, calcolato gli SHA-256 dei quattro file e confrontato le copie con `cmp`. La documentazione E1 afferma esplicitamente che l'esperimento usa **solo payload sintetici inerti**, senza malware o codice eseguibile; A è un payload base deterministico di 358 byte e B è una permutazione degli stessi 358 byte. I due file hanno per costruzione identici istogramma di byte e conteggi di bit, ma ordine dei byte differente. La motivazione dei 358 byte è allineare le capacità X-LSB del vettore host E1 da 2.864 parametri (8, 16 o 23 blocchi completi agli anchor X=8,16,23).

Hash verificati:
- E1 `paper_distinct_full_20261209/payload_A.bin`: `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`.
- E1 `paper_distinct_full_20261209/payload_B.bin`: `46c68eb28d14546fd7006dc68842eaee70ff937fe5184af283b589e9f357632e`.
- Copia A nel progetto di consegna: hash identico.
- Copia B nel progetto di consegna: hash identico.
- `cmp`: A identici; B identici.

La sezione E1 del documento (support-design ablation) chiarisce che `paper_distinct` indica sei identità di supporto distinte (3 benign + 3 stego) per allinearsi alla struttura 3+3 di Model X-Ray Exp1. **Non** qualifica i byte del payload come payload originale del paper. Il documento E1 dichiara i payload sintetici/inerti e definisce il run come ablation esplorativa.

### Esito per E0-A

**I file A/B sono esclusi come payload originale di Model X-Ray.** Possono essere considerati solo come input sintetici inerti per un pilot diagnostico con deviazione esplicita, qualora si decida di farlo. Non risolvono il requisito di replica con payload paper-protocol. I precedenti 690 run usavano invece il default pseudo-random upstream (`MODELXRAY_PAYLOAD_FILE` unset): sono una terza condizione, da non confondere con A/B.

Nessun binario è stato aperto come codice o eseguito. Il file manifest E1 è stato ispezionato solo tramite header e prima riga; i payload non sono stati letti/interpretati. Il gate E0-A per una replica paper-faithful rimane aperto.

## Riconciliazione delle fonti sul payload D1 — 18 dicembre 2026

Fonti primarie controllate:
- Articolo journal 2026, *Journal of Information Security and Applications* 101, 104517, DOI `10.1016/j.jisa.2026.104517`: la dichiarazione di disponibilità dati afferma che la pipeline completa è pubblica e che le varianti attaccate vengono rigenerate dal framework, non redistribuite, perché conterrebbero copie dei modelli originali con payload malware incorporati.
- Upstream fissato `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`, `REPRODUCING.md`: gli artefatti `_repro.csv` end-to-end sono descritti come prodotti con un payload malware reale tramite `$MODELXRAY_PAYLOAD_FILE`.
- Stesso upstream, `model_xray/data/paths.py` e `model_xray/data/attack_pipeline.py`: `MODELXRAY_PAYLOAD_FILE` è opzionale; quando unset il runner usa `PayloadType.RANDOM`, cioè byte pseudo-casuali uniformi. Non equivale al payload reale indicato per la riproduzione.
- Preprint 2024 (arXiv:2409.19310 / versione ResearchGate): per il dataset Small CNN Zoo / STL10 riporta il campione MalwareBazaar con SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, chiamato `m_6054_f`.

### Interpretazione rigorosa

Il fingerprint SHA-256 del preprint 2024 è ora un **candidato di provenienza utile per una ricerca locale**, ma non prova che il journal 2026 abbia mantenuto lo stesso campione: il testo journal accessibile e i file upstream fissati non specificano questo hash. La documentazione journal dichiara che i payload/varianti attaccate non sono redistribuiti; il codice si aspetta un file fornito esternamente. Non scaricare né eseguire il campione da MalwareBazaar.

Ricerca locale successiva, solo per nomi e senza aprire file:
```bash
find "$HOME" -maxdepth 7 -type f \(
  -iname '*6054f328*' -o -iname '*6054_f*' -o -iname '*eb5aa5a3*'
\) -printf '%p (%s bytes)\\n' 2>/dev/null
```

Se viene trovato un file candidato, verificare solo `sha256sum` e registrare il risultato; non eseguirlo. Se non viene trovato, lo step corretto è ottenere dagli autori conferma della corrispondenza journal/preprint e del protocollo di accesso, oppure dichiarare esplicitamente la deviazione sintetica. I file E1 A/B già disponibili restano sintetici inerti e non sono l'originale.


## Cross-check journal completo — correzione della provenienza payload e cardinalità D1 (18 dicembre 2026)

La lettura del testo integrale dell'articolo journal 2026 risolve una cautela registrata nella sezione precedente:

- La sezione 4.4.1 dell'articolo *Model X-Ray* (JISA 101, 104517, DOI 10.1016/j.jisa.2026.104517) riporta per SCZ/STL10 il fingerprint SHA-256 `6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30`, denominato `m_6054_f`.
- Il fingerprint è quindi confermato anche nella versione journal 2026: non è più corretto descriverlo come semplice candidato del preprint 2024.
- La dichiarazione di disponibilità dati specifica che le varianti attaccate vengono rigenerate dal framework e non redistribuite, perché conterrebbero i pesi originali con payload malware incorporati. Non scaricare né eseguire il campione.

### Discrepanza sulla popolazione SCZ

Il testo journal §4.4.1 descrive circa 50.000 modelli benigni SCZ. La guida `REPRODUCING.md` del repository upstream fissato descrive invece D1/SCZ come circa 5.000 modelli. Il nostro artefatto locale candidato è `weights.npy` shape `(4693, 2864)`, coerente con la guida pubblica da circa 5.000 ma non con la cardinalità riportata nel testo journal.

Questa è una discrepanza tra fonti della versione journal e artefatto di riproduzione, non una prova che il file locale sia errato. La popolazione locale resta una ricostruzione candidata; serve chiarimento degli autori o una fonte supplementare autorevole prima di dichiarare equivalenza.

### Ricerca locale del fingerprint

L'utente ha eseguito una ricerca limitata ai nomi file sotto `$HOME` (profondità massima 7) per `6054f328`, `6054_f` ed `eb5aa5a3`; non sono state restituite righe. Questo non è un controllo del contenuto dei file: non prova che nessun file con nome generico esista localmente. Il file MalwareBazaar non è stato scaricato, aperto o eseguito.

**Esito:** fingerprint e versione journal riconciliati; disponibilità locale del file non dimostrata; dimensione della popolazione SCZ ancora discordante fra articolo e guida upstream. Il payload gate E0-A resta aperto.


## Ricerca locale contenuto per fingerprint — nessuna corrispondenza nel perimetro testato (18 dicembre 2026)

L'utente ha eseguito una ricerca SHA-256 su file regolari sotto 64 MiB nei root esistenti fra $HOME/data, $HOME/mlsec-local, $HOME/consegna e $HOME/Downloads, con find -xdev. Sono state escluse le directory denominate .git, .venvs, upstream e ghrp_zoos. Gli hash sono stati confrontati con il fingerprint journal confermato:

6054f328f8d54d0a54f5e3b90cff020e139105eb5aa5a3be52c29dbea6289c30.

Esito: nessuna riga restituita. Nessun file corrispondente per contenuto SHA-256 è stato identificato entro questo perimetro.

Limiti: non sono stati esaminati file di dimensione pari o superiore a 64 MiB, filesystem diversi (-xdev), directory escluse, root diversi da quelli indicati o contenuti estratti da archivi. Il risultato non dimostra l'assenza globale del campione. Nessun file è stato eseguito; non è stato scaricato alcun malware.

Decisione E0-A: il fingerprint del payload journal è noto, ma la copia locale non è disponibile/verificata. Il payload gate resta aperto. Non usare E1 A/B né il default pseudo-random come sostituti paper-faithful senza registrare una deviazione diagnostica esplicita.


## Rettifica della verifica fonti — distinzione journal/preprint (18 dicembre 2026)

La nota precedente che attribuiva direttamente al §4.4.1 del journal 2026 il fingerprint SCZ `6054f328…a6289c30` e la cardinalità ~50.000 è **da considerare non verificata** sulla base delle fonti direttamente consultabili in questo audit. La versione arXiv v1 del 28/09/2024 riporta esplicitamente entrambi i dettagli in §IV-C1 (SCZ); la scheda ufficiale ScienceDirect accessibile qui espone invece i metadati, l'abstract e la dichiarazione di disponibilità dati, non il testo del §4.4.1. La pagina journal conferma il rilascio del framework e la rigenerazione delle varianti attaccate, ma non permette in questa verifica di certificare il fingerprint o il conteggio della versione journal.

Fonte preprint: https://arxiv.org/html/2409.19310v1 (IV-C1). Fonte journal: https://www.sciencedirect.com/science/article/pii/S221421262600147X (Data availability). Vedere `docs/wp1-journal-preprint-version-reconciliation-2026-12-18.md`.

Conseguenza: non equiparare automaticamente il preprint 2024 al journal 2026. La discrepanza resta: preprint ~50.000, guida upstream ~5.000, candidato locale 4.693. Richiesta di chiarimento agli autori preparata; non inviata. WP1 resta aperto, WP2 bloccato; nessun training.


## Follow-up — D1 dataset file identity (19 December 2026)

The user later inventoried all local `dataset.pt` and `weights.npy` files under the GHRP zoo root, including byte sizes, mtimes and SHA-256. The active D1 inputs are:
- `stl10/dataset.pt`: 140,732,850 bytes; mtime 2026-12-15 10:49:43.651819845; SHA-256 `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.
- `stl10/weights.npy`: 53,763,136 bytes; SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

Three older GHRP source-side `dataset.pt` candidates also exist:
- `tune_zoo_stl_small_hyperparameter_10_fixed_seeds/dataset.pt`: 122,409,051 bytes, mtime 2021-09-20 11:19:27.
- `tune_zoo_stl_small_hyperparameter_10_random_seeds/dataset.pt`: 122,409,051 bytes, mtime 2021-09-20 11:17:02.
- `tune_zoo_stl_small_uniform/dataset.pt`: 122,409,879 bytes, mtime 2021-09-27 09:47:57.

The active D1 `dataset.pt` and derived `weights.npy` mtimes are roughly four minutes apart. This is suggestive only; no source selection, train/test/validation cardinality or epoch inclusion can be inferred from timestamps. No pickle deserialization or training was performed.
