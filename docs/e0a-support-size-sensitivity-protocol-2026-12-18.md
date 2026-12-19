# E0-A — nested support-size sensitivity pilot

Date: 18 December 2026  
Status: **PROTOCOL PREPARED — NOT RUN**  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`  
Project runner base: `scripts/diagnostics/run_exp1_fsl_classwise_pilot.py`

## 1. Question

Does increasing balanced FSL support size from 3 to 10 to 20 identities per class change benign-only and attacked-only detection at the two boundary anchors X=22 and X=23, when the held-out test identities are kept exactly fixed?

This is a bounded diagnostic to follow the 3×3 split × TensorFlow-seed screen. It is not a faithful reproduction of the paper, and does not unlock WP2.

## 2. Source-level constraint discovered before implementation

The pinned `model_xray/fsl/train.py` sets `triplets_per_class=10` by default and passes it as `size=10` to `Siamese.fit_and_keep_refs`.

In `model_xray/models/siamese.py`, `make_triplets`:
1. samples at most `size` examples from each class;
2. enumerates all same-class anchor/positive pairs against each example from the opposite class;
3. returns the generated triplets for the FSL fit.

The Siamese object subsequently calculates and retains embeddings for the entire `x_train,y_train` passed to `fit_and_keep_refs`.

Consequences with the unchanged upstream default:
Each call to `make_triplets` generates:
- **K=3:** all 3 examples/class contribute; 2 × C(3,2) × 3 = **18 triplets per generator pass**.
- **K=10:** all 10/class contribute; 2 × C(10,2) × 10 = **900 triplets per generator pass**.
- **K=20:** only 10/class are sampled for triplet generation; **900 triplets per generator pass**, while all 20/class remain in the reference bank used by centroid and 1-NN.

Important implementation detail: `fit_and_keep_refs` calls `make_triplets` separately for the training dataset and validation dataset (the current wrapper passes the training data as its own validation source). The two calls sample independently. Thus the total generated triplets per fit are twice the per-generator-pass values: 36 for K=3 and 1,800 for K=10 or K=20. The model's reference bank still retains all K examples/class.

Therefore K=20 is a larger inference reference bank, not Siamese representation training on 20 examples/class. K=3 versus K=10 also changes the number of triplets and batches per epoch; the conditions are not compute-matched. Do not describe the result as a pure effect of sample count. Do not modify the pinned upstream implementation.

Source files:
- `model_xray/fsl/train.py`
- `model_xray/models/siamese.py`

## 3. Fixed design

| Factor | Values |
|---|---|
| Support size per class | K = 3, 10, 20 |
| X anchor | 22, 23 |
| TensorFlow/Python/NumPy initialization seed | 0, 1 |
| NumPy seed for one maximum host pool and held-out set | 0 |
| Test identities | 300, same indices for every K, X and TF seed |
| Architecture | OSL Siamese CNN |
| FSL mode | UB, unchanged upstream hyperparameters |
| Execution | CPU, 2 threads |
| Total jobs | 3 × 2 × 2 = 12 |

## 4. Split construction

Load the same audited local D1 candidate, shape (4693, 2864), float32.

With one `np.random.default_rng(0)`:
1. draw 40 unique host indices without replacement for the maximum support pool;
2. use the first 20 as the benign support pool and the next 20 as the attacked support pool;
3. draw 300 held-out host indices from the remaining rows;
4. reuse exactly this held-out set for every K, X and TF seed.

For K in (3,10,20), construct nested supports:
- benign train identities = first K rows of the benign support pool, rendered with X=0;
- attacked train identities = first K rows of the attacked support pool, rendered with the selected X;
- labels = K zeros followed by K ones.

The benign and attacked support identities are disjoint, matching the original Exp1 sampling pattern. Held-out identities are disjoint from all 40 support identities. For each X, render both X=0 and X=X test variants from the same 300 held-out identities. Preserve classwise evaluation and the balanced-accuracy identity.

## 5. Inputs and provenance

- D1 candidate weights: SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Synthetic inert payload A: SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`.
- Upstream code pinned to `a880e332f556fc71faf8d3753931005d5d019339`.

Payload A is not the original paper malware payload. The D1 population is a local 4,693-row reconstruction candidate, not author-confirmed. Never download or execute MalwareBazaar samples.

## 6. Required runner/manifest behavior

Implement as a separate project-side script; do not patch upstream or change the prior runner.

The runner must:
- accept explicit support sizes, X anchors, NumPy seed, TF seeds, test size, and output directory;
- select the maximum support pool and fixed test set exactly once;
- create nested K supports and reuse identical test identities throughout;
- reset TensorFlow/Python/NumPy RNG with the per-job TF seed immediately before `train_fsl`;
- leave upstream `train_fsl` defaults unchanged, including `triplets_per_class=10`;
- output classwise benign and attacked accuracies, centroid and 1-NN, balanced checks, and worker time;
- record hashes of weights, payload, support pools, test indices, and all output files;
- record K, effective triplet cap (10), triplet count (18 for K=3; 900 for K=10/20), TF seed, X, and fixed split/test hashes in every job manifest;
- fail closed on missing payload, wrong input hashes, non-disjoint identities, inconsistent nested supports, incomplete jobs, or balanced-accuracy identity errors;
- use a fresh, non-existing output directory and never overwrite previous runs.

Expected output root after implementation:  
`$HOME/mlsec-local/runs/e0a_support_size_nested_20261218`

## 7. Interpretation and stop rule

This 12-job pilot uses one fixed host pool and two TF seeds. It can show whether a support-size trend is directionally stable across two initializations on that pool; it cannot estimate between-pool uncertainty. If the trend changes sign or remains strongly seed-sensitive, do not claim a support-size effect: add a second independently selected host pool only if that uncertainty is the main remaining question.

Do not start the full 23-anchor sweep. Preserve the 3×3 matrix as diagnostic evidence only. WP1 remains **IN PROGRESS — E0 GO/NO-GO NOT PASSED**; WP2 remains **BLOCKED**.


## 8. Project-side runner implementation

A separate runner has been added at `scripts/diagnostics/run_exp1_fsl_support_size_pilot.py`. It does not patch the upstream repository and pins the same upstream commit, D1 weights SHA-256, and inert payload-A SHA-256 described above.

The runner creates one maximum 20+20 support pool, nested K=3/10/20 subsets, and one held-out test set reused for every K, X and TF seed. It writes top-level and per-job manifests, split indices, classwise results and balanced-accuracy checks. Per-job manifests record K, X, TF seed, support/test identity hashes, and the triplet count **per generator pass** and across train+validation generation. The final manifest records hashes for split indices, each job manifest, and both CSV outputs.

### Preflight only (no training)

Locate the already-created inert payload A and require exactly one match:

```bash
mapfile -t PAYLOADS < <(find "$HOME" -type f -name 'payload_A.bin' -not -path '*/.git/*' -print)
printf 'payload_A matches: %s\n' "${#PAYLOADS[@]}"
test "${#PAYLOADS[@]}" -eq 1 || { echo "Expected exactly one payload_A.bin"; exit 1; }
PAYLOAD_A="${PAYLOADS[0]}"

python scripts/diagnostics/run_exp1_fsl_support_size_pilot.py \
  --weights "$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy" \
  --payload-file "$PAYLOAD_A" \
  --out-dir "$HOME/mlsec-local/runs/e0a_support_size_nested_20261218" \
  --dry-run
```

The dry run verifies both input hashes, the D1 shape/dtype, disjoint support/test identities, nested supports and the planned job grid. It must print `DRY RUN OK`; it creates no output directory and launches no training. Only after inspecting that output should the same command be rerun **without** `--dry-run` to launch the 12 jobs. The actual run refuses an existing output directory.

Implementation status at registration: **RUNNER ADDED — PREFLIGHT NOT YET EXECUTED — NO TRAINING LAUNCHED**.


## 9. Interpretation caveat after execution (19 December 2026)

For K=20, the triplet generator samples 10 identities/class from the 20 available using Python's random sampling. This sampled subset is not guaranteed to match the K=10 condition's full 10 identities, and the train/validation generator calls sample independently. Therefore K=10 vs K=20 changes both (a) the examples that supply the triplet-training/validation datasets and (b) the full reference bank retained for centroid/1-NN inference. Do not characterize K=10 vs K=20 as a pure reference-bank-size comparison.

The 12-job pilot completed and passed raw artifact validation. Exact results and interpretation are in `reports/e0a-support-size-sensitivity-results-2026-12-19.md`. Freeze this bounded diagnostic; do not extend to an X=1…23 sweep. Resume WP1's original E0 reproduction and data/payload provenance work. WP1 remains IN PROGRESS; WP2 remains BLOCKED.
