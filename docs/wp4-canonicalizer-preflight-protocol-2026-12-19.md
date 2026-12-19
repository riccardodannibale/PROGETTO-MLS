# WP4A — preflight del canonicalizer pubblico e del gruppo di permutazioni

Data: 19 dicembre 2026  
Stato: **COMPLETATO — PASS su 4.693 host e 23.465 permutazioni**

## Scopo del gate

Prima di generare coppie benign-vs-stego, dobbiamo dimostrare che una rappresentazione canonica del checkpoint sia ricavabile in modo deterministico e indipendente dall'ordinamento corrente dei neuroni. Un canonicalizer che usa l'indice nativo come spareggio o che restituisce rappresentanti diversi dopo una permutazione renderebbe ambiguo il rango del payload.

WP4A verifica il canonicalizer sull'intera coorte D1 candidata. Non genera ancora varianti stego/benigne e non addestra detector.

## Canonicalizer pubblico predefinito

Si riutilizza esattamente la firma content-only pre-registrata in WP3 per ogni neurone: valori dei pesi entranti ordinati, valori dei pesi uscenti del consumer ordinati, bias. Per ogni layer, i neuroni sono ordinati lessicograficamente in base alla firma. Non si usano indice originale, path o ID host come spareggio.

Se due neuroni hanno firma identica, l'ordinamento canonico non è univoco con questa definizione: il checkpoint viene marcato come non canonizzabile. Non si applica uno spareggio arbitrario. Se esistono collisioni, si valuta un'estensione invariante della firma prima di procedere; non si genera il benchmark con mapping ambiguo.

Il canonicalizer produce un ordine q che, applicato allo state_dict corrente con l'operatore WP2, riporta tutte le unità in ordine canonico. Deve soddisfare:

- unicità delle firme per ogni layer e host;
- canonicalizzazione dell'host nativo e round-trip byte-exact;
- canonicalizzazione del rappresentante canonico uguale all'identità;
- per cinque permutazioni casuali indipendenti per host, recupero dell'inversa esatta della permutazione e identità byte-exact del rappresentante canonico;
- multiset dei bit-pattern float32 e schema dei tensori invariati.

Il gate copre tutti i 4.693 host e 5 permutazioni per host (23.465 controlli attesi). I tre split GHRP restano host-disjoint. Nessun checkpoint viene scritto.

## Spazio delle permutazioni e capacità teorica

Per la CNN D1 si considera il prodotto dei gruppi simmetrici dei quattro layer nascosti:

\[G=S_8\times S_6\times S_4\times S_{20}\]

\[N=|G|=8!\,6!\,4!\,20!=1\,695\,074\,842\,996\,107\,116\,544\,000\,000\]

\[\log_2 N=90.4534075363\]

Il massimo payload intero è quindi 90 bit. I carichi iniziali proposti per WP4B sono 16, 32, 64 e 90 bit. Per M=2^b il rapporto di supporto è q=M/N:

| b | q = 2^b/N |
|---:|---:|
| 16 | 3,86626 × 10⁻²³ |
| 32 | 2,53379 × 10⁻¹⁸ |
| 64 | 1,08826 × 10⁻⁸ |
| 90 | 0,7303159 |

Con canonicalizer pubblico e rango stego uniforme sul prefisso di M permutazioni, mentre il rango benigno è uniforme su N, il detector con side-information completa ha il limite ottimo:

\[\mathrm{TPR}_{\max}(\alpha)=\min(1,\alpha/q)\]

Questa è una baseline teorica/oracle, non un risultato empirico già ottenuto. Per b=16/32/64, q è molto inferiore a FPR 0,1%, mentre per b=90 il limite a FPR 1% è circa 1,3693% TPR e a FPR 0,1% circa 0,1369%.

## WP4B — schema di costruzione previsto dopo il PASS

Per ogni host si costruirà un rappresentante canonico C(h). Un rango r in [0,N) verrà convertito in quattro permutazioni mediante decomposizione mixed-radix nelle basi 8!, 6!, 4!, 20! e unranking Lehmer per ciascun layer.

- benigno: rango q uniforme in [0,N);
- stego a b bit: payload inerte uniforme p in [0,2^b), codificato come rango q=p;
- ogni host avrà una coppia benign/stego per ciascun b, generate dallo stesso rappresentante canonico;
- ogni variante eredita lo split GHRP del suo host; nessun host o sue varianti attraversa train/validation/test;
- decoder: canonicalizzare il checkpoint, ottenere q e recuperare p=q solo quando q<2^b;
- verifiche: recupero esatto del payload, funzione preservata, multiset bitwise e schema invariati.

Il rango e il payload sono metadati di audit e non vanno esposti come feature ai detector. Il dataset conserverà gli ID host, gli split, la condizione, la bit capacity, il seed e gli hash necessari alla ricostruzione.

WP4B confronterà per prima cosa il benchmark pubblico. I regimi con chiave/side-information nascosta saranno una condizione distinta: non si deve confondere il detector con chiave nota (oracle) con un detector che non conosce la mappa del rango.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    export OMP_NUM_THREADS=2
    export MKL_NUM_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" -m py_compile scripts/diagnostics/audit_d1_canonicalizer_equivariance.py || exit 1
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" scripts/diagnostics/audit_d1_canonicalizer_equivariance.py

Output predefinito: $HOME/mlsec-local/runs/wp4_canonicalizer_preflight_20261219/

Lo script rifiuta di sovrascrivere una directory esistente. Per un run diagnostico nuovo usare --out-dir con un percorso nuovo.

## Interpretazione del gate

- **PASS**: tutte le 4.693 firme host sono uniche e tutti i 23.465 controlli di equivarianza, mapping inverso, round-trip e invarianti sono superati. Si può costruire WP4B.
- **FAIL con collisioni**: non si inventa un tie-break basato sull'indice; si progetta una firma invariante più ricca e si ripete WP4A.
- **FAIL senza collisioni**: si corregge l'operatore/canonicalizer prima di generare le etichette.

Un PASS dimostra solo che il canonicalizer è una mappa stabile per la coorte candidata e per il gruppo di permutazioni definito. Non dimostra ancora steganalisi.
## Risultato dell'esecuzione — 19 dicembre 2026

PASS: hosts=4693, passed=4693, tie_hosts=0, total_ties=0; equivariance_checks=23465, expected=23465, failures=0. L'utente ha riportato output `CANONICALIZER_PREFLIGHT=PASS`. Ogni host ha superato i controlli di canonicalizzazione univoca, mapping inverso, rappresentante canonico byte-exact, multiset bit-pattern e schema.

CSV host SHA256: 364bbad598680ebb4751607ea3a50be60c7b62709f7419099af0e408882da21b. Output locale: `$HOME/mlsec-local/runs/wp4_canonicalizer_preflight_20261219/`.

WP4A è chiuso e WP4B è sbloccato. Il risultato resta limitato alla coorte candidata D1 e non dimostra rilevabilità steganografica.