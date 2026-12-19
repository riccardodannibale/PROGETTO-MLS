# Pubblicazione finale — Beyond Value-Based Neural Weight Steganalysis

Stato: **progetto sperimentale completato sul perimetro dichiarato**  
Data: 19 dicembre 2026  
Branch: main

## Relazione

La relazione scientifica completa è disponibile in [final-report.md](final-report.md). È il sorgente canonico della consegna e contiene:

- abstract, motivazione e domanda di ricerca;
- modello formale del canale permutation-only e gruppo di simmetria;
- dimostrazione del limite di support membership;
- coorte, protocolli, controlli anti-leakage e risultati WP2–WP5;
- discussione, limitazioni, conclusioni e bibliografia.

## Evidenze sperimentali

- [WP2 — validazione function-preserving (300/300)](../reports/d1-expanded-function-preserving-validation-results-2026-12-19.md)
- [WP3 — predicibilità contenuto-posizione](../reports/wp3-h1-native-order-content-prediction-results-2026-12-19.md)
- [WP4A — canonicalizer](../reports/wp4a-canonicalizer-equivalence-results-2026-12-19.md)
- [WP4B — manifest benign/stego](../reports/wp4b-paired-permutation-manifest-results-2026-12-19.md)
- [WP4C — validazione varianti materializzate](../reports/wp4c-materialized-pair-validation-results-2026-12-19.md)
- [WP5A — oracle e baseline invariant](../reports/wp5a-oracle-and-invariant-baseline-results-2026-12-19.md)
- [WP5B — detector position-sensitive](../reports/wp5b-position-sensitive-detector-results-2026-12-19.md)
- [WP5C — transfer few-shot](../reports/wp5c-fsl-to-permutation-transfer-results-2026-12-19.md)

## Stato e perimetro

WP0 e WP2–WP6 sono completati. WP1 (replica Model X-Ray) è chiuso con limitazioni: il progetto **non** dichiara una replica paper-faithful. La coorte D1 è una ricostruzione candidata non author-confirmed; i benigni del benchmark sono permutazioni sintetiche uniformi function-preserving, non riordinamenti campionati da pipeline reali. I risultati si riferiscono alla CNN small GHRP STL10 e non vengono generalizzati automaticamente ad altre architetture.

Per lo stato dettagliato e le decisioni di scope, consultare:
- [Stato progetto](../docs/project-progress-2026-12-18.md)
- [Revisione dello scope e chiusura](../docs/scope-revision-original-research-2026-12-19.md)

## Riproducibilità

Gli script, i protocolli, i report per work package e gli hash degli artefatti sono mantenuti nel repository. Il riferimento upstream Model X-Ray è fissato al commit a880e332f556fc71faf8d3753931005d5d019339 e non viene modificato.

La chiusura tecnica documentata qui non equivale a valutazione o accettazione formale da parte del docente.
