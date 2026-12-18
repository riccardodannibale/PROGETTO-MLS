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
