## 11. WSL installation note (2026-12-14)

The user installed the CPU environment successfully through TensorFlow 2.15.1 and PyTorch 2.4.0+cpu. The first run of the setup script then failed only at installing the vendored GHRP package: its `setup.py` uses `setuptools-scm`, but the vendor subdirectory has no independent Git metadata. The script originally also aborted on a second invocation because the venv already existed.

A fix is committed after this audit: the environment setup script reuses a verified Python 3.11.9 venv and supplies a setuptools-scm pretend version for GHRP packaging metadata. The user's first TensorFlow/PyTorch import check and `uv pip check` passed. The upstream cached plotting scripts generated all five expected PNGs; this is a plot-only check, not an experiment. The upstream GF implementation ran on 10,000 synthetic float32 values and returned a 200×200 uint8 image; this is an implementation smoke test, not an experiment.

No GHRP import, D1 download, D1 compilation, or OSL training has yet been reported as successful.
