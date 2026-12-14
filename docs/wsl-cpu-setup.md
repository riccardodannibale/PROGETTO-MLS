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

## Step 2 — verify the external checkout

```bash
cd "$HOME/PROGETTO-MLS"
bash scripts/diagnostics/verify_modelxray_checkout.sh
```

Expected: remote `https://github.com/danigil/ModelXRay.git`, commit `a880e332f556fc71faf8d3753931005d5d019339`, license marker found, and a clean checkout.

## Step 3 — create or resume the isolated CPU environment

```bash
cd "$HOME/PROGETTO-MLS"
git pull --ff-only origin main
bash scripts/setup/create_modelxray_cpu_env.sh
```

The script is resumable: if `$HOME/.venvs/modelxray-cpu` already exists and uses Python 3.11.9, it reuses it instead of failing at the venv creation step. It installs:
- TensorFlow CPU 2.15.1 and Keras 2.15.0;
- PyTorch 2.4.0 CPU wheels;
- pinned requirements from the upstream artifact;
- the vendored GHRP package and Model X-Ray, both editable in the external checkout only.

### GHRP packaging issue and workaround

The pinned Model X-Ray repository vendors GHRP source under `external_code/ghrp`, but that nested directory does not contain its own Git metadata. Its `setup.py` invokes `setuptools-scm` to infer a version, which fails in a nested source directory without `.git`. We supply:

```bash
SETUPTOOLS_SCM_PRETEND_VERSION_FOR_NEURIPS_2022_GENERATIVE_HYPER_REPRESENTATIONS=0.0.0
```

to the GHRP installation command. This is packaging metadata only; it does not change GHRP source files or its runtime implementation. The installer will also verify that `import ghrp` and `import model_xray` succeed.

If the command fails again, preserve the complete error output and do not manually upgrade arbitrary dependencies or modify the upstream checkout.

After installation, verify:

```bash
source "$HOME/.venvs/modelxray-cpu/bin/activate"
python --version
python -c "import tensorflow as tf, torch, ghrp, model_xray; print('TF', tf.__version__, tf.config.list_physical_devices('GPU')); print('Torch', torch.__version__, torch.cuda.is_available()); print('GHRP', ghrp.__file__); print('Model X-Ray', model_xray.__file__)"
uv pip check --python "$VIRTUAL_ENV/bin/python"
uv pip freeze --python "$VIRTUAL_ENV/bin/python" > "$HOME/modelxray-cpu-pip-freeze.txt"
```

Expected: Python 3.11.9, TensorFlow 2.15.1, PyTorch 2.4.0, empty GPU lists / `torch.cuda.is_available() == False`, and both GHRP and Model X-Ray import paths under `$HOME/upstream/ModelXRay-a880e33`.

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

## Step 6 — dataset acquisition (D1 only; do not run before environment verification)

The upstream all-zoo download script fetches both D1 and D5. We need only D1 initially. Fetch the three STL10 archives only:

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

Keep archives and extracted files outside Git. Record file sizes and SHA-256 hashes before compiling `weights.npy`.

## Step 7 — D1 preprocessed dataset validation (current gate)

**Do not run `01_create_scz_stl10.py` yet.** The current raw archives extract into three directories named `tune_zoo_stl_small_...`; their internal `dataset.pt` files are image/label `TensorDataset` objects, not objects exposing `__get_weights__()`. The pinned Model X-Ray compile script expects `$MODELXRAY_GHRP_DIR/stl10/dataset.pt`, which is not provided by the raw extraction layout.

The official Model Zoo preprocessed STL10 record is Zenodo **6634139**. Start by downloading only the smallest small-zoo artifact (`dataset_stl_small_seed.pt`, 1.45 GiB) and check its published MD5:

```bash
mkdir -p "$HOME/data/modelxray/preprocessed_stl10"
cd "$HOME/data/modelxray/preprocessed_stl10"
wget -c "https://zenodo.org/records/6634139/files/dataset_stl_small_seed.pt?download=1" \
  -O dataset_stl_small_seed.pt
echo "afd64c690e8888a10d31dfed4eadda78  dataset_stl_small_seed.pt" | md5sum -c -
```

The user has now verified CPU imports and downloaded this file. The exact byte size is 1,555,241,577 and the published MD5 `afd64c690e8888a10d31dfed4eadda78` passed. GHRP and Model X-Ray import from the pinned external checkout, and `uv pip check` reports all 113 packages compatible.

Next, inspect the serialized structure and run `__get_weights__()` on one split only. Capture peak RSS; do not extract all splits or concatenate zoos yet:

```bash
source "$HOME/.venvs/modelxray-cpu/bin/activate"
export OMP_NUM_THREADS=2
export OPENBLAS_NUM_THREADS=2
export MKL_NUM_THREADS=2
cd "$HOME/data/modelxray/preprocessed_stl10"

/usr/bin/time -v python - <<'PY'
from pathlib import Path
import gc
import torch

p = Path.home() / "data/modelxray/preprocessed_stl10/dataset_stl_small_seed.pt"
ds = torch.load(p, map_location="cpu", weights_only=False)
print("container:", type(ds).__name__)
print("keys:", list(ds.keys()))

for split in ("trainset", "valset", "testset"):
    part = ds[split]
    print(f"{split}: class={type(part).__name__}, len={len(part)}, "
          f"mode={getattr(part, 'mode', None)}, "
          f"has_get_weights={hasattr(part, '__get_weights__')}")
    for attr in ("data_in", "data_out", "weights_in"):
        value = getattr(part, attr, None)
        if value is not None:
            print(f"  {attr}: type={type(value).__name__}, len={len(value)}")
    if hasattr(part, "data_in") and len(part.data_in):
        first = part.data_in[0]
        if isinstance(first, dict):
            print("  first checkpoint keys:", list(first.keys())[:12])
            for key, value in list(first.items())[:4]:
                if torch.is_tensor(value):
                    print(f"    {key}: shape={tuple(value.shape)}, dtype={value.dtype}")

# Controlled extraction smoke test: test split only.
part = ds["testset"]
weights = part.__get_weights__()
print("TEST WEIGHTS:", tuple(weights.shape), weights.dtype,
      f"{weights.numel() * weights.element_size() / 1024**2:.2f} MiB")
assert weights.ndim == 2 and weights.dtype == torch.float32
del weights, part, ds
gc.collect()
print("SINGLE-SPLIT EXTRACTION PASS")
PY
```

This pickle contains trusted custom classes, so `weights_only=False` is necessary after the published checksum passes. Do not run this with other large jobs in WSL. If peak memory is close to the 7.6 GiB WSL limit or the process is killed, stop and send the log; do not retry by changing system memory settings blindly. The seed zoo is still only a compatibility probe, not yet the declared full D1 population.

The full D1 population choice remains to be checked against the pinned 2026 artifact: current raw inventory is 6,120 trial directories (2,560 fixed-hyperparameter seeds + 2,560 random-hyperparameter seeds + 1,000 uniform seeds), each with 51 checkpoints. The 2024 preprint's approximate 50,000 count and the current artifact's approximate 5,000 count are not yet reconciled. The current raw download script fetches all three zoos, but the compile entry point does not aggregate them and defaults to a non-existent `stl10` path. Any integration/aggregation adapter must live in this MLS repository; never patch the external upstream checkout for convenience.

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

The runner samples 6 training hosts (3 benign + 3 attacked) and a separate test subset from the remaining hosts. It trains/evaluates OSL at X=1 only. Record full stdout, elapsed time, memory use and generated CSV. If prohibitively slow or OOM, stop and report; do not advance to SRNet or full repeats.

The upstream runner's seed argument is not proof of deterministic TensorFlow/Python triplet sampling. Record all effective random seeds and repeatability limitations.

## Screenshot policy for this stage

No screenshot is required yet. Once the cached plots and the local synthetic GF check both pass, capture one relevant evidence screenshot showing actual shell commands and generated GF shape/output path. Keep synthetic diagnostics distinct from scientific figures and detector results.


### Legacy import namespace required by preprocessed GHRP pickle

The first verified preprocessed STL10 file serialized legacy module paths such as `checkpoints_to_datasets.dataset_base`. The installed editable package is available under `ghrp.checkpoints_to_datasets`, which alone does not satisfy those pickled module names.

Before loading the pickle, make the vendored GHRP package directory an additional import root in the active shell:

```bash
export UPSTREAM_DIR="$HOME/upstream/ModelXRay-a880e33"
export GHRP_LEGACY_ROOT="$UPSTREAM_DIR/external_code/ghrp/src/ghrp"
export PYTHONPATH="$GHRP_LEGACY_ROOT${PYTHONPATH:+:$PYTHONPATH}"

python - <<'PY'
import checkpoints_to_datasets.dataset_base as legacy
import ghrp.checkpoints_to_datasets.dataset_base as packaged
print("legacy:", legacy.__file__)
print("packaged:", packaged.__file__)
print("class:", legacy.ModelDatasetBase)
PY
```

This is an environment-only compatibility path; do not modify vendored or upstream source. If the import check passes, retry the one-file load/extract test. If it fails, stop and retain the traceback. The first unpickle attempt reached the missing class path with maximum RSS 733,128 KiB, so it was not killed by the WSL memory limit.
