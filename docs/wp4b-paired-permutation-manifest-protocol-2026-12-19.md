# WP4B — generazione del manifest appaiato benign/stego

Data: 19 dicembre 2026  
Stato: **COMPLETATO — MANIFEST_READY con 187.720 coppie e 375.440 varianti ricostruibili**

## Prerequisito

WP4A ha superato il preflight sull'intera coorte D1: 4.693/4.693 host, zero firme duplicate, 23.465/23.465 permutazioni e zero errori. Il report è `reports/wp4a-canonicalizer-equivalence-results-2026-12-19.md`.

## Obiettivo WP4B

Costruire una specifica deterministica di coppie host-matched: un rango benigno estratto uniformemente dall'intero gruppo di permutazioni e un rango stego che codifica un payload sintetico inerte. Tutte le varianti dello stesso checkpoint restano nello split GHRP originario. Per evitare copie ridondanti dei tensori, il deliverable è un manifest compatto che permette di ricostruire ogni variante esattamente; non vengono scritti checkpoint modificati.

## Gruppo e capacità

Il gruppo delle permutazioni hidden-unit della CNN D1 è:

\[G=S_8\times S_6\times S_4\times S_{20}\]

\[N=|G|=8!\,6!\,4!\,20!=1\,695\,074\,842\,996\,107\,116\,544\,000\,000\]

\[\log_2N=90.45340753634433,\qquad b_{\max}=\lfloor\log_2N\rfloor=90\]

Le capacità considerate sono 16, 32, 64 e 90 bit. Il rapporto di supporto `q=2^b/N` è:

| b | q |
|---:|---:|
| 16 | 3,866259963 × 10⁻²³ |
| 32 | 2,533792129 × 10⁻¹⁸ |
| 64 | 1,088255434 × 10⁻⁸ |
| 90 | 0,730315859 |

## Codec del rango

Ogni permutazione per layer viene classificata in ordine lessicografico tramite Lehmer code. I quattro ranghi layer vengono uniti con una codifica mixed-radix nell'ordine `conv1, conv2, conv3, fc1`, con `fc1` fattore meno significativo. La conversione è una biiezione tra il gruppo prodotto e gli interi `[0,N)`. La permutazione `p` è il vettore d'indici applicato con `index_select` al rappresentante canonico. Su un checkpoint trasformato, il canonicalizer restituisce l'ordine `p^{-1}`; per decodificare il rango applicato si inverte tale ordine e si calcola il rank del vettore `p`.

Per non concentrare i payload nelle permutazioni di un solo layer, il rango stego usa una mappa affine pubblica e invertibile:

\[r_{stego}=(A\,p+C)\bmod N\]

con `A=1.000.000.007`, `C=618.969.518.006.751.506.611.383.279` e `gcd(A,N)=1`. Il decoder calcola `p=A^{-1}(r-C) mod N` e accetta il payload solo se `p<2^b`. La restrizione della mappa affine a `[0,2^b)` è iniettiva; quindi lo stego ha esattamente `M=2^b` ranghi possibili.

La mappa è deliberatamente pubblica in WP4B: il risultato rappresenta il regime di side-information pubblica (canonicalizer e codec noti). I regimi con chiave o mapping segreto saranno condizioni distinte, non vanno confusi con questo benchmark.

## Campionamento appaiato

Default: 10 repliche per host e capacità. Per ciascuno dei 4.693 host, ciascun `b∈{16,32,64,90}` e ciascuna replica:

- benign: un rango uniforme `randrange(N)`;
- stego: un payload intero uniforme di `b` bit, generato come payload sintetico inerte, codificato con la mappa affine;
- entrambi condividono `pair_id`, host canonico, capacità e replica;
- i campioni sono indipendenti e con reinserimento: payload o ranghi possono ripetersi tra repliche; un'eventuale coincidenza esatta benign/stego è ammessa con probabilità `1/N` e non viene rimossa dal campionamento;
- il payload e i ranghi sono dati di audit e ricostruzione, mai feature dei detector.

Numeri attesi con i default:

| Split host GHRP | Host | Coppie per split (tutte le capacità) | Varianti per split |
|---|---:|---:|---:|
| trainset | 3.286 | 131.440 | 262.880 |
| valset | 704 | 28.160 | 56.320 |
| testset | 703 | 28.120 | 56.240 |
| Totale | 4.693 | 187.720 | 375.440 |

Per ciascuna capacità ci sono 46.930 coppie e 93.860 varianti, metà benign e metà stego.

## Controlli svolti dallo script

- conferma che la coorte sia esattamente quella attesa (4.693 host e split 3.286/704/703);
- ricalcolo del canonicalizer per host: firme uniche, rappresentante canonico fixed-point, round-trip nativo byte-exact, schema e multiset bit-pattern invariati;
- verifica dell'invertibilità della mappa affine;
- 1.000 self-test di rank/unrank del gruppo, oltre a round-trip per i payload di bordo e campioni casuali per capacità;
- rank/unrank di ciascun rango generato, decoding esatto del payload stego e pair ranks distinti;
- unicità degli ID host e pair ID; il campionamento statistico è con reinserimento, quindi non impone unicità ai payload o ai ranghi tra repliche;
- tutte le varianti ereditano lo split dell'host; gruppi di checkpoint canonici identici non possono attraversare split differenti;
- conteggi esatti per host, split e capacità; hash SHA-256 di entrambi i CSV.

Output:

- `wp4b_hosts.csv`: una riga per checkpoint host, con hash originale e hash del rappresentante canonico;
- `wp4b_matched_pairs.csv`: una riga per coppia, con i due ranghi e il payload audit-only;
- `manifest.json`: provenienza, parametri del codec, conteggi, hash e limiti teorici.

Il manifest non contiene tensori permutati. Gli script successivi possono materializzare in memoria una variante a partire dal checkpoint host e dal rango, senza duplicare 375.440 file modello.

## Limite teorico oracle

Con canonicalizer e codec pubblici, ranghi benigni uniformi su `N` elementi e ranghi stego uniformi su un supporto di `M=2^b` elementi, la TPR massima a FPR `α` è:

\[\mathrm{TPR}_{\max}(\alpha)=\min\!\left(1,\frac{\alpha}{q}\right),\qquad q=\frac{2^b}{N}.\]

Per `b=16/32/64`, `q` è molto inferiore a FPR 0,1%, quindi l'oracle può recuperare tutto il supporto stego a FPR minore di 0,1%. Per `b=90`, `q≈0,730316`, quindi i limiti sono TPR≤1,369% a FPR 1% e TPR≤0,1369% a FPR 0,1%. Questi sono limiti analitici del regime pubblico, non metriche empiriche di un detector appreso.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    export OMP_NUM_THREADS=2
    export MKL_NUM_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" -m py_compile scripts/diagnostics/build_d1_paired_permutation_manifest.py || exit 1
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" scripts/diagnostics/build_d1_paired_permutation_manifest.py

Output predefinito: `$HOME/mlsec-local/runs/wp4b_pair_manifest_20261219/`. Lo script non sovrascrive una directory esistente. Per cambiare il numero di repliche si può specificare `--repeats-per-host 10`; i default del protocollo sono 10 e 16/32/64/90 bit. Il campionamento è con reinserimento, senza rifiutare eventuali collisioni esatte.

## Cosa non conclude WP4B

Un manifest generato con successo non equivale ancora a un benchmark validato per detection. Il gate WP4C deve materializzare varianti rappresentative in memoria, verificare decoding da checkpoint permutato, preservazione dei logits e invarianti bitwise/schema, e misurare la baseline permutation-invariant. Solo dopo si sbloccano detector e transfer WP5.
## Risultati dell'esecuzione — 19 dicembre 2026

Esito console: `PAIR_MANIFEST=MANIFEST_READY`. Host=4.693, canonical_groups=4.693, pairs=187.720, variants=375.440. Coppie train/validation/test=131.440/28.160/28.120; 46.930 coppie per ogni capacità 16/32/64/90 bit.

Codec self-tests: 1.003 group rank/unrank, 1.011 payload encode/decode, gcd(A,N)=1. Benign ranks inside stego support: 0/46.930 per 16, 32, 64 bit; 34.435/46.930 per 90 bit.

Host CSV SHA256 `545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c`; pair CSV SHA256 `8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf`. Output locale `$HOME/mlsec-local/runs/wp4b_pair_manifest_20261219/`.

Il run non ha scritto copie dei checkpoint, payload binari o modelli detector. Il manifest certifica rango e decoder aritmetico; la decodifica da state_dict permutato e la preservazione della funzione sono demandate a WP4C.

Report: reports/wp4b-paired-permutation-manifest-results-2026-12-19.md.

**Precisazione sulla baseline benigna:** nel benchmark WP4B, “benigno” indica una permutazione sintetica campionata uniformemente dal gruppo completo delle trasformazioni function-preserving, applicata allo stesso host canonico. Non rappresenta una distribuzione empirica di riordinamenti osservati durante training, pruning, esportazione o trasformazioni operative di checkpoint. La conclusione primaria va quindi formulata come confronto con permutazioni uniformi function-preserving; controlli provenienti da pipeline reali restano una possibile estensione.