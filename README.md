# 3D-SoilNet

**3D-SoilNet** is a graph neural network framework for reconstructing volumetric soil moisture across spatial locations and soil depths.

The project represents soil sensor measurements as a **3D graph** and uses **GATv2 (Graph Attention Networks)** to learn relationships between nearby sensors, different soil depths, atmospheric conditions, and subsurface boundary information.

## Overview

The dataset contains **42 sensor locations**, with soil measurements at five depths:

* 30 cm
* 60 cm
* 90 cm
* 120 cm
* 150 cm

This produces **210 soil sensor-depth nodes**. The extended graph additionally includes atmospheric and bedrock boundary nodes to provide environmental context.

The model combines spatial, vertical, soil, geographic, seasonal, and environmental information to reconstruct missing soil-moisture measurements.

## Main Tasks

### 1. Spatial Reconstruction

Reconstruct soil-moisture values when measurements from a subset of sensor locations are unavailable.

3D-SoilNet is evaluated against traditional and graph-based approaches including:

* Inverse Distance Weighting (IDW)
* Nearest Neighbour
* 2D GNN without vertical connections

### 2. Depth Profile Completion

Given measurements from only a subset of soil depths at a sensor location, predict the missing depth measurements.

This experiment evaluates whether explicitly modelling **vertical soil relationships** improves reconstruction compared with:

* Linear depth interpolation
* 2D GNN models without vertical edges

## Pipeline

The project is organised into three notebooks:

### `notebook1_updated.ipynb`

Data preprocessing and feature preparation.

Includes:

* Multi-depth soil-moisture and temperature loading
* Quality-control filtering
* Short-gap interpolation
* Train/validation/test splitting
* Seasonal encoding
* Geographic and raster feature extraction
* Soil and sensor feature preparation

### `notebook2_updated.ipynb`

Construction of the 3D graph representation used by the model.

### `notebook3_3DSoilNet.ipynb`

3D-SoilNet training and evaluation.

Includes:

* GATv2-based 3D-SoilNet architecture
* Spatial sensor reconstruction
* Depth-profile completion
* 2D-GNN ablation experiments
* Classical interpolation baselines
* Evaluation and visualisation

## Model

3D-SoilNet uses **GATv2 graph-attention layers** with residual connections and node-level regression.

The 3D graph allows information to propagate both:

**Horizontally** — between nearby sensor locations

**Vertically** — between different soil depths

This enables the model to learn spatial and subsurface dependencies jointly rather than treating each depth independently.

## Technologies

* Python
* PyTorch
* PyTorch Geometric
* GATv2
* NumPy
* Pandas
* SciPy
* Scikit-learn
* GeoPandas
* Rasterio
* Matplotlib

## Usage

Run the notebooks sequentially:

```text
notebook1_updated.ipynb
        ↓
notebook2_updated.ipynb
        ↓
notebook3_3DSoilNet.ipynb
```

Update the dataset and output paths inside the notebooks before execution.

The notebooks currently expect the Cook Agronomy Farm sensor data and associated environmental/geospatial inputs referenced in the preprocessing pipeline.

## Goal

The aim of 3D-SoilNet is to investigate whether explicitly modelling the **three-dimensional structure of soil sensing networks** can improve reconstruction of missing spatial and depth-wise soil-moisture observations.

## License

This project is released under the **MIT License**.
