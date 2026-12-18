"""Repository paths used by every notebook and script.

All paths are relative to the repository root, so the project runs from any
location. Notebooks find this module by walking up from their own folder.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data"
RAW = DATA / "raw"
EXTERNAL = DATA / "external"             # DAYMET, Sentinel-2 NDVI, sensor locations
PROCESSED = DATA / "processed"           # written by notebooks 01 and 02

RESULTS = ROOT / "results"
RESULTS_MAIN = RESULTS / "main"
RESULTS_ABLATION = RESULTS / "ablation"
RESULTS_EXPERIMENTS = RESULTS / "experiments"
FIGURES = ROOT / "figures"
CHECKPOINTS = ROOT / "checkpoints"


def _find_caf_root():
    """Folder holding caf_sensors/ inside the unpacked CAF zip (it may be nested)."""
    base = RAW / "CAF_Sensor_Dataset_2"     # unpacked by scripts/download_caf.py
    for p in [base, *sorted(base.glob("*")), *sorted(base.glob("*/*"))]:
        if (p / "caf_sensors").is_dir():
            return p
    return base


RAW_CAF = _find_caf_root()

for _d in (PROCESSED, RESULTS_MAIN, RESULTS_ABLATION, RESULTS_EXPERIMENTS, FIGURES, CHECKPOINTS):
    _d.mkdir(parents=True, exist_ok=True)
