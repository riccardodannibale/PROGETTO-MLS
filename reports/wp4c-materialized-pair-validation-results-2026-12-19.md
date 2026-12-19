# WP4C — risultati della validazione delle varianti materializzate

Data esecuzione: 19 dicembre 2026  
Stato: **PASS — 288/288 varianti verificate, zero errori**

## Risultato

L'utente ha eseguito `scripts/diagnostics/validate_d1_wp4c_materialized_pairs.py` dopo il pull del commit `4350f52`. La compilazione Python e l'audit sono terminati senza errori visibili.

| Verifica | Esito |
|---|---:|
| Host stratificati | 12 |
| Coppie appaiate | 144 |
| Varianti materializzate in memoria | 288 |
| Recupero esatto del rango dal checkpoint | 288/288 |
| Decodifica payload stego / supporto benigno | 288/288 |
| Canonical round-trip byte-exact | 288/288 |
| Hash del rappresentante canonico | 288/288 |
| Schema dei tensori invariato | 288/288 |
| Multiset globale dei bit-pattern float32 invariato | 288/288 |
| Logits allclose | 288/288 |
| Classi argmax identiche | 288/288 |
| Errori | **0** |
| Collisioni esatte di rango benign/stego nella coppia | 0 |

Il campione contiene un host deterministico per ogni combinazione split GHRP × source root × dropout, tre repliche del manifest (0, 4 e 9), quattro capacità (16/32/64/90 bit) e entrambe le classi. Sono stati coperti gli split train/validation/test, le due root e i valori di attivazione osservati tanh, ReLU e GELU.

## Perché il decoding è una verifica importante

Per ciascuna variante lo script ha applicato in memoria la permutazione al rappresentante canonico, poi ha ricavato la permutazione effettiva dai tensori del checkpoint trasformato attraverso il canonicalizer. Il group rank è stato ricostruito senza prendere il rango dal manifest. Per gli esempi stego il payload intero recuperato coincide con quello previsto; per i benigni l'appartenenza al supporto stego coincide con il metadata registrato.

## Preservazione della funzione e baseline invariant

Per tutte le 288 varianti sono rimasti invariati lo schema dei tensori e il multiset globale esatto dei bit-pattern float32. I logits sono risultati `allclose` con ATOL=1e-5 e RTOL=1e-4; le classi argmax sono identiche. Il log condiviso non riporta il massimo errore assoluto di logits, quindi tale valore non viene inventato.

Poiché lo stesso multiset globale di bit-pattern è identico per benigno e stego, qualunque classificatore che usi esclusivamente questo multiset riceve lo stesso input nei due casi per ogni host. Questa baseline è indistinguibile per costruzione; non è stato addestrato un classificatore artificiale per confermarlo.

## Perimetro e artefatti

- Coorte: D1 GHRP STL10 candidata, internamente coerente ma non author-confirmed.
- Host: 12, uno per `split × root × dropout`; selezione deterministica del primo path lessicografico in ciascuno strato.
- Repliche: 0, 4, 9; capacità: 16, 32, 64, 90 bit.
- Input: sintetici deterministici per host, CPU FP32, `eval()`.
- CSV varianti SHA-256: `863e1e2e9dbb313e2e5084922dc773f3d9e5941eccb7b3adec2b13759175ef18`.
- Output locale: `$HOME/mlsec-local/runs/wp4c_materialized_validation_20261219/`.
- Manifest locale: `manifest.json`.
- CSV locale: `wp4c_variant_validation.csv`.

Il test è un campione tecnico (288 varianti), non una verifica di tutte le 375.440 varianti e non una valutazione di detection su dati STL10 reali. Nessun checkpoint modificato è stato scritto su disco e nessun detector è stato addestrato.

## Decisione

WP4C è completato con PASS. È ora possibile definire ed eseguire WP5: baseline oracle con supporto pubblico, baseline permutation-invariant, detector position-sensitive e trasferimento da un canale value-changing. Gli split restano host-disjoint; tutte le varianti di uno stesso host devono restare nello stesso split. Il regime benigno resta il null sintetico uniforme del gruppo function-preserving, non una distribuzione empirica di riordinamenti naturali.