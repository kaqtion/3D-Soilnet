"""Build results/ablation/ablation_table.csv from the saved Run 1-5 results.

Usage:
    python scripts/make_ablation_table.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ABL = ROOT / "results" / "ablation"


def main():
    rows = []
    for run_dir in sorted(p for p in ABL.iterdir() if p.is_dir()):
        meta = json.loads((run_dir / "metadata.json").read_text())
        res = pd.read_csv(run_dir / "results_summary.csv")
        a = res[res.task == "A_spatial"].set_index("config")
        b = res[res.task == "B_depth"]
        deep = b[b.config.str.startswith("deep")].set_index("depth_cm")
        middle = b[b.config.str.startswith("middle")]["rmse_3d"].mean()
        rows.append({
            "run": run_dir.name,
            "description": meta["description"],
            "taskA_rmse_3d_5masked": a.loc["5_sensors_masked", "rmse_3d"],
            "taskA_rmse_3d_25masked": a.loc["25_sensors_masked", "rmse_3d"],
            "taskA_rmse_2d_25masked": a.loc["25_sensors_masked", "rmse_2d"],
            "taskB_middle_mean_rmse_3d": middle,
            "taskB_deep_150cm_rmse_3d": deep.loc[150.0, "rmse_3d"],
            "taskB_deep_150cm_rmse_2d": deep.loc[150.0, "rmse_2d"],
        })
    out = pd.DataFrame(rows).round(4)
    out.to_csv(ABL / "ablation_table.csv", index=False)
    print(out.drop(columns="description").to_string(index=False))


if __name__ == "__main__":
    main()
