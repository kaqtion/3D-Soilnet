"""Download the Cook Agronomy Farm (CAF) sensor network dataset.

Source: Gasch, C. & Brown, D. (2017). Data from: A field-scale sensor network
data set for monitoring and modeling the spatial and temporal variation of soil
moisture in a dryland agricultural field. Ag Data Commons (USDA).
https://doi.org/10.15482/USDA.ADC/1349683   Licence: U.S. Public Domain.

Contents used by notebook 1:
    caf_sensors/Hourly/CAF*.txt   hourly soil water content and temperature,
                                  42 locations x 5 depths (Decagon 5TE / ECH2O-TE)
    QC/Flags/*.txt                quality-control flags (missing, range, spikes, breaks)
    CAF_sensors.shp               sensor locations (NAD83 / UTM 11N)
    CAF_DEM.tif                   digital elevation model
    CAF_Spring_ECa.tif, CAF_Fall_ECa.tif   apparent electrical conductivity surveys
    CAF_ParticleSize.txt, CAF_BulkDensity.txt   soil texture and bulk density by depth

The zip is saved to data/raw/ and unpacked to data/raw/CAF_Sensor_Dataset_2/.

Usage:
    python scripts/download_caf.py
"""
import hashlib
import json
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ARTICLE_API = "https://api.figshare.com/v2/articles/24852273"   # Ag Data Commons record
LANDING_PAGE = "https://doi.org/10.15482/USDA.ADC/1349683"
ZIP_NAME = "CAF_Sensor_Dataset_2.zip"
EXPECTED = ["caf_sensors/Hourly", "QC/Flags", "CAF_sensors.shp", "CAF_DEM.tif",
            "CAF_Spring_ECa.tif", "CAF_Fall_ECa.tif", "CAF_ParticleSize.txt",
            "CAF_BulkDensity.txt"]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_dataset_root(base):
    """Return the folder that holds caf_sensors/ (the zip may add a top-level folder)."""
    for p in [base, *base.rglob("*")]:
        if p.is_dir() and (p / "caf_sensors").is_dir():
            return p
    return None


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(ARTICLE_API, timeout=60) as r:
        record = json.load(r)
    entry = next(f for f in record["files"] if f["name"] == ZIP_NAME)
    zip_path = RAW / ZIP_NAME

    if zip_path.exists() and md5(zip_path) == entry["computed_md5"]:
        print(f"{ZIP_NAME} already downloaded and verified.")
    else:
        print(f"Downloading {ZIP_NAME} ({entry['size'] / 1e6:.1f} MB) ...")
        try:
            urllib.request.urlretrieve(entry["download_url"], zip_path)
        except OSError as e:
            zip_path.unlink(missing_ok=True)
            raise SystemExit(
                f"Download failed ({e}).\n"
                f"Download {ZIP_NAME} in a browser from {LANDING_PAGE}\n"
                f"save it as {zip_path}, then run this script again to verify and unpack it.")
        if md5(zip_path) != entry["computed_md5"]:
            raise SystemExit("Checksum mismatch: the download is incomplete or changed.")
        print("Checksum OK.")

    target = RAW / "CAF_Sensor_Dataset_2"
    with zipfile.ZipFile(zip_path) as z:
        for member in z.namelist():   # refuse paths that would escape the target folder
            if not (target / member).resolve().is_relative_to(target.resolve()):
                raise SystemExit(f"Unsafe path in archive: {member}")
        z.extractall(target)

    root = find_dataset_root(target)
    if root is None:
        raise SystemExit("Could not find caf_sensors/ in the archive.")
    missing = [p for p in EXPECTED if not (root / p).exists()]
    print(f"Dataset unpacked to {root}")
    print("All expected files present." if not missing else f"Missing: {missing}")


if __name__ == "__main__":
    main()
