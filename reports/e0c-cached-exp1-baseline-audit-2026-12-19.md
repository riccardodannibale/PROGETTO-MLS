# E0-C — cached Exp1 baseline audit and metric alignment

Date: 19 December 2026  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Scope

Read-only analysis of the four upstream cached Exp1 result files and the pinned Figure 4 plotting code. No models were trained and no local data were modified. This is progress on E0-C, not an E0 go decision.

## Source artifacts and integrity identifiers

| Artifact | Rows | Git blob SHA |
|---|---:|---|
| `results/exp1/fsl_osl.csv` | 1,380 | `f0433e9c111aea9b608384489d81b4a8c7b3ac7d` |
| `results/exp1/b1_gilkarov_per_x.csv` | 207 | `e898a075e413ca5afd63deb6687cfb6ef569dfc4` |
| `results/exp1/b3_malconv.csv` | 230 | `9619e958ee5ab07e865a04d1702c00bd8c7e8105` |
| `results/exp1/b4_b7_threshold.csv` | 920 | `b695d587e3f663ab5d105a4dc68719cd35dd7ef7` |

These are CSV blobs tracked in the pinned public upstream. Treat them as upstream cached references, not as the new MLS pilot outputs.

## Key source-level finding: the Figure 4 FSL curve is attacked-only

Pinned `scripts/plots/exp1_id_oml.py` implements FSL aggregation as:

- filter `fsl_osl.csv` to `X_hat == X`;
- group by repeat and X;
- plot the mean of the selected `centroid` or `nn` column.

In the canonical FSL CSV, `X=0` is the benign-only evaluation and `X=X_hat` is the attacked-only evaluation. Therefore the FSL line actually plotted is **attacked-side accuracy only**.

The same figure labels its y-axis `Test Accuracy (Benign + Malicious)`. That label does not match the FSL slice selected by the plotting code. This is a metric-alignment issue to preserve in the audit; do not silently assume that the plotted FSL line is an accuracy over a concatenated balanced benign+attacked set.

The pinned B1 runner explicitly concatenates benign weights with their X-LSB-attacked counterparts, creates equal-sized class labels, then applies an 80/20 stratified split before recording accuracy. Its per-X accuracy is thus based on a balanced mixed test set. The plotted comparison therefore combines FSL attacked-only accuracy with at least B1 mixed-set accuracy. Other baseline CSVs store a single `accuracy` field; their cached sample counts are documented below, while exact split alignment with FSL is not established by these CSVs.

## Reconstructing a class-balanced FSL curve

Because the FSL cache retains both `X=0` and `X=X_hat` for every repeat and anchor, a class-balanced FSL accuracy can be recomputed without retraining:

`BA(repeat, X) = (a0(repeat, X) + ai(repeat, X)) / 2`

where `a0` is the benign-only row and `ai` is the attacked-only diagonal row. Since the pinned FSL runner uses equal benign and attacked test counts, this is the balanced accuracy for the two evaluation classes.

The appended data file `reports/data/e0c-exp1-cached-per-x-means-2026-12-19.csv` contains, for every X=1…23:
- FSL centroid and 1-NN attacked-only mean and sample SD (n=30);
- derived FSL class-balanced mean and sample SD (n=30);
- B1 XGBoost mean (n=3);
- B3 MalConv-lite mean (n=10);
- B4 byte autocorrelation, B5 byte entropy, B6 histogram KL and B7 weight-value-distribution means (n=10 each).

The paper plotting code uses B1 XGBoost only; the CSV also contains HGB and RF variants, which are not used in that Figure 4 plot.

## Selected cached values

| X | FSL centroid attacked | FSL centroid balanced | FSL 1-NN attacked | FSL 1-NN balanced | B1 XGBoost | B3 MalConv | B4 autocorr | B5 entropy | B6 hist-KL | B7 weight-value |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.4032 | 0.4967 | 0.3964 | 0.4953 | 0.1175 | 0.9982 | 0.5012 | 0.4992 | 0.5146 | 0.5000 |
| 7 | 0.5061 | 0.5338 | 0.4342 | 0.5129 | 0.1195 | 1.0000 | 0.6474 | 1.0000 | 1.0000 | 0.5000 |
| 8 | 0.9802 | 0.9854 | 0.9736 | 0.9814 | 0.1203 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.4998 |
| 16 | 0.9997 | 0.9957 | 0.9987 | 0.9959 | 0.2470 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.4982 |
| 22 | 0.9938 | 0.9844 | 0.9181 | 0.9514 | 0.9898 | 1.0000 | 0.8739 | 1.0000 | 1.0000 | 0.9864 |
| 23 | 0.9970 | 0.9931 | 0.9673 | 0.9798 | 0.9995 | 1.0000 | 0.8042 | 1.0000 | 1.0000 | 0.9999 |

The transition is not identical for every baseline: for example, B1 XGBoost rises progressively at high X, while B3 and several threshold baselines saturate very early in the cached results. The table is descriptive; it does not establish a matched-split comparison.

## Repeat counts and non-paired design

- FSL cache: 30 repeats per X.
- B1 cache: 3 repeats per classifier and X; Figure 4 selects XGBoost.
- B3 cache: 10 repeats per X.
- B4–B7 cache: 10 repeats per method and X.

These caches are not a common paired set of training/test splits, and the sample counts differ. Their means and confidence bands must not be interpreted as if they arose from identical repeats or host-level resampling.

## E0-C decision and next work

1. **The cached reference curves are now inventoried and summarized** for X=1…23; no training was needed.
2. Before claiming that the original Figure 4 comparison has been reproduced, resolve the FSL attacked-only vs mixed-set metric discrepancy, and verify exact test-split/payload provenance for each baseline cache.
3. For an internally aligned comparison, use the derived FSL class-balanced curve (both FSL class rows) against baseline accuracy only where the corresponding baseline is confirmed to use equal benign/attacked test classes. Keep the published attacked-only plotted FSL curve as a separate reconstruction of the code, not as the harmonized metric.
4. Do not launch new baseline training yet. First reconcile the paper protocol, data cardinality, and payload input. In particular, the local D1 candidate has 4,693 retained models while the pinned guide describes approximately 5,000; the original MalwareBazaar payload is not available locally, and synthetic payload A is not a faithful substitute.
5. E0-B remains blocked by absent D2 and D4 artifacts. Any scope decision must be explicit.

**Conclusion:** E0-C now has a read-only cached-data audit and a reproducible metric-alignment finding, but E0 as a whole remains open. WP1 is **IN PROGRESS — E0 GO/NO-GO NOT PASSED**; WP2 remains **BLOCKED**.
