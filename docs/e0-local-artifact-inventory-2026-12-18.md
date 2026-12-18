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
