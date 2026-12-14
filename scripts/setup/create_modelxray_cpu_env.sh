#!/usr/bin/env bash
set -euo pipefail

UPSTREAM_DIR="${MODELXRAY_UPSTREAM_DIR:-$HOME/upstream/ModelXRay-a880e33}"
VENV="${MODELXRAY_VENV:-$HOME/.venvs/modelxray-cpu}"
EXPECTED_COMMIT="a880e332f556fc71faf8d3753931005d5d019339"

if ! command -v uv >/dev/null 2>&1; then
  echo "ERROR: uv is not installed or not on PATH. See docs/wsl-cpu-setup.md." >&2
  exit 1
fi
if [ ! -d "$UPSTREAM_DIR/.git" ]; then
  echo "ERROR: upstream checkout not found at $UPSTREAM_DIR" >&2
  exit 1
fi
ACTUAL_COMMIT="$(git -C "$UPSTREAM_DIR" rev-parse HEAD)"
if [ "$ACTUAL_COMMIT" != "$EXPECTED_COMMIT" ]; then
  echo "ERROR: wrong upstream commit: $ACTUAL_COMMIT" >&2
  exit 1
fi
if [ -n "$(git -C "$UPSTREAM_DIR" status --porcelain)" ]; then
  echo "ERROR: upstream checkout is modified; refusing to install from it." >&2
  exit 1
fi

echo "[1/6] Installing managed CPython 3.11.9 via uv"
uv python install 3.11.9

echo "[2/6] Reusing or creating isolated venv at $VENV"
if [ -x "$VENV/bin/python" ]; then
  EXISTING_VERSION="$("$VENV/bin/python" -c 'import platform; print(platform.python_version())')"
  if [ "$EXISTING_VERSION" != "3.11.9" ]; then
    echo "ERROR: existing venv uses Python $EXISTING_VERSION, expected 3.11.9: $VENV" >&2
    exit 1
  fi
  echo "Reusing existing Python $EXISTING_VERSION environment."
elif [ -e "$VENV" ]; then
  echo "ERROR: target path exists but is not a usable venv: $VENV" >&2
  exit 1
else
  mkdir -p "$(dirname "$VENV")"
  uv venv --python 3.11.9 "$VENV"
fi

echo "[3/6] Installing pinned non-framework requirements from upstream"
TMP_REQ="$(mktemp)"
trap 'rm -f "$TMP_REQ"' EXIT
grep -Ev '^(tensorflow|torch|torchvision|torchaudio|keras)==' "$UPSTREAM_DIR/requirements.txt" > "$TMP_REQ"
uv pip install --python "$VENV/bin/python" --upgrade pip wheel
uv pip install --python "$VENV/bin/python" -r "$TMP_REQ"

echo "[4/6] Installing TensorFlow CPU 2.15.1 + Keras 2.15.0"
uv pip install --python "$VENV/bin/python" "tensorflow-cpu==2.15.1" "keras==2.15.0"

echo "[5/6] Installing official PyTorch 2.4.0 CPU wheels"
uv pip install --python "$VENV/bin/python" \
  "torch==2.4.0" "torchvision==0.19.0" "torchaudio==2.4.0" \
  --index-url https://download.pytorch.org/whl/cpu

echo "[6/6] Installing vendored GHRP package in editable mode (external checkout only)"
# The upstream artifact vendors GHRP source under external_code/ghrp but omits
# the nested .git metadata. Its setup.py uses setuptools-scm, so version
# inference otherwise fails. This environment variable supplies packaging
# metadata only; it does not modify any source file or runtime behavior.
SETUPTOOLS_SCM_PRETEND_VERSION_FOR_NEURIPS_2022_GENERATIVE_HYPER_REPRESENTATIONS=0.0.0 \
  uv pip install --python "$VENV/bin/python" -e "$UPSTREAM_DIR/external_code/ghrp"

# Install Model X-Ray after GHRP, keeping both editable installs outside this repo.
uv pip install --python "$VENV/bin/python" -e "$UPSTREAM_DIR"

echo
echo "=== Dependency consistency ==="
uv pip check --python "$VENV/bin/python"

echo
echo "=== Import / device verification ==="
"$VENV/bin/python" - <<'PY'
import sys
import tensorflow as tf
import torch
import ghrp
import model_xray

print("Python:", sys.version)
print("TensorFlow:", tf.__version__)
print("TensorFlow GPUs:", tf.config.list_physical_devices("GPU"))
print("PyTorch:", torch.__version__)
print("PyTorch CUDA available:", torch.cuda.is_available())
print("GHRP package:", ghrp.__file__)
print("Model X-Ray package:", model_xray.__file__)

assert sys.version_info[:2] == (3, 11), "Expected Python 3.11"
assert tf.__version__.startswith("2.15."), "Expected TensorFlow 2.15.x"
assert torch.__version__.startswith("2.4."), "Expected PyTorch 2.4.x"
assert not torch.cuda.is_available(), "This recipe is CPU-only; CUDA unexpectedly available"
PY

echo
echo "Environment ready: $VENV"
echo "Activate with: source \"$VENV/bin/activate\""
