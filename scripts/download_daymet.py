"""Download DAYMET daily weather for the 42 CAF sensor locations.

Source: Daymet V4 (1 km daily surface weather over North America), NASA ORNL DAAC,
via the Daymet single-pixel web service. No account is needed.
    https://daymet.ornl.gov/single-pixel/
Citation: Thornton, M.M. et al. Daymet: Daily Surface Weather Data on a 1-km Grid
for North America, Version 4 R1. ORNL DAAC. https://doi.org/10.3334/ORNLDAAC/2129

Output: data/external/CAF_DAYMET_weather_2007_2016.csv.gz (gzipped CSV) with columns
    name, date, prcp, tmax, tmin, vp, srad, dayl
    prcp mm/day | tmax, tmin deg C | vp Pa | srad W/m^2 | dayl s
This is the file notebook 3 reads for the atmosphere boundary nodes.

Daymet years are 365 days long: in leap years 31 December is left out, so
2007-2016 gives 3,650 dates. Because Daymet is a 1 km grid and the farm is
about 900 m x 500 m, the 42 sensors fall in only a couple of Daymet cells.

Usage:
    python scripts/make_sensor_locations.py      # once, creates the lat/lon file
    python scripts/download_daymet.py
    python scripts/download_daymet.py --compare path/to/old_CAF_DAYMET.csv
"""
import argparse
import io
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
LOCATIONS = ROOT / "data" / "external" / "caf_sensor_locations.csv"
OUT = ROOT / "data" / "external" / "CAF_DAYMET_weather_2007_2016.csv.gz"
API = "https://daymet.ornl.gov/single-pixel/api/data"
VARS = ["dayl", "prcp", "srad", "tmax", "tmin", "vp"]
COLUMNS = ["name", "date", "prcp", "tmax", "tmin", "vp", "srad", "dayl"]


def fetch_point(lat, lon, start, end, retries=4):
    params = {"lat": lat, "lon": lon, "vars": ",".join(VARS),
              "start": start, "end": end, "format": "csv"}
    for attempt in range(retries):
        try:
            r = requests.get(API, params=params, timeout=120)
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(5 * (attempt + 1))
    # The response starts with metadata lines; the table begins at "year,yday,...".
    text = r.text
    df = pd.read_csv(io.StringIO(text[text.index("year,yday"):]))
    df.columns = [c.split(" ")[0] for c in df.columns]   # "prcp (mm/day)" -> "prcp"
    df["date"] = (pd.to_datetime(df["year"].astype(str) + "-01-01")
                  + pd.to_timedelta(df["yday"] - 1, unit="D"))
    return df[["date"] + VARS]


def compare(new, old_path):
    old = pd.read_csv(old_path, parse_dates=["date"])
    m = new.merge(old, on=["name", "date"], suffixes=("_new", "_old"))
    print(f"\nCompared with {old_path}: {len(m):,} matching rows "
          f"(new {len(new):,}, old {len(old):,})")
    for v in ["prcp", "tmax", "tmin", "vp", "srad", "dayl"]:
        diff = (m[f"{v}_new"] - m[f"{v}_old"]).abs()
        print(f"  {v:5s} max |diff| = {diff.max():.4f}   rows differing by >0.01: {(diff > 0.01).sum()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", default="2007-01-01")
    ap.add_argument("--end", default="2016-12-31")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--compare", type=Path, help="existing CSV to check the download against")
    args = ap.parse_args()

    if not LOCATIONS.exists():
        raise SystemExit("Run scripts/make_sensor_locations.py first.")
    sensors = pd.read_csv(LOCATIONS)

    frames = []
    for i, s in sensors.iterrows():
        print(f"[{i + 1:2d}/{len(sensors)}] {s['name']} ({s['lat']:.5f}, {s['lon']:.5f})")
        df = fetch_point(s["lat"], s["lon"], args.start, args.end)
        df.insert(0, "name", s["name"])
        frames.append(df)
        time.sleep(0.5)   # be polite to the service

    out = pd.concat(frames)[COLUMNS].sort_values(["date", "name"]).reset_index(drop=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False, date_format="%Y-%m-%d")
    print(f"\nWrote {len(out):,} rows ({out['date'].nunique()} dates x "
          f"{out['name'].nunique()} sensors) to {args.out}")

    if args.compare:
        compare(out, args.compare)


if __name__ == "__main__":
    main()
