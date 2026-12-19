# WP4A — risultati del preflight del canonicalizer pubblico

Data esecuzione: 19 dicembre 2026  
Stato: **PASS — canonicalizer univoco ed equivarante sull'intera coorte D1 candidata**

## Risultato

L'utente ha eseguito lo script `scripts/diagnostics/audit_d1_canonicalizer_equivariance.py` dopo il pull del commit `11351d7`. La compilazione Python è terminata senza errori visibili e l'audit ha processato l'intera coorte candidata.

| Controllo | Risultato |
|---|---:|
| Host checkpoint esaminati | 4.693 / 4.693 |
| Host con firme duplicate | 0 |
| Collisioni totali tra firme | 0 |
| Permutazioni casuali per host | 5 |
| Controlli di equivarianza attesi/completati | 23.465 / 23.465 |
| Errori | 0 |
| Host passati | 4.693 / 4.693 |

Per ogni host, il canonicalizer ha prodotto un ordine unico basato esclusivamente sulla firma content-only. Per cinque permutazioni di gruppo per host, lo script ha verificato il recupero del mapping inverso, l'identità byte-exact del rappresentante canonico, l'invarianza del multiset dei bit-pattern float32 e dello schema dei tensori. Tutti i controlli sono passati.

## Definizione e spazio di permutazione

Il canonicalizer ordina lessicograficamente per ciascuna unità la concatenazione di pesi entranti ordinati, pesi uscenti del consumer ordinati e bias; non usa indice nativo, path o ID host come spareggio. Ogni firma è risultata unica in tutti i 4.693 checkpoint.

Il gruppo considerato è `S8 × S6 × S4 × S20`, di ordine `N = 1.695.074.842.996.107.116.544.000.000`, con `log2(N) = 90,4534075363`; la capacità binaria intera massima è 90 bit.

## Provenienza

- Script: `scripts/diagnostics/audit_d1_canonicalizer_equivariance.py`
- Protocollo: `docs/wp4-canonicalizer-preflight-protocol-2026-12-19.md`
- Output locale: `$HOME/mlsec-local/runs/wp4_canonicalizer_preflight_20261219/`
- CSV host SHA-256: `364bbad598680ebb4751607ea3a50be60c7b62709f7419099af0e408882da21b`
- Manifest: `manifest.json` (generato localmente; il log condiviso non contiene il suo hash)
- Coorte: D1 GHRP STL10 candidata, internamente coerente ma non author-confirmed.

## Interpretazione e limiti

Il PASS dimostra che, per tutti gli host della coorte candidata, la definizione content-only adottata produce un canonicalizer univoco e stabile rispetto alle permutazioni hidden-unit implementate. Non dimostra rilevabilità di payload steganografici, non valida ancora il decoder di un payload applicato a varianti materializzate e non trasforma la coorte candidata in una popolazione author-confirmed.

## Decisione

WP4A è chiuso con PASS. Si sblocca WP4B: generazione di specifiche host-matched per permutazioni benigne uniformi nel gruppo completo e permutazioni stego che codificano payload inerti da 16, 32, 64 e 90 bit. I detector restano vietati finché non siano verificati decoding, funzione preservata, split host-disjoint e baseline permutation-invariant.