# 3D-SoilNet

**Reconstructing soil moisture across space *and* depth from a sparse sensor network with a graph attention network.**

3D-SoilNet turns the 42-station, 5-depth soil sensor network at the Cook Agronomy Farm (Pullman, WA) into a
heterogeneous 3D graph and trains a small GATv2 model (~21k parameters) to fill in missing readings.
It is tested on two problems:

* **Task A, sensor dropout:** whole stations go offline. Reconstruct all five depths at the missing stations.
* **Task B, depth completion:** two depth layers are missing at every station. Reconstruct them from the other three.

<p align="center"><img src="figures/fig2_graph_topology.png" width="85%" alt="3D graph topology"></p>

## Results

All numbers are RMSE in m³/m³ (lower is better) on held-out test days, averaged over 5 random masks
per sparsity level. Best per row in bold. Source: [`results/main/`](results/main).

### Task A: sensor dropout

| Sensors masked | 3D-SoilNet | 2D-GNN | Regression Kriging | Ordinary Kriging | IDW | HistGB* | Random Forest* | Nearest neighbour | 3D-SoilNet R² |
|---|---|---|---|---|---|---|---|---|---|
| 5 (12%) | **0.0597** | 0.0602 | 0.0764 | 0.0752 | 0.0790 | 0.0900 | 0.0958 | 0.1085 | 0.35 |
| 10 (24%) | **0.0640** | 0.0673 | 0.0715 | 0.0756 | 0.0776 | 0.0881 | 0.0862 | 0.1039 | 0.27 |
| 15 (36%) | **0.0641** | 0.0667 | 0.0766 | 0.0772 | 0.0769 | 0.0899 | 0.0918 | 0.0982 | 0.30 |
| 20 (48%) | **0.0688** | 0.0726 | 0.0756 | 0.0826 | 0.0818 | 0.0855 | 0.0860 | 0.0994 | 0.30 |
| 25 (60%) | **0.0709** | 0.0756 | 0.0755 | 0.0821 | 0.0821 | 0.0847 | 0.0853 | 0.1013 | 0.20 |

\* Covariate-only models: static site features + day of year, no same-day sensor readings.

3D-SoilNet is best at every sparsity level, and the gap to the horizontal-only **2D-GNN** (same
architecture without vertical or boundary edges) grows from 0.8% to 6.2% as more stations are removed.
At 60% dropout, Regression Kriging is close behind (0.0755 vs 0.0709).

<p align="center"><img src="figures/fig4_taskA_rmse_vs_maskrate.png" width="95%" alt="Task A RMSE, MAE and R2 versus mask rate"></p>

### Task B: depth completion

| Configuration (masked depths) | Depth | 3D-SoilNet | 2D-GNN | Linear interpolation | 3D-SoilNet R² |
|---|---|---|---|---|---|
| middle (90+120 cm) | 90 cm | 0.0661 | 0.0894 | **0.0652** | 0.30 |
| middle (90+120 cm) | 120 cm | **0.0666** | 0.0817 | 0.0783 | 0.37 |
| alternating (60+120 cm) | 60 cm | **0.0535** | 0.0931 | 0.0559 | 0.06 |
| alternating (60+120 cm) | 120 cm | **0.0585** | 0.0817 | 0.0679 | 0.52 |
| deep (120+150 cm) | 120 cm | **0.0623** | 0.0817 | 0.0761 | 0.45 |
| deep (120+150 cm) | 150 cm | 0.0959 | 0.0914 | **0.0845** | −0.19 |

Vertical edges help most at 120 cm. The model is **worst at 150 cm when it is the deepest missing layer**:
it has to extrapolate through a masked 120 cm node, and the static bedrock boundary pulls predictions down.
There, linear extrapolation from the profile is better.

### Ablation

Graph variants tried before settling on the final model (full table: [`results/ablation/ablation_table.csv`](results/ablation/ablation_table.csv)).

| Run | Change | Task A, 25 masked | Task B, 150 cm (deep) |
|---|---|---|---|
| 1 | Undirected vertical edges, 7 edge attributes | 0.0705 | 0.0955 |
| 2 | Directed vertical edges (down / up) | 0.0721 | **0.0863** |
| 3 | + saturated hydraulic conductivity (Ksat) on horizontal edges, 8 attributes† | 0.0690 | 0.0986 |
| 4 | Directed vertical + Ksat on horizontal edges† | **0.0687** | 0.0979 |
| 5 | Directed vertical + atmosphere/bedrock boundary nodes (**final model**) | 0.0709 | 0.0959 |
| – | 2D-GNN, horizontal edges only | 0.0756 | 0.0914 |

† Runs 3 and 4 were saved with near-identical descriptions; the exact difference between them was not recorded.

Run 5 was kept because it beats its 2D-GNN baseline at all five sparsity levels and its boundary nodes give
a clear place to inject weather forcing. Runs 3 and 4 have slightly lower RMSE at 25 masked sensors but
fall behind their own 2D baseline at 20–25 masked sensors.

## How it works

**Graph** ([`02_graph_construction.ipynb`](notebooks/02_graph_construction.ipynb)): 294 nodes and 2,382 edges.

| Node type | Count | Role |
|---|---|---|
| Sensor-depth | 210 (42 × 5) | Soil moisture at 30, 60, 90, 120, 150 cm |
| Atmosphere | 42 | Daily weather forcing, connected to each 30 cm node |
| Bedrock | 42 | Static drainage boundary (value 0), connected to each 150 cm node in both directions |

| Edge type | Count | Connects |
|---|---|---|
| Horizontal | 1,920 | Same depth, every pair of stations within 200 m |
| Vertical | 336 | Adjacent depths at a station, downward and upward |
| Boundary | 126 | Atmosphere → 30 cm, 150 cm ↔ bedrock |

Each edge has 7 attributes: distance weight exp(−d / 300 m), soil-texture cosine similarity, elevation
weight 1 / (1 + |Δz|), training-period moisture correlation, a combined weight
(0.4·distance + 0.3·soil + 0.15·elevation + 0.15·correlation), edge type, and depth information.
Adjacent depths are strongly correlated (mean Pearson r = 0.73–0.76), which is why vertical edges help.

**Node features:** 11 static features (sand, clay, silt, bulk density, elevation, spring and fall ECa,
NDVI, normalised depth, easting, northing), plus two dynamic channels: normalised VWC (0 when masked) and an
observed/masked flag. Atmosphere nodes receive a daily signal `0.5·prcp + 0.3·tmax + 0.2·vp` from
DAYMET, using z-scores fitted on the training years.

**Model** ([`03_train_evaluate.ipynb`](notebooks/03_train_evaluate.ipynb)): linear input projection →
GATv2 (4 heads × 16) → GATv2 (1 head × 64), both with edge attributes, residual connections and LayerNorm
→ 2-layer MLP readout. 21,057 parameters.

**Training:** masked-node MSE, AdamW (lr 3·10⁻⁴, weight decay 10⁻⁵), cosine schedule, 150 epochs × 40
daily snapshots, gradient clipping 1.0, seed 42. Task A and Task B batches alternate. Curriculum masking:
5–12 stations masked in epochs 1–50, 8–20 in 51–100, 10–28 in 101–150. Best checkpoint chosen on validation MSE.

**Data split** (chronological): train Apr 2007 – Dec 2013, validation 2014, test Jan 2015 – Jun 2016.

## Repository layout

```
3D-Soilnet/
├── notebooks/
│   ├── 01_preprocessing.ipynb            raw CAF data → cleaned, split, feature tables
│   ├── 02_graph_construction.ipynb       3D graph (nodes, edges, attributes)
│   ├── 03_train_evaluate.ipynb           train 3D-SoilNet + 2D-GNN, baselines, figures
│   └── experiments/
│       ├── 03b_weather_memory_probe_dropout.ipynb
│       └── 04_extended_baselines_probe_dropout.ipynb
├── scripts/                              data downloads + ablation table
├── src/soilnet3d/paths.py                every path, relative to the repo root
├── data/
│   ├── README.md                         sources, licences, how each file is made
│   ├── external/                         weather, NDVI, sensor locations (included)
│   ├── raw/                              CAF download goes here (not tracked)
│   └── processed/                        written by notebooks 01–02 (not tracked)
├── results/
│   ├── main/                             final model (Run 5) results
│   ├── ablation/                         Runs 1–5 + ablation_table.csv
│   └── experiments/run6_weather_memory/
├── figures/                              figures shown in this README
└── checkpoints/                          trained Run 5 weights (3D-SoilNet and 2D-GNN)
```

## Reproducing

```bash
git clone https://github.com/kaqtion/3D-Soilnet.git
cd 3D-Soilnet
pip install -r requirements.txt          # install PyTorch first if you need a specific CUDA build

python scripts/download_caf.py           # CAF sensor dataset (39 MB, public domain) → data/raw/
```

Then run the notebooks in order: `01_preprocessing` → `02_graph_construction` → `03_train_evaluate`.
A CUDA GPU is recommended for training.

The weather and NDVI inputs are already in `data/external/`. To rebuild them:

```bash
python scripts/make_sensor_locations.py
python scripts/download_daymet.py                                  # no account needed
python scripts/download_sentinel2_ndvi.py --project YOUR_GEE_PROJECT   # needs a Google Earth Engine account
```

See [`data/README.md`](data/README.md) for every data source and how it is used.

## Experiments

**Run 6: weather memory + probe dropout** ([`notebooks/experiments/`](notebooks/experiments)) adds a learned
weather-fusion MLP over 3/7/14-day rolling precipitation, a depth-lagged moisture input, and masks random
sensor-depth nodes instead of whole stations. That makes it a different task (a single probe fails while the
rest of the station still reports), so its scores (Task A RMSE 0.057–0.064) are **not comparable** with the
table above. Under that protocol a covariate-only HistGradientBoosting model gets within 4% of 3D-SoilNet,
so the gain from the graph is small there.

## Limitations

* **Single site.** Everything is trained and tested on one 37 ha field.
* **Evaluation days.** Task A uses the first 60 test days with less than 20% missing data and Task B the
  first 80. In practice these are January to March 2015, so the reported numbers describe winter and early
  spring conditions.
* **NDVI timing.** The static NDVI feature is the mean of Sentinel-2 scenes from October 2015 to December 2016
  (Sentinel-2 does not cover the training years), which overlaps the test period.
* **Weather resolution.** DAYMET is a 1 km grid, so the 42 sensors share only two weather cells. The
  atmosphere nodes carry field-scale forcing, not station-level differences.
* **150 cm layer.** Reconstructing 150 cm without 120 cm is the weakest case; the fixed bedrock value biases it.
* **No uncertainty estimates.** The model gives point predictions only.

## Data sources

* **Soil sensor network:** Gasch, C. & Brown, D. (2017). *Data from: A field-scale sensor network data set for
  monitoring and modeling the spatial and temporal variation of soil moisture in a dryland agricultural field.*
  Ag Data Commons. https://doi.org/10.15482/USDA.ADC/1349683 (U.S. Public Domain). Described in Gasch et al.
  (2015), *Spatial Statistics* 14, 70–90.
* **Weather:** Daymet V4 daily surface weather, NASA ORNL DAAC. https://doi.org/10.3334/ORNLDAAC/2129
* **NDVI:** Copernicus Sentinel-2 Level-1C, via Google Earth Engine (`COPERNICUS/S2_HARMONIZED`).

## Author

Rishit Kapur

## License

Code: MIT (see [LICENSE](LICENSE)). Data files keep the licences of their sources (see [`data/README.md`](data/README.md)).
