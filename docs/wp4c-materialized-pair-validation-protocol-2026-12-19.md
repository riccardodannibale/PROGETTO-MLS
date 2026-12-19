# WP4C — validazione delle varianti materializzate benign/stego

Data: 19 dicembre 2026  
Stato: **COMPLETATO — PASS su 288/288 varianti, zero errori**

## Prerequisiti

- WP2 operator gate: 300/300 controlli PASS.
- WP4A canonicalizer: 4.693/4.693 host e 23.465/23.465 permutazioni PASS, zero firme duplicate.
- WP4B manifest: 187.720 coppie/375.440 varianti ricostruibili, codec rank/unrank e payload encode/decode auto-test superati.

WP4C controlla che la codifica rank-space sia effettivamente recuperabile dai checkpoint trasformati e che le varianti non cambino la funzione.

## Campione predefinito

Si seleziona un host per ogni strato `GHRP split × source root × dropout`: 3 split × 2 root × 2 dropout = 12 host. La scelta è il path lessicograficamente primo per ciascuno strato, come campionamento deterministico e non come campione casuale.

Per ogni host, capacità 16/32/64/90 bit e repliche 0, 4, 9, si materializzano in memoria una variante benign e una stego: 12 × 4 × 3 × 2 = 288 varianti (144 coppie). Nessun checkpoint modificato viene scritto su disco.

## Procedura per ciascuna variante

1. Caricare il checkpoint host e ricavare il rappresentante canonico tramite la firma WP3/WP4A.
2. Leggere il rango benign/stego dal manifest, convertirlo in quattro permutazioni mediante Lehmer/mixed-radix e applicarlo al rappresentante canonico.
3. Dal solo state_dict trasformato, eseguire il canonicalizer: esso restituisce l'inversa della permutazione applicata. Invertire tale ordine e ricalcolare il group rank.
4. Confrontare il rango recuperato con quello del manifest; per stego, decodificare il payload e confrontare l'intero b-bit esatto. Per benign, controllare che l'appartenenza al supporto stego coincida con il metadata del manifest.
5. Verificare che ricondurre la variante al canonical form riproduca lo state_dict canonico byte-per-byte, senza tie.
6. Verificare logits `allclose` (ATOL=1e-5, RTOL=1e-4), classi argmax identiche, schema dei tensori invariato e multiset globale dei bit-pattern float32 invariato.

Il modello di controllo usa la CNN compatibile con le attivazioni GHRP, CPU FP32, `eval()` e input sintetici deterministici per host. Il risultato è una verifica funzionale di operatori e codec, non una valutazione di accuracy su STL10.

## Baseline permutation-invariant

Il multiset globale dei valori float32 (hash esatto dei bit-pattern ordinati) deve essere identico per host, benign e stego. Ne consegue per costruzione che qualunque classificatore le cui feature dipendano esclusivamente da tale multiset non può distinguere le due classi: riceve esattamente lo stesso input per entrambi i membri di ogni coppia host.

Non si addestra un detector in WP4C. La baseline è un'invarianza esatta, non una stima empirica con un modello appreso.

## Artefatti

Input WP4B:

- `$HOME/mlsec-local/runs/wp4b_pair_manifest_20261219/wp4b_hosts.csv` SHA256 `545a3a159c11ac8cff3860746615ab6f9a5c6c12460d347794b35d597642902c`;
- `$HOME/mlsec-local/runs/wp4b_pair_manifest_20261219/wp4b_matched_pairs.csv` SHA256 `8e9566ea1d0532d96126ced594259947d95d5a866c5c93d04feb87bf968dcfdf`.

Output predefinito:

`$HOME/mlsec-local/runs/wp4c_materialized_validation_20261219/`

- `wp4c_variant_validation.csv`: una riga per variante validata;
- `manifest.json`: conteggi, check, hash e scope.

Lo script verifica gli hash degli input WP4B prima di eseguire, così non si rischia di validare un manifest diverso da quello registrato.

## Esecuzione WSL

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    export OMP_NUM_THREADS=2
    export MKL_NUM_THREADS=2
    export OPENBLAS_NUM_THREADS=2
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" -m py_compile scripts/diagnostics/validate_d1_wp4c_materialized_pairs.py || exit 1
    PYTHONPATH="$GHRP_SRC${PYTHONPATH:+:$PYTHONPATH}" \
    "$PY" scripts/diagnostics/validate_d1_wp4c_materialized_pairs.py

Il run predefinito valida 288 varianti. Per un run su un altro sottoinsieme specificare `--replicates`; usare un nuovo `--out-dir` perché le directory di output esistenti non vengono sovrascritte.

## Gate e limiti

PASS richiede che tutti i 288 casi passino rango, decoding/support, canonical round-trip byte-exact, schema, multiset, logits e classi. Un PASS sblocca il successivo gate di audit sul manifest più ampio e la definizione del benchmark per WP5; non dimostra ancora una prestazione di un detector appreso.

Il campione è 12 host e non copre tutti i 4.693 host o tutte le 375.440 varianti. Input sintetici e attivazioni GHRP del campione; D1 rimane una ricostruzione candidata non author-confirmed.
## Risultati dell'esecuzione — 19 dicembre 2026

Esito console `WP4C_VARIANT_VALIDATION=PASS`: 12 host, 144 coppie, 288 varianti; rank recovery 288/288; payload decode/support 288/288; canonical round-trip 288/288; schema e bitpattern multiset 288/288; logits e classi 288/288; failures=0, rank_collisions=0.

CSV varianti SHA256: `863e1e2e9dbb313e2e5084922dc773f3d9e5941eccb7b3adec2b13759175ef18`. Output: `$HOME/mlsec-local/runs/wp4c_materialized_validation_20261219/`.

WP4C è completato per il campione predefinito. Il risultato non si estende automaticamente a tutti i 375.440 casi, non è una misura di performance detector e usa input sintetici CPU FP32 eval. Nessun checkpoint permutato è stato scritto.