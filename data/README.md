# Data

Every input to 3D-SoilNet, where it comes from, and how it is used.

| Folder | Tracked in git | Contents |
|---|---|---|
| `raw/` | no | The Cook Agronomy Farm download (`scripts/download_caf.py`) |
| `external/` | yes | Weather, NDVI and sensor locations (small, freely licensed) |
| `processed/` | no | Tables and the graph written by notebooks 01 and 02 |

## 1. Cook Agronomy Farm sensor network (`raw/`)

* **What:** hourly volumetric water content (VWC) and soil temperature at 42 stations × 5 depths
  (30, 60, 90, 120, 150 cm), April 2007 onwards, measured with Decagon 5TE / ECH2O-TE sensors.
  The download also includes quality-control flags, sensor locations, a digital elevation model,
  spring and fall apparent electrical conductivity (ECa) surveys, and soil particle size and bulk density by depth.
* **Source:** Gasch, C. & Brown, D. (2017). *Data from: A field-scale sensor network data set for monitoring
  and modeling the spatial and temporal variation of soil moisture in a dryland agricultural field.*
  Ag Data Commons, USDA. https://doi.org/10.15482/USDA.ADC/1349683
* **Licence:** U.S. Public Domain.
* **Get it:** `python scripts/download_caf.py` downloads `CAF_Sensor_Dataset_2.zip` (39 MB), checks its
  checksum and unpacks it to `raw/CAF_Sensor_Dataset_2/`. If the download is blocked on your network, save the
  zip from the DOI page into `raw/` and run the script again to check and unpack it.

| File in the download | Used in notebook 01 for |
|---|---|
| `caf_sensors/Hourly/CAF*.txt` | VWC targets (all depths) and soil temperature |
| `QC/Flags/*.txt` | Removing flagged readings (missing, range, spikes, breaks) |
| `CAF_sensors.shp` | Sensor coordinates (NAD83 / UTM 11N) |
| `CAF_DEM.tif` | Elevation node feature |
| `CAF_Spring_ECa.tif`, `CAF_Fall_ECa.tif` | ECa node features |
| `CAF_ParticleSize.txt`, `CAF_BulkDensity.txt` | Depth-specific sand, clay, silt and bulk density |

## 2. DAYMET weather (`external/CAF_DAYMET_weather_2007_2016.csv.gz`)

* **What:** daily precipitation (mm), maximum and minimum temperature (°C), vapour pressure (Pa),
  shortwave radiation (W/m²) and day length (s) at each sensor location, 2007–2016.
  Daymet years have 365 days (31 December is dropped in leap years), giving 3,650 dates.
* **Source:** Daymet V4, NASA ORNL DAAC. https://doi.org/10.3334/ORNLDAAC/2129
* **Made by:** `python scripts/download_daymet.py` (Daymet single-pixel service, no account needed).
  Re-running the script reproduces the included file exactly (all 153,300 values agree to within rounding).
* **Used in:** notebook 03. Precipitation, maximum temperature and vapour pressure are z-scored on the
  training years and combined into the daily atmosphere-node signal.
* **Note:** Daymet is a 1 km grid, so the 42 sensors fall in only two Daymet cells.

## 3. Sentinel-2 NDVI (`external/CAF_NDVI_per_sensor.csv`, `external/ndvi_static.csv`)

* **What:** NDVI = (B8 − B4) / (B8 + B4) averaged over a small buffer around each sensor, for 25 Sentinel-2
  scenes (tile 11TMM) from 2015-10-05 to 2016-12-28. `ndvi_static.csv` is the per-sensor mean over those scenes
  and is the NDVI node feature. One scene (2016-07-24) has no data over the field and is left empty.
* **Source:** Copernicus Sentinel-2 Level-1C, Google Earth Engine collection `COPERNICUS/S2_HARMONIZED`.
* **Made by:** `python scripts/download_sentinel2_ndvi.py --project YOUR_GEE_PROJECT` (needs a free Earth Engine
  account). The original export script was not kept; this script was rebuilt by matching the original file
  against the Sentinel-2 catalogue (same tile, dates and processing level). The buffer radius and cloud
  threshold are adjustable, and `--compare` checks a new download against the included file.
* **Used in:** notebook 01 (static NDVI feature).
* **Note:** Sentinel-2 starts in mid-2015, so this feature comes from imagery that overlaps the test period
  (January 2015 – June 2016), not from the training years.

## 4. Sensor locations (`external/caf_sensor_locations.csv`)

Station name, UTM easting/northing (from `CAF_sensors.shp`) and latitude/longitude.
Made by `python scripts/make_sensor_locations.py`; used by the weather and NDVI download scripts.

## Processed files (`processed/`, made by the notebooks)

| File | Made by | Used by |
|---|---|---|
| `moisture_{train,val,test}_alldepths.csv` | 01 | 02, 03 |
| `moisture_{train,val,test}.csv` (30 cm only) | 01 | 02, 03 |
| `soil_nodes.csv`, `X_features.npy`, `X_raw.npy` | 01 | 02, 03 |
| `moisture_correlation.csv` | 01 | 02 |
| `graph.pkl`, `X_full.npy` | 02 | 03 |

Splits are chronological: train 2007-04-20 – 2013-12-31, validation 2014, test 2015-01-01 – 2016-06-16.
