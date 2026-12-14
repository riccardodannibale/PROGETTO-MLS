# External research code

## Model X-Ray — pinned upstream checkout

**Canonical upstream:** https://github.com/danigil/ModelXRay  
**Pinned revision:** `rev` branch at commit `a880e332f556fc71faf8d3753931005d5d019339`  
**License declared upstream:** CC BY-NC-ND 4.0  
**Local WSL checkout used for this project:** `$HOME/upstream/ModelXRay-a880e33`

This folder is a provenance pointer, not a vendored copy, Git submodule, fork, or modified distribution. The official checkout remains outside this repository and must stay unmodified. Keep it detached at the pinned commit for the E0 replication. The local verification script checks the remote, commit, and license marker:

```bash
bash scripts/diagnostics/verify_modelxray_checkout.sh
```

The exact provenance is also recorded in [modelxray.lock.json](modelxray.lock.json). If a newer upstream revision is needed later, create a new, explicit reproduction condition and record its full commit SHA; do not silently move this pin.

The upstream project declares CC BY-NC-ND 4.0. This project's MIT license does not grant additional rights over upstream materials. Do not copy upstream source files, modify and redistribute them, or vendor them here without an appropriate rights review.
