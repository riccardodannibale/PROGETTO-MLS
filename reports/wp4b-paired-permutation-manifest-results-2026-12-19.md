# WP4B — risultati del manifest appaiato benign/stego

Data esecuzione: 19 dicembre 2026  
Stato: **MANIFEST_READY — tutte le verifiche di codec e conteggio superate**

## Risultato

L'utente ha eseguito lo script `scripts/diagnostics/build_d1_paired_permutation_manifest.py` sulla coorte D1 candidata dopo il pull del commit `e306916`. Il comando `py_compile` e il generatore sono terminati senza errori visibili nel log.

| Verifica | Risultato |
|---|---:|
| Host canonici | 4.693 |
| Gruppi canonici unici | 4.693 |
| Coppie benign/stego | 187.720 |
| Varianti ricostruibili | 375.440 |
| Self-test rank/unrank gruppo | 1.003 |
| Self-test codifica/decodifica payload | 1.011 |

Conteggi per split:

| Split GHRP | Host | Coppie | Varianti |
|---|---:|---:|---:|
| trainset | 3.286 | 131.440 | 262.880 |
| valset | 704 | 28.160 | 56.320 |
| testset | 703 | 28.120 | 56.240 |
| Totale | 4.693 | 187.720 | 375.440 |

Ogni capacità (16, 32, 64, 90 bit) contiene 46.930 coppie. I conteggi per split corrispondono alla partizione GHRP dell'host; le varianti non sono state divise tra split differenti.

## Controllo della regione di supporto

Il codec stego è la mappa affine pubblica `r=(A*p+C) mod N`, con `A=1.000.000.007`, `C=618.969.518.006.751.506.611.383.279`, `gcd(A,N)=1`. Il gruppo ha ordine `N=1.695.074.842.996.107.116.544.000.000` e `log2(N)=90,453407536344`; la capacità binaria intera massima è 90 bit.

| Payload b | q=2^b/N | Benigni osservati nella regione stego |
|---:|---:|---:|
| 16 | 3,866259963 × 10⁻²³ | 0 / 46.930 |
| 32 | 2,533792129 × 10⁻¹⁸ | 0 / 46.930 |
| 64 | 1,088255433 × 10⁻⁸ | 0 / 46.930 |
| 90 | 0,730315859 | 34.435 / 46.930 (73,375%) |

Il conteggio per 90 bit è coerente con il supporto teorico: sotto campionamento benigno uniforme ci si attende circa 34.274 ranghi su 46.930 nella regione stego (valore atteso, non una quota imposta). Per 16/32/64 bit le probabilità attese sono talmente piccole che zero occorrenze nel campione è il risultato atteso.

## Limite oracle nel regime di side-information pubblica

Con ranghi benigni uniformi su `N` elementi e ranghi stego uniformi su un supporto pubblico di cardinalità `M=2^b`, `q=M/N`. Il limite ottimo è `TPR_max(alpha)=min(1,alpha/q)`.

| b | TPR max a FPR 1% | TPR max a FPR 0,1% |
|---:|---:|---:|
| 16 | 100% | 100% |
| 32 | 100% | 100% |
| 64 | 100% | 100% |
| 90 | 1,3693% | 0,1369% |

Questi sono limiti analitici per un detector che conosce canonicalizer e codec pubblici, non metriche empiriche di un detector appreso.

## Artefatti locali

- Directory: `$HOME/mlsec-local/runs/wp4b_pair_manifest_20261219/`
- `wp4b_hosts.csv` SHA-256: `545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c`
- `wp4b_matched_pairs.csv` SHA-256: `8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf`
- Manifest: `manifest.json`
- Codec auto-test: 1.003 rank/unrank e 1.011 encode/decode; `gcd(A,N)=1`.

I CSV e il manifest restano nella macchina locale dell'utente; il repository conserva questo report, script, protocollo e hash dichiarati.

## Interpretazione e limiti

Il manifest è una specifica deterministica di ranghi e coppie, non una collezione di checkpoint materializzati. Non sono stati scritti file di pesi permutati, né payload binari, né modelli detector. Il successo attesta costruzione del piano appaiato, rank/unrank e decodifica aritmetica esatta dei payload. Non dimostra ancora che, dato uno state_dict permutato, il decoder ricostruisca lo stesso rango: questo verrà verificato in WP4C.

La coorte resta la ricostruzione candidata D1 (non author-confirmed). Il codec è volutamente pubblico; risultati in presenza di chiavi o mapping nascosti richiedono esperimenti separati.

## Decisione

WP4B è completato come generazione di manifest. Si procede a WP4C: materializzare in memoria un campione predefinito delle varianti, recuperare rango e payload dal solo checkpoint permutato, verificare preservazione della funzione, invarianti bitwise/schema e baseline permutation-invariant. WP5 resta bloccato fino al PASS di WP4C.

**Precisazione sulla baseline benigna:** nel benchmark WP4B, “benigno” indica una permutazione sintetica campionata uniformemente dal gruppo completo delle trasformazioni function-preserving, applicata allo stesso host canonico. Non rappresenta una distribuzione empirica di riordinamenti osservati durante training, pruning, esportazione o trasformazioni operative di checkpoint. La conclusione primaria va quindi formulata come confronto con permutazioni uniformi function-preserving; controlli provenienti da pipeline reali restano una possibile estensione.