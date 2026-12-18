"""Download Sentinel-2 NDVI at the 42 CAF sensor locations with Google Earth Engine.

Produces two files in data/external/:
    CAF_NDVI_per_sensor.csv   name, date, mean   (NDVI per sensor per scene)
    ndvi_static.csv           name, mean         (average over all scenes;
                                                  this is the static NDVI node
                                                  feature used by notebook 1)

Source: Copernicus Sentinel-2 Level-1C (top-of-atmosphere reflectance), Earth
Engine collection COPERNICUS/S2_HARMONIZED. NDVI = (B8 - B4) / (B8 + B4).

How this was reconstructed
--------------------------
The original NDVI files were made in Earth Engine, but the script was not kept.
The settings below were recovered by comparing the original file with the
Sentinel-2 catalogue:
  * the 25 dates are tile 11TMM scenes from 2015-10-05 to 2016-12-28, and the
    clear scene on 2016-12-31 is absent, which matches Earth Engine's
    filterDate() treating the end date as exclusive;
  * the values are not single-pixel values, so they are means over a small
    buffer around each sensor;
  * the low NDVI peak (about 0.66 for winter wheat) fits Level-1C
    top-of-atmosphere data rather than atmospherically corrected Level-2A;
  * no per-pixel cloud mask was applied (snow gives negative NDVI in December);
    scenes were chosen with a scene-level cloud filter, and a scene with no
    data over the field (2016-07-24) still appears as empty rows.
The exact buffer radius and cloud threshold could not be recovered. Use
--compare with the original file to check a setting.

Requirements: pip install earthengine-api pandas
and an Earth Engine account with a Cloud project:
    earthengine authenticate

Usage:
    python scripts/make_sensor_locations.py          # once
    python scripts/download_sentinel2_ndvi.py --project YOUR_GCP_PROJECT
    python scripts/download_sentinel2_ndvi.py --project YOUR_GCP_PROJECT \
        --buffer 20 --max-cloud 40 --compare path/to/old/CAF_NDVI_per_sensor.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LOCATIONS = ROOT / "data" / "external" / "caf_sensor_locations.csv"
OUT_DIR = ROOT / "data" / "external"
COLLECTION = "COPERNICUS/S2_HARMONIZED"


def download(project, start, end, buffer_m, max_cloud):
    import ee  # imported here so --help works without earthengine-api installed

    ee.Initialize(project=project)
    sensors = pd.read_csv(LOCATIONS)
    points = ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(buffer_m),
                   {"name": r.name})
        for r in sensors.itertuples()
    ])

    images = (ee.ImageCollection(COLLECTION)
              .filterBounds(points.geometry())
              .filterDate(start, end)            # end date is exclusive
              .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_cloud)))

    def per_image(img):
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("ndvi")
        date = img.date().format("YYYY-MM-dd")
        stats = ndvi.reduceRegions(collection=points, reducer=ee.Reducer.mean(), scale=10)
        return stats.map(lambda f: f.set("date", date))

    features = images.map(per_image).flatten().getInfo()["features"]
    rows = [{"name": f["properties"]["name"],
             "date": f["properties"]["date"],
             "mean": f["properties"].get("mean", np.nan)} for f in features]
    df = pd.DataFrame(rows)
    # A date can have more than one image (overlapping granules): average them.
    return (df.groupby(["name", "date"], as_index=False)["mean"].mean()
              .sort_values(["date", "name"]).reset_index(drop=True))


def compare(new, old_path):
    old = pd.read_csv(old_path)
    print(f"\nDates: new {new['date'].nunique()}, old {old['date'].nunique()}")
    print("  only in new:", sorted(set(new["date"]) - set(old["date"])))
    print("  only in old:", sorted(set(old["date"]) - set(new["date"])))
    m = new.merge(old, on=["name", "date"], suffixes=("_new", "_old")).dropna()
    if m.empty:
        print("No overlapping values to compare.")
        return
    d = (m["mean_new"] - m["mean_old"]).abs()
    r = np.corrcoef(m["mean_new"], m["mean_old"])[0, 1]
    print(f"Values: {len(m)} pairs, correlation {r:.4f}, "
          f"mean |diff| {d.mean():.4f}, max |diff| {d.max():.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--project", required=True, help="Google Cloud project registered for Earth Engine")
    ap.add_argument("--start", default="2015-06-23", help="first date (Sentinel-2A data starts mid-2015)")
    ap.add_argument("--end", default="2016-12-31", help="exclusive end date")
    ap.add_argument("--buffer", type=float, default=20.0, help="radius in metres around each sensor")
    ap.add_argument("--max-cloud", type=float, default=40.0, help="scene CLOUDY_PIXEL_PERCENTAGE limit")
    ap.add_argument("--compare", type=Path, help="existing CAF_NDVI_per_sensor.csv to check against")
    args = ap.parse_args()

    if not LOCATIONS.exists():
        raise SystemExit("Run scripts/make_sensor_locations.py first.")

    per_sensor = download(args.project, args.start, args.end, args.buffer, args.max_cloud)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    per_sensor.to_csv(OUT_DIR / "CAF_NDVI_per_sensor.csv", index=False)
    static = per_sensor.groupby("name")["mean"].mean()   # NaN dates are skipped
    static.to_frame("mean").to_csv(OUT_DIR / "ndvi_static.csv")
    print(f"Wrote {len(per_sensor)} rows over {per_sensor['date'].nunique()} dates "
          f"and the static per-sensor mean to {OUT_DIR}")

    if args.compare:
        compare(per_sensor, args.compare)


if __name__ == "__main__":
    main()
