# E0-A — controlled split / TensorFlow seed diagnostic

Date: 18 December 2026  
Status: **PLANNED — NOT RUN**  
Pinned upstream: `danigil/ModelXRay@a880e332f556fc71faf8d3753931005d5d019339`

## Motivation

Three one-repeat runs with NumPy split seeds 0,1,2 completed at X=1,22,23 using the same D1 candidate and synthetic inert payload A. Balanced accuracy at X=1 was consistently 0.5. At X=22 and X=23, accuracies varied substantially, but both the selected hosts and TensorFlow initialization changed between runs. That comparison cannot attribute the variability to either source.

The next diagnostic holds one seed source fixed while varying the other, using a common reference.

## Controlled configurations

Use only X anchors 22 and 23.

| Configuration | NumPy split seed | TensorFlow seed | Purpose |
|---|---:|---:|---|
| A | 0 | 0 | shared reference |
| B | 0 | 1 | initialization sensitivity |
| C | 0 | 2 | initialization sensitivity |
| D | 1 | 0 | split sensitivity |
| E | 2 | 0 | split sensitivity |

This is five unique configurations × two X anchors = **10 training jobs**. The shared reference avoids duplicate work. It is a small one-factor-at-a-time diagnostic, not a full split × initialization factorial design; interactions are not estimated.

## Inputs and run mode

- D1: `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`, expected SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Payload A: `$HOME/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin`, expected SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`. Synthetic, inert, not the paper payload.
- One repeat per configuration; NumPy split seed as table; TensorFlow seed as table.
- 6 training hosts (3 benign, 3 attacked); 300 test hosts per class.
- OSL UB; CPU; two threads.
- Only X=22 and X=23.
- Raw results saved locally in a separate directory per configuration. Do not overwrite any prior runs.

## Runner seed behaviour

The project-side diagnostic runner adds optional `--tf-seed`. When supplied, the worker calls `tf.keras.utils.set_random_seed(tf_seed)` immediately before `train_fsl`. This seeds Python, NumPy and TensorFlow random sources for the detector training process. It does not by itself promise bitwise determinism of every backend operation.

The manifest records:
- `tensorflow_seed`
- `tensorflow_init_seeded`
along with the D1/payload hashes, NumPy split indices, upstream/project commits and output hashes.

## Interpretation

Compare:
- A vs B vs C to assess sensitivity to TensorFlow/random initialization under a fixed host split.
- A vs D vs E to assess sensitivity to host split under a fixed TensorFlow seed.

Inspect class-specific `a0` and `ai`, not only balanced accuracy. Large differences between A/B/C indicate initialization sensitivity; large differences between A/D/E indicate split/support-set sensitivity. Both may be present.

Because only one reference level and two alternatives are used for each factor, this is a diagnostic screen, not a formal variance-components estimate. If the results indicate significant interactions or unresolved variability, a fuller design may be justified later.

## Run decision

Do not start the full 23-anchor sweep until these ten jobs are analyzed. This work remains a synthetic-surrogate diagnostic; it does not close paper-faithful E0-A, does not complete the E0 go/no-go, and does not unlock WP2.
