# E0-A — complete 3×3 NumPy split × TensorFlow seed screen

Date: 18 December 2026  
Status: **PLANNED — FOUR MISSING CELLS NOT RUN**  
Current project HEAD supplied by user: `5c0f0b0`

## Objective

Complete a small 3×3 crossed diagnostic design at the two boundary anchors X=22 and X=23, using:
- NumPy host-split seeds: 0, 1, 2;
- TensorFlow detector RNG seeds: 0, 1, 2;
- same D1 candidate and synthetic inert payload A;
- one trained detector per (split, TF seed, X) cell.

The first five configurations have already completed and their CSV hashes have been validated against their manifests:
(0,0), (0,1), (0,2), (1,0), (2,0).

The remaining four configurations are:
(1,1), (1,2), (2,1), (2,2).

Each configuration evaluates X=22 and X=23, so the remaining work is **8 training jobs**. The completed 3×3 matrix will contain 18 jobs in total.

## Exact run matrix

| NumPy split seed | TF seed | Current status |
|---:|---:|---|
| 0 | 0 | COMPLETE + hashes verified |
| 0 | 1 | COMPLETE + hashes verified |
| 0 | 2 | COMPLETE + hashes verified |
| 1 | 0 | COMPLETE + hashes verified |
| 1 | 1 | TO RUN |
| 1 | 2 | TO RUN |
| 2 | 0 | COMPLETE + hashes verified |
| 2 | 1 | TO RUN |
| 2 | 2 | TO RUN |

## Inputs / fixed settings

- D1: `$HOME/data/modelxray/ghrp_zoos/stl10/weights.npy`, SHA-256 `21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b`.
- Payload A: `$HOME/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin`, SHA-256 `247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a`. Synthetic, inert, not the paper payload.
- Six train hosts (3 benign + 3 attacked); 300 test hosts per class.
- OSL UB; CPU; 2 threads.
- X anchors 22 and 23.
- Do not set `MODELXRAY_PAYLOAD_FILE`; the runner receives the explicit synthetic payload through `--payload-file`.

## Commands

From `~/PROGETTO-MLS` after pulling the project commit containing the optional `--tf-seed` change:

```bash
set -euo pipefail

cd ~/PROGETTO-MLS

export UPSTREAM_DIR="$HOME/upstream/ModelXRay-a880e33"
export GHRP_LEGACY_ROOT="$UPSTREAM_DIR/external_code/ghrp/src/ghrp"
export PYTHONPATH="$UPSTREAM_DIR:$GHRP_LEGACY_ROOT${PYTHONPATH:+:$PYTHONPATH}"
export MODELXRAY_GHRP_DIR="$HOME/data/modelxray/ghrp_zoos"

export CUDA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=2
export TF_NUM_INTRAOP_THREADS=2
export TF_NUM_INTEROP_THREADS=2
unset MODELXRAY_PAYLOAD_FILE

WEIGHTS="$MODELXRAY_GHRP_DIR/stl10/weights.npy"
PAYLOAD="$HOME/mlsec-local/runs/e1/paper_distinct_full_20261209/payload_A.bin"

test "$(sha256sum "$WEIGHTS" | awk '{print $1}')" = \
"21f2291bc0a97ff3d2b398984581850effce96d203303d96289217a0be44d43b"
test "$(sha256sum "$PAYLOAD" | awk '{print $1}')" = \
"247e5e16196b26b75d9e9d2abf1b010c69a417c1b7ec2ccea5dca75cb247d01a"

for SPEC in "1 1" "1 2" "2 1" "2 2"; do
  read -r SPLIT TF <<< "$SPEC"
  OUT="$HOME/mlsec-local/runs/e0a_seed_decomp_split${SPLIT}_tf${TF}_20261218"
  test ! -e "$OUT"

  echo "===== SPLIT=$SPLIT TF_SEED=$TF ====="
  python scripts/diagnostics/run_exp1_fsl_classwise_pilot.py \
    --weights "$WEIGHTS" \
    --payload-file "$PAYLOAD" \
    --out-dir "$OUT" \
    --n-repeats 1 \
    --x-range 22 23 \
    --seed "$SPLIT" \
    --tf-seed "$TF" \
    --mode ub \
    --n-test 300 \
    --num-threads 2
done
```

## Validation after the run

For each of four new directories, check:
- manifest status `complete`;
- `numpy_split_seed` and `tensorflow_seed` equal their directory/configuration;
- `tensorflow_init_seeded == true`;
- `x_range == [22,23]`;
- both CSV hashes equal the manifest's `outputs` hashes;
- four class-specific rows and two balance-check rows;
- balanced identity errors within (10^{-8}).

Do not merge raw output files into the repository. Keep them locally and commit a result summary / hashes / manifest identifiers only.

## Analysis limit

This yields one run per 3×3 cell and two X values. It gives a complete small crossed screen and allows descriptive comparison of main effects / patterns, but without replicated observations per cell it is **not** a formal inferential variance-components experiment. TensorFlow seed control is not a guarantee of bitwise determinism. The support size remains only 3+3, which is an important limitation.

## Next decision after verification

1. Summarize the 3×3 matrix, with per-class accuracies and BA.
2. If split and TF seed effects remain substantial, test support-set size (3, 10, 20 per class) with a small balanced design on X=22,23 before doing a full X sweep.
3. If increased support improves stability, carry the selected support size into the full X=1…23 diagnostic curve; retain the paper's 3+3 setting as the baseline condition.
4. Keep every result clearly marked as a synthetic-payload diagnostic on the local 4,693-row D1 candidate. This does not close paper-faithful E0-A or WP1 and does not unlock WP2.

No malware is downloaded or executed by this protocol.
