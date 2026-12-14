#!/usr/bin/env bash
# Read-only WSL diagnostic. Does not install packages or alter system settings.
set +e

echo "=== WSL / Linux environment ==="
date -Is 2>/dev/null || date
uname -a
if [ -r /etc/os-release ]; then
  cat /etc/os-release
fi

echo
echo "=== CPU ==="
command -v nproc >/dev/null 2>&1 && nproc
command -v lscpu >/dev/null 2>&1 && lscpu | grep -E '^(Architecture|Model name|CPU\(s\)|Thread|Core|Socket|CPU MHz):' | head -n 12

echo
echo "=== RAM and disk ==="
command -v free >/dev/null 2>&1 && free -h
df -h "$HOME" 2>/dev/null

echo
echo "=== NVIDIA GPU ==="
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi
else
  echo "nvidia-smi not found (GPU may be unavailable to this WSL distribution)."
fi

echo
echo "=== Python interpreters ==="
for candidate in python python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    "$candidate" --version
    "$candidate" - <<'PY'
import importlib.util
import platform
import sys

print("executable:", sys.executable)
print("platform:", platform.platform())
for name in ("numpy", "scipy", "pandas", "sklearn", "tensorflow", "keras", "torch", "torchvision", "xgboost", "PIL", "skimage"):
    spec = importlib.util.find_spec(name)
    print(f"{name}: {'installed' if spec else 'not installed'}")

try:
    import torch
    print("torch version:", torch.__version__)
    print("torch CUDA available:", torch.cuda.is_available())
    print("torch CUDA build:", torch.version.cuda)
    if torch.cuda.is_available():
        print("torch GPU:", torch.cuda.get_device_name(0))
        print("torch GPU memory (bytes):", torch.cuda.get_device_properties(0).total_memory)
except Exception as exc:
    print("torch import/check:", type(exc).__name__, str(exc))

try:
    import tensorflow as tf
    print("tensorflow version:", tf.__version__)
    print("tensorflow GPUs:", tf.config.list_physical_devices("GPU"))
except Exception as exc:
    print("tensorflow import/check:", type(exc).__name__, str(exc))
PY
  fi
done

echo
echo "=== End of diagnostic ==="
