# WP5A — oracle di supporto pubblico e baseline permutation-invariant

Data: 19 dicembre 2026  
Stato: **PRONTO PER ESECUZIONE — nessun detector appreso**

## Prerequisiti

- WP3/H1: segnale contenuto-posizione positivo su 8/8 test, split host-held-out.
- WP4A: canonicalizer univoco su 4.693 host e 23.465 permutazioni.
- WP4B: manifest 187.720 coppie/375.440 varianti ricostruibili, hash dei CSV fissati.
- WP4C: rank recovery, payload decoding, funzione e invarianti verificati su 288/288 varianti materializzate.

WP5A separa due riferimenti che non vanno confusi con un detector addestrato.

## A. Oracle con canonicalizer e codec pubblici

Per ciascuna capacità `b`, il decoder calcola dal rango canonico `r`:

\[p=A^{-1}(r-C)\bmod N\]

e dichiara stego se `p<2^b`. Il codec affine è noto e pubblico, come la procedura di canonicalizzazione. Il rango è ricavabile dal checkpoint: WP4C ha verificato il decoding da tensori materializzati sul campione. WP5A usa l'intero manifest per quantificare il riferimento su train/validation/test, senza salvare checkpoint.

Assunzioni:

- benign: rango uniforme su `N=8!6!4!20!`;
- stego: rango uniforme sul supporto affine di cardinalità `M=2^b`;
- priorità di classe bilanciate e campionamento per coppie host-matched;
- tutte le varianti di uno stesso host rimangono nel rispettivo split GHRP.

Il rapporto è `q=2^b/N`. Il limite ottimo con randomizzazione sulle soglie è:

\[\mathrm{TPR}_{\max}(\alpha)=\min(1,\alpha/q).\]

Lo script riporta support-TPR/FPR empirici nel manifest, AUROC e AUPRC della score binaria di supporto, bootstrap cluster per host del benign FPR e il limite oracle a FPR 1% e 0,1%. Per capacità con q molto piccolo, un campione finito con zero falsi positivi non dimostra l'FPR teorico: la risoluzione empirica è limitata e deve essere riportata insieme a q.

## B. Baseline permutation-invariant

Il multiset globale dei bit-pattern float32 non cambia sotto nessuna permutazione del gruppo. WP4C ne ha verificato l'hash esatto per tutte le 288 varianti del suo campione. Un classificatore basato soltanto su questo multiset riceve dunque lo stesso input nei due membri di ogni coppia appaiata. Sul dataset bilanciato per host, tale baseline ha AUROC=0,5 e AUPRC=0,5; un operating point a FPR `α` si ottiene soltanto randomizzando i pareggi e ha TPR attesa `α`.

Non si addestra un modello costante: questa proprietà segue dall'invariante esatto e dal disegno appaiato.

## C. Split e report

Si usano tutti i 187.720 pair record del manifest, separatamente per split GHRP e capacità:

| Split | Host | Coppie per capacità |
|---|---:|---:|
| trainset | 3.286 | 32.860 |
| valset | 704 | 7.040 |
| testset | 703 | 7.030 |

Output: `wp5a_oracle_baseline_metrics.csv` e `manifest.json` sotto `$HOME/mlsec-local/runs/wp5a_oracle_baselines_20261219/`. Lo script verifica gli hash esatti dei CSV WP4B, l'unicità dei pair ID, la coerenza degli host/split, il payload stego e il flag di supporto benign.

Il manifest contiene payload/ranghi solo per la valutazione oracle. Questi campi non saranno mai usati come feature dai detector learned in WP5B/WP5C.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    "$PY" -m py_compile scripts/diagnostics/evaluate_d1_wp5a_oracle_baselines.py || exit 1
    "$PY" scripts/diagnostics/evaluate_d1_wp5a_oracle_baselines.py

Il controllo WP5A non carica i checkpoint, non materializza varianti, non scrive pesi e non addestra detector. Se la directory di output esiste già, lo script si ferma senza sovrascriverla.

## Interpretazione

L'oracle quantifica quanto offre la side-information pubblica esatta. La baseline invariant mostra cosa non può fare un detector che ignora completamente le coordinate. La differenza tra questi due estremi definisce il problema per i detector learned position-sensitive: possono imparare un segnale utile dalle coordinate grezze senza ricevere direttamente rank/payload, oppure il transfer da embedding value-changing può fallire.

Il baseline benign resta il null sintetico uniforme sul gruppo delle permutazioni function-preserving. Non è un campione di riordinamenti naturali osservati in pipeline reali.