# E0-A payload-mode and upstream reproduction-artifact audit

Date: 2026-12-19  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Finding: the previous 690-run used the wrong payload mode for a paper-protocol comparison

The pinned upstream code makes the payload-mode distinction explicit:

1. `model_xray/data/paths.py:get_payload_file()` returns the value of `MODELXRAY_PAYLOAD_FILE`, or `None` if unset.
2. `model_xray/data/attack_pipeline.py:img_pp_xlsb_attack()` selects `PayloadType.RANDOM` when `payload_filepath is None`, and `PayloadType.BINARY_FILE` otherwise.
3. `model_xray/procedures/embedding_procs.py:MalBytes.get_bytes()` implements the random branch by constructing an unseeded `np.random.default_rng()` and generating random bytes.
4. The Exp1 FSL runner calls the attack pipeline separately for attacked training data and attacked test data. Thus, with the variable unset, the training and test attacked sets receive independently generated random payload bytes rather than a shared fixed payload pattern.

The pinned `SETUP.md` and `REPRODUCING.md` identify the environment variable as the malware-payload input. `REPRODUCING.md` says the end-to-end `*_repro.csv` reruns use a real malware payload per the paper protocol. Therefore the prior local 690-run, for which `MODELXRAY_PAYLOAD_FILE` was unset, is a random-payload condition (documented by upstream as the Experiment-4 random-payload setting), not a faithful Exp1 payload condition. This is a plausible major contributor to the large gap versus the paper cache; it is not claimed as the only cause.

## Further cache/source mismatch

At the pinned commit, the GitHub directory listing for `results/exp1/` contains only:
- `fsl_osl.csv`
- `b1_gilkarov_per_x.csv`
- `b3_malconv.csv`
- `b4_b7_threshold.csv`

No `*_repro.csv` file is present in that directory, despite the statement in `REPRODUCING.md`.

The cached `fsl_osl.csv` has 1,380 rows and columns `repeat,X_hat,X,centroid,nn`, with two class-specific rows per (repeat, X_hat): one for `X=0` and one for `X=X_hat`. By contrast, the pinned current `scripts/experiments/run_exp1_scz_oml.py` FSL path evaluates a combined benign+attacked test set and writes one row per (repeat, X). The project-side classwise diagnostic runner is therefore the appropriate adapter for comparing `a0` and `ai` against the cached rows without training two separate detectors.

## Bounded next diagnostic

Do not repeat the 690-run grid. Use the existing safe, inert E1 payload A as an explicit fixed binary payload and run only X=1 and X=8, with one repeat, NumPy split seed 0, TensorFlow seed 0, 3+3 support, 300 test identities per class, OSL UB, CPU. Verify the payload SHA-256 is `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`.

This two-job probe asks whether a shared deterministic payload pattern is sufficient to recover class separation at X=8, where the old random-payload run and the cached paper result diverge strongly. It is a controlled surrogate diagnostic only, not a paper-faithful reproduction and not a go/no-go pass. If the effect is promising, follow with a small repeat check before considering any larger run.

No malware was downloaded, executed, or introduced. This audit was read-only; no detector training was performed.
