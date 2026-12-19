# D1 candidate population reconstruction audit

Date: 2026-12-19  
Pinned Model X-Ray commit: `a880e332f556fc71faf8d3753931005d5d019339`  
GHRP source commit recorded by the local audit: `efccaf3fc2e15dc55788f132d2341861be13312e`

## Finding

The local D1 artifact is now explained by a documented, internally consistent candidate reconstruction:

- Candidate roots, in order: `hyp_fix` then `hyp_rand`; each contains 2,560 trial directories (5,120 total).
- The `uniform` root is not part of this candidate.
- The global split is performed on trial directories before checkpoint filtering. Enumeration uses child directories returned by `Path.iterdir()` without sorting; the combined path list is shuffled with Python `random.Random(42).shuffle`.
- Split arithmetic is train `int(0.70*N)`, validation `int(0.15*N)`, and test as the remainder: 3,584 / 768 / 768 trial directories.
- The split contains no basename collisions. By root, train is 1,782 hyp_fix + 1,802 hyp_rand; validation is 378 + 390; test is 400 + 368.
- After retaining epoch-50 checkpoints, the counts are 3,286 train, 704 validation, and 703 test, for 4,693 checkpoints total. The retained path order is reported to match the global split manifest.
- The local D1 `dataset.pt` is 140,732,850 bytes, SHA-256 `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`. Its compiled `weights.npy` is 53,763,136 bytes, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.

## Audit identities

The local `dataset.manifest.json` identifies itself as `journal_era_d1_candidate_ghrp_dataset` and explicitly sets status `candidate_reconstruction_not_author_confirmed_exact`.

The local global split audit JSON has SHA-256 `09379a8e07eafb665b34b12d2496d475889249df77735a4c96e5616d37884c07`. Its key path-order fingerprints are:

- hyp_fix enumeration: `7664f85443549560a974f82dc2a9300a3aedb1ce82961a80ff962de1ca2ea983`
- hyp_rand enumeration: `27010cbcbe796ea5e001dbbb778d9da6e537dc7e59015a6c1888c54bb78cb371`
- combined enumerated order: `aca26b6a6443d004adf5bd4d61b1c24b3a04ddf40b052c36443445bd0e92a8c5`
- shuffled order: `847238b91116d633eadbcc66dff74bb4ee251fb15719a6adbe3416ef9634c5af`

Split trial-path hashes:
- train: `b1ddc71e37ecac489eed2ad90ea0af0428a5d771944296473415c21445fbae43`
- validation: `8f9a970d281be7421d971586c6797184f31550510a237f0ef3b72951a879dea9`
- test: `06a3e957800b76508b1349b9db74d063acd69566e53ed02942f93082ef470b05`

## Limitations and interpretation

This closes the local reconstruction audit, not the question of exact author provenance. The pinned public Model X-Ray repository does not contain the original builder for `stl10/dataset.pt`; the root/epoch choice remains a best-supported reconstruction, not author-confirmed.

The path enumeration is filesystem-dependent because `Path.iterdir()` is not sorted. The recorded hashes freeze the observed local ordering, but a fresh extraction or different filesystem can enumerate the same directory set differently and therefore produce a different seed-42 split. For exact local replay, retain the split manifest/path order; do not assume seed 42 alone is sufficient to recreate it on another machine.

The local split audit records directory paths and split arithmetic; it does not inspect checkpoint tensor contents or independently establish author-side split membership. No malware payload was downloaded or executed, no checkpoint payload was deserialized during this read-only audit, and no detector training was performed.

## WP1 consequence

D1 population provenance is substantially narrowed and internally documented. This does **not** resolve the E0-A discrepancy: the prior 690-run used the upstream pseudo-random payload branch because `MODELXRAY_PAYLOAD_FILE` was unset, while the historical cache's exact payload/population equivalence is not established. E0-A remains NOT PASSED; WP1 remains OPEN; WP2 remains BLOCKED.
