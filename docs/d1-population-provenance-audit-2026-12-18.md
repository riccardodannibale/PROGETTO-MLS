# D1 STL10 provenance audit — journal-era reconstruction

Data audit: 18 dicembre 2026  
Stato: **BEST-SUPPORTED CANDIDATE — assembly and cache independently validated; exact author-selected roots/epoch not confirmed**

## Decision summary

The leading D1 reconstruction for the 2026 journal-era Model X-Ray artifact is **GHRP STL10 small-CNN roots `hyp_fix + hyp_rand`, one final checkpoint at epoch 50 per retained trial**. This selection is strongly supported by the pinned reproduction guide's description of D1 as approximately 5,000 models and by the resulting candidate population size. It is not author-confirmed, because the pinned public repository does not include the original builder for `stl10/dataset.pt`, and the accessible journal article landing-page text does not state the exact STL10 sub-zoo membership or selected epoch.

The existing 690-row Exp1 FSL UB grid therefore remains valid evidence for the best-supported candidate D1 cache, but must not be described as a bit-exact or author-confirmed dataset reconstruction.

## Evidence table

| Evidence | Finding | What it establishes |
|---|---|---|
| 2026 journal article, DOI 10.1016/j.jisa.2026.104517 | Data availability states the pipeline uses GHRP zoos; the accessible landing-page text does not identify the exact STL10 roots or epoch | Supports GHRP source family, not the precise sub-zoo/epoch |
| Pinned `REPRODUCING.md` at `a880e332` | D1 = SCZ STL10 GHRP small-CNN zoo, approximately 5,000 models | Strong target-size clue |
| Pinned `download_zoos.sh` | Downloads `hyp_fix`, `hyp_rand`, and `seed` | Acquisition list only; not proof that all are used in D1 |
| Pinned `01_create_scz_stl10.py` / `compile_mz_weights` | Requires a prebuilt `$MODELXRAY_GHRP_DIR/stl10/dataset.pt`; original builder absent from pinned public repo | Blocks exact reconstruction from source alone |
| GHRP raw inventory | 2,560 hyp_fix + 2,560 hyp_rand + 1,000 seed trial directories | Defines candidate population sizes |
| Official preprocessed GHRP artifacts | Three separate `dataset.pt` sub-zoo files, each with epoch metadata | Provides raw sub-zoo states; does not decide the paper's merge |
| User-built joint-root candidate | hyp_fix + hyp_rand, epoch 50, threshold 5, global seed-42 split | Reproducible candidate reconstruction; not author confirmation |

## Candidate population comparison

The journal-era guide says approximately 5,000 D1 models. Comparing the candidate root combinations:

| Candidate roots | Raw trials | Retained epoch-50 states | Difference of retained count from 5,000 |
|---|---:|---:|---:|
| hyp_fix + hyp_rand | 5,120 | 4,693 | −6.14% |
| all three roots | 6,120 | 5,693 | +13.86% |
| seed only | 1,000 | 1,000 | −80.00% |

The two hyperparameter-varying roots together are the closest match to the guide's stated scale using either raw trials or retained epoch-50 states. This is the best available quantitative evidence for excluding the seed/uniform root from the journal-era D1 candidate.

The 2024 arXiv preprint (arXiv:2409.19310v1) describes approximately 50,000 SCZ models. It is a different publication version and does not establish that the 2026 journal D1 uses 50,000 rows, 1,000×51 seed checkpoints, or any particular combination of roots. Do not mix the preprint's approximate 50k count with the journal-era guide's approximate 5k count.

## Candidate assembly already completed

The project-owned candidate builder uses:

- Roots in order: `hyp_fix`, then `hyp_rand`.
- One selected epoch: 50.
- Weight threshold: 5.
- One global GHRP trial-path shuffle with seed 42.
- Trial-level split 70/15/15 before checkpoint filtering.

Observed and independently validated candidate:
- Train: 3,286 retained epoch-50 checkpoints from 3,584 trial paths.
- Validation: 704 from 768 trial paths.
- Test: 703 from 768 trial paths.
- Total: **4,693** rows.
- Candidate `dataset.pt` SHA256: `3f0905ad6f9bb7348bea2abe9a09fcae324e0976f99006c5ef9c8b5256f9c0b5`.
- Pinned original compiler output: `weights.npy` shape `(4693, 2864)`, dtype `float32`.
- `weights.npy` SHA256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Original compiler row order: trainset, testset, valset.

The build preserves the GHRP trial-level path split during construction and filtering. The pinned Model X-Ray compiler then concatenates trainset, testset, and valset, and the pinned Exp1 FSL runner samples individual rows from that combined array. This row-level sampling is preserved in the reference reproduction to stay faithful to the pinned code; it does not preserve the original GHRP split labels during each FSL train/test draw. The candidate contains a single epoch per retained trial path, so multi-epoch rows from the same trial are not duplicated in the candidate cache.

## Version and unit separation

- **2026 journal-era artifact:** published September 2026, Journal of Information Security and Applications 101, Article 104517, DOI 10.1016/j.jisa.2026.104517. The official landing page confirms GHRP zoos are used but does not expose exact D1 roots/epoch in the available text.
- **Pinned reproduction guide and code:** D1 approximately 5,000; all three raw GHRP sub-zoos downloaded, prebuilt `stl10/dataset.pt` expected, builder absent.
- **2024 preprint:** approximately 50,000 SCZ models. Keep separate; it may reflect an earlier population/version or a different counting unit, but this audit does not infer which.

## Open points and decision

The following cannot be resolved from the public pinned artifact alone:
1. Whether the journal D1 builder intentionally excludes `seed` and uses exactly `hyp_fix + hyp_rand`.
2. Whether it selects only epoch 50 or another single checkpoint/state policy.
3. The exact original directory enumeration and root-order used to produce the missing `dataset.pt`.

**Operational decision:** keep the existing `hyp_fix + hyp_rand`, epoch-50 cache as the best-supported reference dataset. Do not regenerate or expand the FSL grid merely to test speculative alternatives. Label all current FSL UB results as results on the best-supported reconstructed journal-era D1 candidate. Treat exact author confirmation as an explicit provenance limitation.

## Sources

- Journal article: [Gilkarov & Dubin (2026), Journal of Information Security and Applications 101, 104517](https://doi.org/10.1016/j.jisa.2026.104517).
- Journal article landing page and data availability: [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S221421262600147X).
- Pinned reproduction guide: [REPRODUCING.md at a880e332](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/REPRODUCING.md).
- Pinned D1 download script: [download_zoos.sh](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/data_creation/download_zoos.sh).
- Pinned D1 entry point: [01_create_scz_stl10.py](https://github.com/danigil/ModelXRay/blob/a880e332f556fc71faf8d3753931005d5d019339/scripts/data_creation/01_create_scz_stl10.py).
- 2024 preprint, kept separate: [arXiv:2409.19310v1](https://arxiv.org/abs/2409.19310).
