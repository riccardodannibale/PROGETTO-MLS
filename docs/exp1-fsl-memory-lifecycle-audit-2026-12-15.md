# Source audit: Exp 1 FSL TensorFlow memory lifecycle and process isolation

Date: 2026-12-15  
Upstream pinned revision: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Findings from the pinned source

1. `scripts/experiments/run_exp1_scz_oml.py:52-98` defines FSL with a nested repeat/severity loop. A NumPy `default_rng(seed)` is created once per call; one train set (6 rows) and one test set (up to 300 rows) are selected per repeat and reused across X values.
2. After each (repeat, X) iteration, the upstream runner already executes `del model`, `tf.keras.backend.clear_session()`, and `gc.collect()` in a `finally` block (lines 84-97). Exceptions from `clear_session` are suppressed. This is best-effort Keras/Python cleanup; it is not proof that the TensorFlow CPU allocator returns native memory to the OS.
3. `model_xray/fsl/train.py:31-104` constructs a new `Siamese` model for each call and invokes `fit_and_keep_refs`. UB mode requests up to 100 epochs and uses the loss-threshold callback; the actual epoch count must be recorded explicitly rather than inferred from the progress-bar batch counter.
4. `model_xray/models/siamese.py:407-490` adapts a normalization layer, trains on generated triplets, retains normalized training data on `self.train_data`, and computes train embeddings. Deleting the model should drop these Python references, but TensorFlow runtime/allocator state may outlive individual model objects.
5. The runner's four calls to `img_pp_xlsb_attack` create benign/attacked train and test image representations for each X. With no payload filepath, `attack_pipeline.py:100-115` selects `PayloadType.RANDOM`; the GHRP `MalBytes` implementation uses an unseeded `np.random.default_rng()`. The pinned Siamese module also leaves `tf.random.set_seed` commented out. Therefore payload bytes and model initialization are not bitwise repeatable across processes.

## Empirical resource evidence already obtained

| Run | Repeats | Scope | Peak RSS |
|---|---:|---|---:|
| X=23 CPU probe | 1 | one X in a fresh process | 2,249,208 KiB |
| X=23 stress | 3 | one X in one process | 3,135,060 KiB |
| X=23 stress | 5 | one X in one process | 3,802,184 KiB |
| X=23 stress | 10 | one X in one process | 5,958,968 KiB |
| Default all-X pilot | 1 | X=1…23 in one process; OOM at X=23 | 7,322,904 KiB |

These are process maximum RSS values, not per-repeat resident-memory snapshots. They indicate that scaling one process to 30 repeats is not prudent; they do not prove a specific TensorFlow leak mechanism.

## Process-isolation design

Added `scripts/diagnostics/run_exp1_fsl_process_isolated.py`. It imports the pinned upstream experiment runner and calls its original `run_fsl` function unchanged. It does not copy or patch the upstream repository.

The driver:
- precomputes the exact PCG64 generator state at the start of each repeat chunk using the same `default_rng(seed)`, `choice(6)`, `setdiff1d`, and `choice(up to 300)` operations as upstream;
- injects that state only for the seeded generator created by `run_fsl`; a proxy audits the two train/test `choice` outputs for every repeat against precomputed SHA256 hashes; unseeded calls (including pseudo-payload generation) pass through unchanged;
- runs one process per severity X and repeat chunk, sequentially (no concurrent TensorFlow workers);
- validates every part CSV and the final repeat × X coverage, and records split hashes, part hashes, worker wall time and peak RSS, logs, and a manifest;
- supports `--resume` after interrupted runs without overwriting validated parts.

This preserves the original NumPy train/test row selections for each repeat. Because TensorFlow initialization and the pseudo-payload RNG are unseeded in upstream, it cannot preserve the exact stochastic model/payload sequence of a single uninterrupted process. This difference is explicit in the manifest and must be reported.

## Next validation gate

First run a tiny process-isolation pilot at X=23 with 2 repeats and chunk size 1. This tests that repeat 0 and repeat 1 receive the corresponding original NumPy split states, that both workers save one valid row, and that fresh processes can be started serially. Compare row counts, split hashes, runtime and per-worker peak RSS. Do not start the full 30 × 23 grid until this pilot passes.

For the eventual full grid, start with chunk size 5 (138 sequential jobs for 30 repeats × 23 X values). The prior five-repeat X=23 process peaked at about 3.63 GiB, but every chunk must still be checked for failures; the driver rejects missing/invalid rows rather than trusting exit status alone.
