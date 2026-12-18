"""Write data/external/caf_sensor_locations.csv (sensor, UTM easting/northing, lat/lon).

The UTM coordinates are the CAF sensor positions from CAF_sensors.shp in the
Cook Agronomy Farm dataset (NAD83 / UTM zone 11N, EPSG:26911). They are the
same values hard-coded in notebooks 1 and 3. Latitude/longitude are needed by
the DAYMET and Sentinel-2 download scripts.

Uses pyproj when it is installed; otherwise falls back to the standard inverse
transverse-Mercator series, which is accurate to well under a metre here.

Usage:
    python scripts/make_sensor_locations.py
"""
from math import atan, cos, degrees, radians, sin, sqrt, tan
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "external" / "caf_sensor_locations.csv"

# EPSG:26911 coordinates (metres) for the 42 CAF sensor locations.
UTM_11N = {
    "CAF003": (493384.052147, 5180585.318461), "CAF007": (493512.052138, 5180567.318466),
    "CAF009": (493576.052133, 5180572.318467), "CAF019": (493248.052157, 5180589.318457),
    "CAF031": (493629.052128, 5180611.318466), "CAF033": (493693.052124, 5180609.318468),
    "CAF035": (493757.052120, 5180591.318471), "CAF061": (493832.052113, 5180625.318470),
    "CAF067": (494025.052099, 5180638.318474), "CAF075": (493490.052137, 5180677.318457),
    "CAF079": (493617.052128, 5180674.318461), "CAF095": (493278.052152, 5180688.318451),
    "CAF119": (494046.052095, 5180698.318470), "CAF125": (493402.052142, 5180744.318450),
    "CAF129": (493530.052133, 5180726.318455), "CAF133": (493657.052123, 5180729.318458),
    "CAF135": (493721.052118, 5180741.318459), "CAF139": (493850.052109, 5180718.318464),
    "CAF141": (493913.052104, 5180744.318463), "CAF163": (493799.052112, 5180766.318459),
    "CAF173": (494118.052089, 5180751.318468), "CAF197": (494069.052091, 5180786.318464),
    "CAF201": (493417.052138, 5180834.318444), "CAF205": (493545.052129, 5180831.318447),
    "CAF209": (493673.052119, 5180832.318451), "CAF215": (493861.052105, 5180843.318455),
    "CAF217": (493928.052101, 5180835.318457), "CAF231": (493603.052124, 5180857.318447),
    "CAF237": (493800.052109, 5180859.318452), "CAF245": (494052.052091, 5180860.318458),
    "CAF275": (493562.052125, 5180928.318441), "CAF308": (493820.052105, 5180955.318445),
    "CAF310": (493887.052100, 5180970.318446), "CAF312": (493948.052096, 5180965.318448),
    "CAF314": (494014.052091, 5180955.318450), "CAF316": (494078.052086, 5180949.318453),
    "CAF349": (493574.052122, 5181022.318434), "CAF351": (493639.052117, 5181023.318436),
    "CAF357": (493829.052103, 5181020.318441), "CAF377": (493768.052107, 5181033.318438),
    "CAF397": (493691.052111, 5181086.318432), "CAF401": (493819.052102, 5181084.318436),
}


def utm_to_latlon(easting, northing, zone=11):
    """Inverse transverse Mercator on the GRS80 ellipsoid (northern hemisphere)."""
    a, f, k0 = 6378137.0, 1 / 298.257222101, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    e1 = (1 - sqrt(1 - e2)) / (1 + sqrt(1 - e2))
    x, m = easting - 500000.0, northing / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1**3 / 32) * sin(2 * mu)
            + (21 * e1**2 / 16 - 55 * e1**4 / 32) * sin(4 * mu)
            + (151 * e1**3 / 96) * sin(6 * mu)
            + (1097 * e1**4 / 512) * sin(8 * mu))
    n1 = a / sqrt(1 - e2 * sin(phi1) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * sin(phi1) ** 2) ** 1.5
    t1, c1 = tan(phi1) ** 2, ep2 * cos(phi1) ** 2
    d = x / (n1 * k0)
    lat = phi1 - (n1 * tan(phi1) / r1) * (
        d**2 / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * ep2) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * ep2 - 3 * c1**2) * d**6 / 720)
    lon = radians(zone * 6 - 183) + (
        d - (1 + 2 * t1 + c1) * d**3 / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * ep2 + 24 * t1**2) * d**5 / 120) / cos(phi1)
    return degrees(lat), degrees(lon)


def main():
    try:
        from pyproj import Transformer
        tf = Transformer.from_crs("EPSG:26911", "EPSG:4326", always_xy=True)
        convert = lambda e, n: tuple(reversed(tf.transform(e, n)))
        method = "pyproj"
    except ImportError:
        convert, method = utm_to_latlon, "built-in inverse UTM"

    rows = []
    for name, (e, n) in UTM_11N.items():
        lat, lon = convert(e, n)
        rows.append({"name": name, "easting": e, "northing": n,
                     "lat": round(lat, 7), "lon": round(lon, 7)})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"Wrote {len(rows)} sensor locations to {OUT} ({method})")


if __name__ == "__main__":
    main()
