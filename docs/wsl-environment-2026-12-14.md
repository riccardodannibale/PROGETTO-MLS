# WSL environment baseline — 2026-12-14

Captured from the user's WSL diagnostic output on 2026-12-14. This is a user-provided machine snapshot, not an independently executed environment probe by the assistant.

| Item | Observed value |
|---|---|
| WSL kernel | Linux 6.6.87.2-microsoft-standard-WSL2 |
| Distribution | Ubuntu 24.04.5 LTS (Noble) |
| Architecture | x86_64 |
| CPU | 12th Gen Intel Core i7-12650H |
| Logical CPUs | 16 |
| RAM visible in WSL | 7.6 GiB |
| RAM available at capture | 7.0 GiB |
| Swap | 2.0 GiB |
| Filesystem | 1,007 GiB total; 883 GiB available |
| NVIDIA tooling | `nvidia-smi` not found |
| Python resolved by shell | 3.12.3 at `/home/ricca/.venvs/volatility3/bin/python` |
| ML packages | NumPy, SciPy, pandas, scikit-learn, TensorFlow, Keras, PyTorch, torchvision, XGBoost, Pillow and scikit-image not installed in that interpreter |

## Consequences for E0

1. Do not install project dependencies into `~/.venvs/volatility3`; it belongs to another task.
2. Use a separate Python 3.11.9 environment, matching the interpreter version documented by the pinned Model X-Ray `SETUP.md`. TensorFlow 2.15's tested Linux builds target Python 3.9–3.11, not 3.12.
3. No NVIDIA GPU is visible in the supplied output. The first reproduction path must therefore be CPU-only. Do not install CUDA/TensorFlow GPU packages or assume GPU acceleration.
4. The upstream guide estimates OSL CNN can run on a single 8 GB GPU; the current machine does not expose a GPU. SRNet at 256×256 is documented upstream as requiring approximately 16 GB GPU memory and is not a sensible initial CPU target on this WSL allocation.
5. The 7.6 GiB memory limit makes full training potentially slow and memory-sensitive. Start with cached plots, a synthetic GF smoke check, and one reduced OSL/X-LSB run; only then decide whether the complete paper repetitions are feasible locally.
6. The upstream `download_zoos.sh` downloads both D1 and D5 archives (each several GB uncompressed). For E0's first stage, fetch only the three D1 STL10 archives. Do not download D5 unless Exp 4 is actually scheduled.

Re-run the diagnostic after changing WSL resource settings or installing a GPU driver, and store the new snapshot separately rather than overwriting this one.
