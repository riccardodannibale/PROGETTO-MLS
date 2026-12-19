# E0-A — nested support-size sensitivity pilot results

Date recorded: 19 December 2026  
Execution output: `$HOME/mlsec-local/runs/e0a_support_size_nested_20261218`  
Project commit used for execution: `8f47d27aa86ca4470470d4cabafd023c94f88c7adea5e681933140302efa31c7`  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Status

**COMPLETED — 12/12 jobs completed and raw artifacts validated by the user.**

The user's validator confirmed:
- top-level manifest status `complete`, expected and completed jobs both 12;
- correct D1 candidate and inert payload-A SHA-256 values;
- D1 shape `(4693, 2864)`, float32;
- fixed support-pool and test-index hashes;
- all 12 individual job manifests, each complete and consistent with K, X, TF seed, input hashes, test hash and triplet-count metadata;
- classwise CSV SHA-256 and exactly 24 data rows;
- balanced-check CSV SHA-256 and exactly 12 rows;
- complete 12-condition coverage without duplicate result/check rows;
- both centroid and 1-NN combined balanced-accuracy identities, with error at most (10^{-8}) in every condition.

Raw artifacts remain local; they were not copied into Git. The repository records the protocol, summary and provenance.

## Frozen design and inputs

| Factor | Values |
|---|---|
| Support size | K = 3, 10, 20 per class |
| Attack anchor | X = 22, 23 |
| TensorFlow/Python/NumPy seed | 0, 1 |
| NumPy split seed | 0 |
| Held-out identities | Same 300 identities in every condition |
| Architecture/mode | OSL Siamese CNN, UB |
| Execution | CPU, two threads |
| Total jobs | 12 |

Inputs:
- D1 local candidate `weights.npy`, shape `(4693, 2864)`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Synthetic inert payload A, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`.
- Benign support-pool SHA-256: `0cf02cd4852fef4f5227b1c74e0363a16d748e6638e74196fb47220c0061b77c`.
- Attacked support-pool SHA-256: `826c8efa82045e0fa36ee281a6fc3a291b08758e9877b3b12e763f1d63c8731e`.
- Shared test-index SHA-256: `3f0e30da9e5dbefa610bb4ffc9a29cda809d29360e402c484ed4b4d8b02cee88`.

The payload is synthetic and inert, not the original paper payload. The D1 population remains a local 4,693-row reconstruction candidate and is not author-confirmed.

## Results

Balanced accuracy recomputed from the classwise CSVs and verified against the separate combined-accuracy checks:

| K per class | X | TF seed | Centroid BA | 1-NN BA |
|---:|---:|---:|---:|---:|
| 3 | 22 | 0 | 0.5000 | 0.5100 |
| 3 | 22 | 1 | 0.5000 | 0.5017 |
| 3 | 23 | 0 | 0.5000 | 0.5350 |
| 3 | 23 | 1 | 0.5000 | 0.5333 |
| 10 | 22 | 0 | 0.8233 | 0.8733 |
| 10 | 22 | 1 | 0.7133 | 0.7267 |
| 10 | 23 | 0 | 0.7967 | 0.8333 |
| 10 | 23 | 1 | 0.7350 | 0.7617 |
| 20 | 22 | 0 | 0.7167 | 0.7483 |
| 20 | 22 | 1 | 0.7583 | 0.7950 |
| 20 | 23 | 0 | 0.8467 | 0.8783 |
| 20 | 23 | 1 | 0.8900 | 0.8900 |

Descriptive mean over the four X × TF cells (not an inferential estimate):

| K per class | Mean centroid BA | Mean 1-NN BA |
|---:|---:|---:|
| 3 | 0.5000 | 0.5200 |
| 10 | 0.7671 | 0.7988 |
| 20 | 0.8029 | 0.8279 |

## Interpretation

1. **K=3 is not a stable support condition in this diagnostic.** Centroid BA is exactly 0.5 in all four cells and 1-NN is only 0.5017–0.5350. The classwise scores in the run log show a marked asymmetry, with benign-side accuracy around 0.807 and attacked-side accuracy around 0.193 for centroid. Balanced accuracy correctly exposes this near-single-class behavior.
2. **K=10 and K=20 are markedly better than K=3 on this one fixed support/test pool.** This supports treating the original 3+3 support configuration as a major sensitivity factor in the local diagnostic.
3. **The trend is not monotonic across every X and seed.** Averaged over the two TF seeds, K=10 is stronger than K=20 at X=22 for both methods; K=20 is stronger at X=23. TensorFlow-seed differences remain visible. Do not claim that K=20 is universally better or that a general support-size effect has been established.
4. **K=10 versus K=20 is not a pure reference-bank ablation.** The pinned `make_triplets` samples at most 10 identities per class using Python's random sampling. For K=20, the 10 examples used in each generator pass are sampled from the 20 available identities; the selected triplets can therefore differ from K=10. The trainer also creates separate training and validation triplet datasets, sampling independently. At K=20, all 20 embeddings/class are retained for centroid/1-NN inference, but only 10/class are used in each triplet-generation pass. Both representation-training sample composition and reference-bank size differ from K=10.
5. The experiment has **one maximum support pool and two initialization seeds**. It does not estimate between-pool uncertainty and is not suitable for a broad generalization claim.

## Scope and next decision

This is a bounded diagnostic with a local D1 reconstruction and synthetic inert payload A. It is not a faithful reproduction of the original Model X-Ray payload/population and does not pass the E0 go/no-go gate.

Decision: freeze this 12-job pilot; do not extend it to a full X=1…23 sweep or spend more compute on further support-size variants now. Return to WP1's original E0 requirements: reconcile the dataset/payload provenance and complete the controlled comparison against the paper's original X-LSB and MaleficNet/reference conditions using only safely available artifacts. Do not download or execute malware. WP1 remains **IN PROGRESS — E0 GO/NO-GO NOT PASSED**; WP2 remains **BLOCKED**.
