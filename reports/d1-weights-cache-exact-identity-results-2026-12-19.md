# WP1 — verifica di identità esatta tra D1 dataset.pt e weights.npy

Data: 19 dicembre 2026  
Model X-Ray upstream pinned: a880e332f556fc71faf8d3753931005d5d019339

## Comando e risultato osservati

L'utente ha eseguito scripts/diagnostics/verify_d1_weights_cache_identity.py nell'ambiente Python del progetto, con il modulo GHRP pinned disponibile tramite PYTHONPATH.

Output:
- weights.npy shape: (4693, 2864)
- dtype: float32
- SHA256: 21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b
- total records in stl10/dataset.pt under Model X-Ray extraction order: 4693
- extraction order: trainset -> testset -> valset

Exact comparisons:
- trainset: extracted (3286, 2864), float32; exact_match=True
- testset: extracted (703, 2864), float32; exact_match=True
- valset: extracted (704, 2864), float32; exact_match=True
- final: exact_full_matrix_match=True

## Conclusion

The local weights.npy is an exact element-wise and order-wise match to the vectorization of the three split objects in the local stl10/dataset.pt, concatenated in the same order used by the pinned Model X-Ray loader (trainset, testset, valset).

This closes the internal cache-consistency check. Together with the previously completed source-path and GHRP-filter audits, the local cohort can now be frozen as:

**candidate journal-era D1 reconstruction, 4,693 models × 2,864 values, internally reconciled; exact equivalence to the author-side 5,000-row file not established.**

The cache file SHA256 is recorded above. The source dataset.pt is still a locally derived artifact and is not byte-identical to the separately published per-zoo Zenodo preprocessed files.

## Gate recommendation

Separate two scientific claims:

1. Exact reproduction of the author-side 5,000-row D1 / historical Model X-Ray FSL result: **NO-GO / not certified**, because the 5,000-row author-side input has no public hash or construction manifest and the historical FSL cache lineage is not fully reconstructable from the public checkout.
2. Proceeding with the MLS project's own permutation experiments on a fixed, auditable GHRP cohort: **GO**, provided all subsequent results explicitly identify the cohort as 4,693 locally reconstructed epoch-50 checkpoints from hyp_fix + hyp_rand under the documented GHRP filters. Do not describe this as an exact Model X-Ray reproduction.

This decision avoids indefinite delay while preserving scientific traceability. WP1's exact-reproduction objective remains unresolved; the project's local input cohort is frozen and usable for the original permutation-steganography research question.

No new training was run for this identity check.
