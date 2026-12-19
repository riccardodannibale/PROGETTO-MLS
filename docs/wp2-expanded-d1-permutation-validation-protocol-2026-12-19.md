# WP2 — protocollo di validazione estesa delle permutazioni D1 CNN

Data: 19 dicembre 2026  
Stato: **ESEGUITO — PASS 300/300, zero training**

## Domanda

Le trasformazioni hidden-unit implementate per la CNN small GHRP preservano funzione e invarianti esatti su host diversi dai quattro rappresentanti iniziali?

## Disegno

- Coorte: stl10/dataset.pt candidato locale.
- Host: 12 checkpoint distinti, uno per ciascuna combinazione di due root (hyp_fix, hyp_rand), tre split GHRP (trainset, valset, testset) e due livelli path-dropout (0, 0.5).
- Seed: cinque permutazioni indipendenti e deterministiche per host.
- Trasformazioni per seed: conv1_only, conv2_only, conv3_only, fc1_only, all_hidden.
- Totale previsto: 12 × 5 × 5 = **300 verifiche**.
- Modello: CNN compatibile con le chiavi salvate nello state_dict D1, eval mode, CPU, FP32.
- Input: batch sintetico deterministico (8,3,28,28), SHA-256 nel manifest.
- Nessun training, nessun accesso ai checkpoint raw, nessun download, nessuna scrittura di checkpoint trasformati.

La selezione dei 12 host è deterministica: per ogni root e split, viene scelto il primo path ordinato per dropout=0 e il primo per dropout=0.5. Questo garantisce copertura dei sei gruppi root/split e dei due strati dropout, ma non costituisce un campionamento casuale della popolazione.

## Gate per ogni trasformazione

Devono passare tutti:
1. logits originali/permutati allclose con ATOL 1e-5 e RTOL 1e-4;
2. classi argmax identiche;
3. schema delle chiavi, shape, dtype e numero elementi invariato;
4. hash del multiset globale dei bit-pattern float32 identico;
5. applicazione delle permutazioni inverse con ricostruzione byte-per-byte dello state_dict.

Gate complessivo: 300/300 PASS, zero failure. Se una verifica fallisce, non procedere a WP4 prima di aver identificato il layer/caso e corretto o escluso l'operatore.

## Esecuzione WSL

Eseguire:

    cd "$HOME/PROGETTO-MLS" || exit 1
    git pull --ff-only
    PY="$HOME/mlsec-local/venvs/modelxray/bin/python"
    GHRP_SRC="$HOME/upstream/ModelXRay-a880e33/external_code/ghrp/src/ghrp"
    PYTHONPATH="$GHRP_SRC:$PYTHONPATH" "$PY" scripts/diagnostics/validate_d1_function_preserving_permutations_expanded.py

Output predefinito:
$HOME/mlsec-local/runs/d1_permutation_expanded_validation_20261219/

Lo script rifiuta di sovrascrivere una directory esistente. Per un'esecuzione separata, specificare --out-dir con un nuovo percorso.

## Limiti

Il test valida soltanto la geometria parametrica della CNN small D1 osservata. Non certifica la funzione dei 4.693 host individualmente, tutte le permutazioni possibili, input reali STL10, training mode, MLP o ResNet. Non misura alcuna rilevabilità steganografica.

## Esito esecuzione (19 dicembre 2026)

PASS: `hosts=12; checks=300; expected=300; failures=0`. Tutte le 300 trasformazioni hanno passato logits allclose, classi identiche, schema invariato, multiset globale bitwise invariato e inverse round-trip byte-exact. Errore assoluto massimo riportato `2.3841858e-06`. SHA-256 CSV `990d9876f71f535de12c3d9018aa33cd6a1ac31b485d412d2c5f7f845ef49fb9`.

Il campione era deterministico (primo path ordinato per root × split × dropout), non casuale; le attivazioni osservate sono tanh, ReLU e GELU. Interpretazione limitata alla coorte CNN candidata e ai 12 host scelti. Report: `reports/d1-expanded-function-preserving-validation-results-2026-12-19.md`.
