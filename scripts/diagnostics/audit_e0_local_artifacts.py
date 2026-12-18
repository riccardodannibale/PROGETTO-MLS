#!/usr/bin/env python3
"""Read-only inventory of local Model X-Ray E0 inputs.

Checks paths, sizes, and directory file counts only. Does not open checkpoints,
unpickle data, load NPY/HDF5 contents, run attacks, execute payloads or download.
"""
from __future__ import annotations
import json
import os
from pathlib import Path


def file_info(path: Path) -> dict:
    if not path.exists():
        return {"path": str(path), "exists": False}
    return {"path": str(path), "exists": True, "size_bytes": path.stat().st_size,
            "is_file": path.is_file()}


def dir_info(path: Path, pattern: str = "*") -> dict:
    if not path.is_dir():
        return {"path": str(path), "exists": False}
    items = [p for p in path.glob(pattern) if p.is_file()]
    return {"path": str(path), "exists": True, "matching_files": len(items),
            "sample_names": sorted(p.name for p in items)[:8]}


def main() -> int:
    ghrp = os.environ.get("MODELXRAY_GHRP_DIR")
    mal = os.environ.get("MODELXRAY_MALEFICNET_DIR")
    downloads = os.environ.get("MODELXRAY_MALEFICNET_DOWNLOADS")
    payloads = os.environ.get("MODELXRAY_MALEFICNET_PAYLOADS")
    payload = os.environ.get("MODELXRAY_PAYLOAD_FILE")
    report = {
        "purpose": "read-only existence/size inventory; no model/data files opened",
        "environment": {
            "MODELXRAY_GHRP_DIR": ghrp, "MODELXRAY_MALEFICNET_DIR": mal,
            "MODELXRAY_MALEFICNET_DOWNLOADS": downloads,
            "MODELXRAY_MALEFICNET_PAYLOADS": payloads,
            "MODELXRAY_PAYLOAD_FILE": payload,
        },
        "artifacts": {},
    }
    if ghrp:
        root = Path(ghrp).expanduser()
        report["artifacts"].update({
            "D1_STL10_weights": file_info(root / "stl10" / "weights.npy"),
            "D2_FamousSmall_HDF5": file_info(root / "famous_le_10m" / "mcwa.h5"),
            "D3_FamousLarge_HDF5": file_info(root / "famous_le_100m" / "mcwa.h5"),
        })
    else:
        report["artifacts"]["GHRP_root"] = {"exists": False, "reason": "MODELXRAY_GHRP_DIR unset"}
    if mal:
        root = Path(mal).expanduser()
        report["artifacts"].update({
            "D4_MaleficNet_GF50_images": file_info(root / "maleficnet_imgsgf50.npy"),
            "D4_MaleficNet_GF50_metadata": file_info(root / "maleficnet_metadatagf50.npy"),
        })
    else:
        report["artifacts"]["D4_root"] = {"exists": False, "reason": "MODELXRAY_MALEFICNET_DIR unset"}
    if downloads:
        report["artifacts"]["MaleficNet_checkpoints"] = dir_info(
            Path(downloads).expanduser() / "checkpoints", "*.pt")
    else:
        report["artifacts"]["MaleficNet_checkpoints"] = {
            "exists": False, "reason": "MODELXRAY_MALEFICNET_DOWNLOADS unset"}
    if payloads:
        report["artifacts"]["MaleficNet_payload_directory"] = dir_info(Path(payloads).expanduser())
    else:
        report["artifacts"]["MaleficNet_payload_directory"] = {
            "exists": False, "reason": "MODELXRAY_MALEFICNET_PAYLOADS unset"}
    if payload:
        report["artifacts"]["XLSB_payload"] = file_info(Path(payload).expanduser())
    else:
        report["artifacts"]["XLSB_payload"] = {
            "exists": False, "reason": "MODELXRAY_PAYLOAD_FILE unset; upstream default is random pseudo-payload"}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
