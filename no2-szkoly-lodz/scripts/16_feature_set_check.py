"""Should the 'distance-only' arterial feature set replace the full set? Block CV over 20 seeds (paired, same folds), per station type,
80% interval, and effect on the Lodz grid (predictions only, pipeline outputs untouched). Writes data/processed/feature_set_check.json.
Run: py -X utf8 scripts/16_feature_set_check.py  (~2 min)"""
import sys, json, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from lodzno2 import model as M

st = pd.read_parquet("data/processed/no2_stations_2024.parquet"); P = pd.read_parquet("data/processed/stations_predictors_2024.parquet")
d = st.merge(P.drop(columns=["x", "y"]), on="station_code")
X = M.features(P.drop(columns=["x", "y"])).set_axis(P.station_code.to_numpy().astype(str)).loc[d.station_code.astype(str)]
X["s5p_no2_umol"] = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol.loc[d.station_code].to_numpy()
y = d.no2_mean.to_numpy()
ART = ("road_major", "road_secondary", "road_arterial", "dist_road_major", "dist_road_secondary", "dist_road_arterial")
SETS = {"all": list(X.columns), "dist_only": [c for c in X if not c.startswith(ART) or c == "dist_road_arterial"]}
SEEDS = range(20); res = {k: [] for k in SETS}; oofs = {k: [] for k in SETS}
for s in SEEDS:
    f = M.block_folds(d.x, d.y, 5, 60_000, s)
    for k, cols in SETS.items():
        o = M.cv_predict(X[cols].to_numpy(), y, f, s); oofs[k].append(o); r = {"all": M.metrics(y, o)}
        for t in ["tło", "komunikacyjna"]:
            m = (d.station_type == t).to_numpy(); r[t] = M.metrics(y[m], o[m])
        res[k].append(r)
out = {"n_features": {k: len(v) for k, v in SETS.items()}, "seeds": len(SEEDS)}
for k in SETS:
    out[k] = {g: {m: round(float(np.mean([r[g][m] for r in res[k]])), 3) for m in ("R2", "RMSE", "bias")} for g in ["all", "tło", "komunikacyjna"]}
    out[k]["q80"] = round(M.interval_halfwidth(np.abs(np.array(oofs[k]) - y).ravel(), .8), 2)
dR2 = np.array([b["all"]["R2"] - a["all"]["R2"] for a, b in zip(res["all"], res["dist_only"])])
dK = np.array([b["komunikacyjna"]["RMSE"] - a["komunikacyjna"]["RMSE"] for a, b in zip(res["all"], res["dist_only"])])
out["paired_dR2"] = {"mean": round(float(dR2.mean()), 3), "min": round(float(dR2.min()), 3), "max": round(float(dR2.max()), 3), "seeds_better": int((dR2 > 0).sum())}
out["paired_dRMSE_traffic"] = {"mean": round(float(dK.mean()), 2), "seeds_better": int((dK < 0).sum())}
lodz = d.city.astype(str).str.contains("Łódź").to_numpy()
out["lodz_oof"] = {k: dict(zip(d.station_code[lodz], np.mean(oofs[k], 0)[lodz].round(1))) for k in SETS} | {"obs": dict(zip(d.station_code[lodz], y[lodz].round(1)))}
# grid effect (Lodz): fit on all stations, predict grid, smoothed 500 m share >= 20 inside the grid
G = pd.read_parquet("data/processed/predictors.parquet").merge(pd.read_parquet("data/processed/s5p_grid.parquet"), on="cell_id"); XG = M.features(G)
nb = cKDTree(G[["x", "y"]].to_numpy()).query_ball_point(G[["x", "y"]].to_numpy(), 500); pred = {}
for k, cols in SETS.items():
    p = M.new_rf(0, 600).fit(X[cols].to_numpy(), y).predict(XG[cols].to_numpy()); pred[k] = p
    sm = np.array([p[i].mean() for i in nb]); out[f"grid_{k}"] = {"mean": round(float(p.mean()), 2), "p99": round(float(np.quantile(p, .99)), 2), "max": round(float(p.max()), 2), "cells_smoothed_ge20": int((sm >= 20).sum())}
out["grid_corr"] = round(float(np.corrcoef(pred["all"], pred["dist_only"])[0, 1]), 3); out["grid_mean_abs_diff"] = round(float(np.abs(pred["all"] - pred["dist_only"]).mean()), 2)
json.dump(out, open("data/processed/feature_set_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
