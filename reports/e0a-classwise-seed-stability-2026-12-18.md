# E0-A — stability across NumPy splits: results from three unseeded-TF runs

Date: 18 December 2026  
Runs:
- seed 0: `E0A-CLASSWISE-20261218T103442Z`, project commit `54702d95dec08d1bb9256ad58f450a05f6d04cefe73a4fa2b907b524263ebb5c`
- seed 1: `E0A-CLASSWISE-20261218T104804Z`, project commit `4c9c8a5707e56fe933fa7f214d2f661cfe8eccacf1491f41349d0ff72c2a8360`
- seed 2: `E0A-CLASSWISE-20261218T105954Z`, project commit `4c9c8a5707e56fe933fa7f214d2f661cfe8eccacf1491f41349d0ff72c2a8360`

## 1. Execution and integrity

All three runs report `status=complete`. Each includes X=1,22,23, 300 test examples per class, 6 host models for training (3 benign + 3 attacked), OSL UB and the same input files:
- D1 SHA-256: `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`
- synthetic inert E1 payload A SHA-256: `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`

The TensorFlow initialization was **not seeded** in any of the runs. NumPy split seeds were 0, 1 and 2. Within each run, the same train/test host indices were reused for X=1,22,23. The manifest confirms the respective split hashes and 6 classwise rows/3 balance-check rows per run.

All 9 training jobs completed. All 9 balanced-accuracy identity checks passed, with absolute error at most (1.11\times10^{-16}).

## 2. Classwise accuracies

Each entry is `benign a0 / attacked ai`; each class contains 300 test examples.

| NumPy split seed | X | Centroid a0 / ai | 1-NN a0 / ai |
|---:|---:|---:|---:|
| 0 | 1 | 0.7767 / 0.2200 | 0.5100 / 0.4900 |
| 0 | 22 | 0.7833 / 0.5267 | 0.2767 / 0.9600 |
| 0 | 23 | 0.4000 / 0.9367 | 0.6667 / 0.9000 |
| 1 | 1 | 0.3067 / 0.6933 | 0.4933 / 0.5067 |
| 1 | 22 | 0.6367 / 0.7967 | 0.2900 / 0.9567 |
| 1 | 23 | 0.5567 / 0.8567 | 0.6200 / 0.9900 |
| 2 | 1 | 0.8167 / 0.1833 | 0.8100 / 0.1900 |
| 2 | 22 | 0.8267 / 0.1800 | 0.8133 / 0.1967 |
| 2 | 23 | 0.8333 / 0.1767 | 0.8167 / 0.1967 |

Balanced accuracy, ((a_0+a_i)/2):

| X | Centroid mean ± sample SD | Centroid range | 1-NN mean ± sample SD | 1-NN range |
|---:|---:|---:|---:|---:|
| 1 | 0.4994 ± 0.0010 | 0.4983–0.5000 | 0.5000 ± 0.0000 | 0.5000–0.5000 |
| 22 | 0.6250 ± 0.1098 | 0.5033–0.7167 | 0.5822 ± 0.0669 | 0.5050–0.6233 |
| 23 | 0.6267 ± 0.1071 | 0.5050–0.7067 | 0.6983 ± 0.1663 | 0.5067–0.8050 |

These are descriptive statistics over only three runs. Standard deviations here are not inferential confidence intervals.

## 3. Interpretation

- X=1 is consistently at chance in balanced accuracy, despite large changes in class-specific orientation between runs.
- At X=22 and X=23, both detectors show high run-to-run variability.
- Split 2 is near chance at both boundary anchors for both detectors; splits 0 and 1 show appreciably higher values.
- The apparent 1-NN advantage at X=23 is therefore not robust across the three observed runs.
- The classwise values sometimes reverse orientation (one class high and the other low); this indicates that a balanced score alone hides instability in the detector's decision behaviour.

**Important confound:** each run changes the NumPy host split and uses an unseeded TensorFlow initialization. The present three-run comparison cannot assign the observed variance to one source. There are also only three training hosts per class, so support-set composition can matter substantially.

## 4. Decision

Do not launch the full 23-anchor sweep yet. First decompose the two dominant sources of variation on X=22 and X=23 with a bounded crossed/reference design:
- hold NumPy split seed at 0 and vary TensorFlow seed 0,1,2;
- hold TensorFlow seed at 0 and vary NumPy split seed 0,1,2;
- shared reference is (split 0, TensorFlow seed 0), so there are five unique configurations × two X anchors = ten training jobs.

This design estimates the effects of changing one seed source at a time around a common reference. It is a small diagnostic, not a full variance-components analysis; split × initialization interactions remain unmeasured.

The runner will add an optional `--tf-seed` argument using `tf.keras.utils.set_random_seed`, and write the value in each manifest. Setting the seed makes the initialization/random streams reproducible by seed but does not guarantee bitwise determinism of every operation.

## 5. Scope

All findings use the reconstructed local D1 candidate (4,693 vectors) and synthetic inert payload A. They are not faithful reproduction results for Model X-Ray's paper payload or confirmed journal population. WP1 remains **IN PROGRESS — E0 GO/NO-GO NOT PASSED**; WP2 remains **BLOCKED**.
