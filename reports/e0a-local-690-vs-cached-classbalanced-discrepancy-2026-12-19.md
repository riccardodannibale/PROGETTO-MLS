# E0-A — local 690-run vs cached class-balanced FSL discrepancy

Date: 19 December 2026  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Purpose and comparison metric

This read-only comparison checks the already completed local 690-row FSL UB run against the pinned historical Exp1 FSL cache. No model was trained.

The historical cache stores two class-specific rows for each repeat and anchor:
- `X=0`: benign-side accuracy (a_0);
- `X=X_hat`: attacked-side accuracy (a_i).

For equal-sized benign and attacked test sets, the combined balanced accuracy is ((a_0+a_i)/2). This derived class-balanced value is compared with the local 690-run balanced accuracy, which was measured directly on a concatenated balanced benign+attacked test set.

Thus the metric form is aligned for this diagnostic comparison. The underlying run conditions are **not paired and not protocol-identical**.

## Inputs and provenance

Local 690-run summary:
- 30 repeats × X=1…23, 690 rows, complete and hashed;
- D1 candidate `weights.npy` shape `(4693,2864)`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`;
- `MODELXRAY_PAYLOAD_FILE` unset, so the pinned code used its unseeded pseudo-random payload branch;
- NumPy split seed 0; TensorFlow initializations not fixed across the historical 690 run.

Local summary source: `docs/exp1-fsl-ub-accuracy-summary-2026-12-18.md`; combined CSV SHA-256 `a311382c0f04d1e63236c162ed99449f06a87d681d3437a7a73ebfaf11282f4d`.

Historical cache:
- `results/exp1/fsl_osl.csv`, 1,380 rows, pinned Git blob SHA `f0433e9c111aea9b608384489d81b4a8c7b3ac7d`;
- derived class-balanced means are from `reports/data/e0c-exp1-cached-per-x-means-2026-12-19.csv`.

The historical cache's exact D1 population, host splits, payload provenance and TensorFlow initialization are not established as identical to the local 690 run. The local D1 is a candidate 4,693-row reconstruction; the pinned guide describes about 5,000 SCZ models and the journal population count remains a provenance discrepancy. The paper's D1 malware payload is not available locally; do not download or execute it.

## Observed discrepancy

| X | Local 690 centroid | Cached class-balanced centroid | Local 690 1-NN | Cached class-balanced 1-NN |
|---:|---:|---:|---:|---:|
| 1 | 0.4998 | 0.4967 | 0.4998 | 0.4953 |
| 7 | 0.5002 | 0.5338 | 0.4999 | 0.5129 |
| 8 | 0.4988 | 0.9854 | 0.5001 | 0.9814 |
| 12 | 0.4997 | 0.9749 | 0.4987 | 0.9634 |
| 16 | 0.4992 | 0.9957 | 0.4958 | 0.9959 |
| 22 | 0.5023 | 0.9844 | 0.5094 | 0.9514 |
| 23 | 0.5547 | 0.9931 | 0.6446 | 0.9798 |

At X=1…6, both local and cached class-balanced metrics are close to 0.5. At X=8…22, the local 690 run remains close to chance, while the historical cached class-balanced values are generally high. At X=23, the local run shows an increase, but remains materially below the cache.

The complete 23-anchor comparison, including the mean, standard deviation and signed difference for both methods, is stored in `reports/data/e0a-local-690-vs-cached-classbalanced-per-x-2026-12-19.csv`.

## Interpretation

This is a material reproduction gap that must not be explained away or used to close WP1. Plausible sources of discrepancy include:
1. **Payload:** local run used pseudo-random bytes, while the reproduction guide specifies a real payload. The payload can materially change the X-LSB perturbation pattern.
2. **D1 population/provenance:** local 4,693-row reconstruction is not author-confirmed, and the published population count does not yet reconcile cleanly with the pinned guide/local retained count.
3. **Support composition and randomness:** host split and support identities affect FSL behavior; prior seed/split screen and the completed K=3/10/20 support pilot demonstrated strong sensitivity. TensorFlow and payload RNG were not fully controlled in the local 690 run.
4. **Historical cache provenance:** the exact source dataset, payload and runtime conditions behind the pinned cached CSV are not sufficiently documented to assume identity with the local run.

The completed K=3/10/20 pilot used the same local D1 candidate but a different deterministic inert payload A and different support sizes; its results are a separate diagnostic and do not resolve this discrepancy.

## Decision and next steps

- Keep the 690 local run and the historical cache; do not rerun the 690 grid now.
- Do not interpret the cache/local difference as evidence that Model X-Ray is wrong or that the local run is a faithful reproduction.
- Freeze further synthetic payload training until the E0-A payload and D1 population provenance are addressed.
- Next WP1 work should be read-only reconciliation of local D1 builder inputs/counts and the public reproduction instructions, plus exact inventory of any already-available benign reference artifacts. If this cannot resolve journal-versus-repository dataset/payload provenance, record the scope limitation explicitly before any new run.
- E0-B remains unavailable because D2 and D4 artifacts are absent in the recorded local inventory.
- E0-C cache audit is complete as a descriptive source comparison, but metric/split/provenance limitations remain.

**Status: WP1 IN PROGRESS — E0 GO/NO-GO NOT PASSED. WP2 BLOCKED.** The local 690-row run remains a valid technical experiment under its documented deviations, not a paper-faithful Model X-Ray reproduction.

## Source-level explanation of the random-payload deviation

The pinned source makes the 690-run payload deviation more specific:

1. `run_exp1_scz_oml.py::run_fsl` invokes `img_pp_xlsb_attack` separately for the attacked training support and attacked test set at each severity.
2. `attack_pipeline.py::img_pp_xlsb_attack` maps `payload_filepath=None` to `PayloadType.RANDOM`.
3. Each call creates a new `MalBytes` object. In `embedding_procs.py::MalBytes.get_bytes`, the unseeded RANDOM branch constructs a fresh `np.random.default_rng()` and samples new bytes.

Therefore, in the local 690-run condition, attacked training and attacked test samples were generated from independently sampled random payload byte streams. This is a confirmed protocol deviation from the real-file condition described by the pinned `REPRODUCING.md`, which states that the end-to-end `*_repro.csv` reruns use a real malware payload supplied through `MODELXRAY_PAYLOAD_FILE`.

This is a plausible mechanism for the loss of a repeated payload-specific pattern between FSL support and test. It is not, by itself, a demonstrated causal explanation of the whole gap. The later one-repeat synthetic fixed-payload probe at X=1/X=8 did not recover the historical values at X=8, and it did not use the paper's sample.

## Additional ambiguity in the public cached plot

The pinned `scripts/plots/exp1_id_oml.py::_fsl_curve` filters `fsl_osl.csv` to `X_hat == X`. In the cached 1,380-row schema, that diagonal selects the attacked-side `X=X_hat` rows, not the separate `X=0` benign-side rows. The plot's y-axis label says "Test Accuracy (Benign + Malicious)", but the code path used for FSL curves selects only the diagonal evaluation rows.

For the comparison in this report, we therefore did **not** compare the local combined balanced accuracy directly to the plot's attacked-only curve. We derived a class-balanced value from the two historical class-specific rows, `(a0 + ai) / 2`, and compared that to the local combined balanced accuracy. This aligns the metric form more closely, but it does not resolve differences in dataset provenance, host split, payload, randomness, or the lineage of the legacy cache.

The pinned reproduction guide also describes end-to-end `*_repro.csv` outputs made with a real payload, but those files are absent from the pinned `results/exp1/` inventory. Thus the public checkout does not provide a directly inspectable, real-payload end-to-end FSL CSV alongside the legacy cache.

## Updated interpretation

The reproduction gap is not reducible to one proven cause. The independently randomized train/test payload streams in the 690-run are a confirmed deviation and a plausible major contributor. The candidate D1 population and historical cache lineage remain unresolved. The fixed synthetic-payload probe shows that simply fixing the payload to an inert surrogate is not enough to recover the cached X=8 result. No causal attribution or faithful replication claim is justified from the current evidence.
