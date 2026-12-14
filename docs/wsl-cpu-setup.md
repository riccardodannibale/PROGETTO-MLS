# WSL setup for Model X-Ray E0 — CPU path

## Why this path

The supplied WSL snapshot is Ubuntu 24.04.5, Python 3.12.3 (from an unrelated `volatility3` venv), 7.6 GiB RAM, 16 logical CPUs, and no visible NVIDIA tooling. The upstream artifact documents Python 3.11.9 and TensorFlow 2.15.1 / PyTorch 2.4.0. TensorFlow 2.15's tested Linux build configurations list Python 3.9–3.11; use a separate Python 3.11.9 environment rather than attempting to install this pinned stack in Python 3.12.

We use `uv` to install a managed Python 3.11.9 and create a venv without changing Ubuntu's system Python or the unrelated `volatility3` environment. In the CPU environment, `tensorflow-cpu==2.15.1` replaces `tensorflow==2.15.1`, and the matching PyTorch 2.4.0 CPU wheels are installed from the official PyTorch CPU index. The version pins remain fixed; the CPU wheel choice is an environment-specific packaging deviation and must be recorded in the run manifest.

Official references:
- [Model X-Ray SETUP.md](https://github.com/danigil/ModelXRay/blob/rev/SETUP.md)
- [TensorFlow tested build configurations](https://www.tensorflow.org/install/source)
- [TensorFlow CPU 2.15.1 wheel](https://pypi.org/project/tensorflow-cpu/2.15.1/)
- [PyTorch previous versions — 2.4.0 CPU install](https://pytorch.org/get-started/previous-versions/)
- [uv installation](https://docs.astral.sh/uv/getting-started/installation/)
- [uv managed Python](https://docs.astral.sh/uv/guides/install-python/)

## Step 1 — install uv (user-local)

Run in WSL, not inside a virtualenv:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.bashrc"
uv --version
```

If `uv` is still not found, add its user binary directory for this shell:

```bash
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

## Step 2 — verify the external checkout

```bash
cd "$HOME/PROGETTO-MLS"
bash scripts/diagnostics/verify_modelxray_checkout.sh
```

Expected: remote `https://github.com/danigil/ModelXRay.git`, commit `a880e332f556fc71faf8d3753931005d5d019339`, license marker found, and a clean checkout.

## Step 3 — create the isolated CPU environment

```bash
cd "$HOME/PROGETTO-MLS"
bash scripts/setup/create_modelxray_cpu_env.sh
```

Default venv: `$HOME/.venvs/modelxray-cpu`. Override with `MODELXRAY_VENV` if needed. The script installs dependencies from the pinned upstream requirements, substituting CPU TensorFlow and CPU PyTorch wheels, then installs the upstream package and its GHRP loader package in editable mode **in the external checkout only**. It does not copy source code into this project.

After installation, activate the environment and capture its package versions:

```bash
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python --version
python -c "import tensorflow as tf, torch; print('TF', tf.__version__, 'GPUs', tf.config.list_physical_devices('GPU')); print('Torch', torch.__version__, 'CUDA', torch.cuda.is_available())"
uv pip check --python "$VIRTUAL_ENV/bin/python"
uv pip freeze --python "$VIRTUAL_ENV/bin/python" > "$HOME/modelxray-cpu-pip-freeze.txt"
```

Expected: Python 3.11.9, TensorFlow 2.15.1, PyTorch 2.4.0, and empty GPU lists / `torch.cuda.is_available() == False`.

If package resolution fails, stop and send the complete error output; do not upgrade arbitrary packages or remove pins to make the installation pass.

## Step 4 — plot-only sanity check (not an experiment)

```bash
cd "$HOME/upstream/ModelXRay-a880e33"
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python scripts/plots/plot_all.py
```

This regenerates five paper plots from CSVs shipped in the upstream repository. It validates imports and plotting only; these cached values are the authors' artifacts, not results newly obtained in this project. Outputs are under `out/plots/` inside the upstream checkout.

## Step 5 — inspect GF with an inert synthetic vector

```bash
cd "$HOME/PROGETTO-MLS"
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python scripts/diagnostics/run_modelxray_gf_smoke.py \
  --upstream-root "$HOME/upstream/ModelXRay-a880e33" \
  --output reports/figures/gf_synthetic_smoke.png
```

This invokes the pinned upstream GF implementation on deterministic synthetic float32 values, checks output type/shape, and saves an illustrative diagnostic image. It is not a dataset result and must not be used as evidence of detector performance.

## Step 6 — dataset acquisition (D1 only; do not run yet)

The official all-zoo download script fetches both D1 and D5. We need only D1 for Exp 1 initially. After Step 4 and Step 5 pass, use the three STL10 archives only:

```bash
export MODELXRAY_GHRP_DIR="$HOME/data/modelxray/ghrp_zoos"
mkdir -p "$MODELXRAY_GHRP_DIR"
cd "$MODELXRAY_GHRP_DIR"

for f in stl_small_hyp_fix stl_small_hyp_rand stl_small_seed; do
  if [ ! -f "${f}.zip" ]; then
    wget -c "https://zenodo.org/records/6631784/files/${f}.zip?download=1" -O "${f}.zip"
  fi
  unzip -n "${f}.zip"
done
```

The upstream README describes these archives as a few GB each uncompressed. Keep the archives and extracted files outside Git. Record file sizes and SHA-256 hashes before compiling the `weights.npy` cache.

## Step 7 — compile D1

Only after all previous checks pass:

```bash
export MODELXRAY_GHRP_DIR="$HOME/data/modelxray/ghrp_zoos"
cd "$HOME/upstream/ModelXRay-a880e33"
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python scripts/data_creation/01_create_scz_stl10.py
```

Expected: a printed `(n_models, n_weights)` shape and a float32 `weights.npy` under `$MODELXRAY_GHRP_DIR/stl10/`. Compare `n_models` with the upstream guide and preprint; do not assume the documented approximate counts are identical across versions.

## Step 8 — one reduced CPU FSL run

Do not start this until D1 has compiled and free memory is checked. This is a reduced pipeline smoke test, not the paper's full run:

```bash
export MODELXRAY_GHRP_DIR="$HOME/data/modelxray/ghrp_zoos"
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export TF_NUM_INTRAOP_THREADS=4
export TF_NUM_INTEROP_THREADS=2
cd "$HOME/upstream/ModelXRay-a880e33"
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python scripts/experiments/run_exp1_scz_oml.py \
  --methods fsl --n-repeats 1 --x-range 1 --seed 0 \
  --out-dir "$HOME/PROGETTO-MLS/reports/raw/e0_cpu_smoke"
```

This runner samples 6 training hosts (3 benign + 3 attacked) and a separate test subset from the remaining hosts. It trains/evaluates OSL at X=1 only. Record the full stdout, elapsed time, memory use and generated CSV. If it is prohibitively slow or runs out of memory, stop and report the failure; do not advance to SRNet or full repeats.

The upstream runner's seed argument is not proof of deterministic TensorFlow/Python triplet sampling. Record all effective random seeds and repeatability limitations.

## Screenshot policy for this stage

No screenshot is required yet. Once the cached plots and the local synthetic GF check both pass, capture one relevant evidence screenshot showing the actual shell commands and generated GF shape/output path. Keep synthetic diagnostics distinct from scientific figures and from detector results.
