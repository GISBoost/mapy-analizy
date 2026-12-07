"""Ablation: how much do the arterial features matter (block CV, 5 seeds as in 06). Run: py -X utf8 scripts/12_ablation_arterial.py"""
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "src")
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from lodzno2 import model as M
sp = pd.read_parquet("data/processed/stations_predictors_2024.parquet"); st = pd.read_parquet("data/processed/no2_stations_2024.parquet")
d = sp.merge(st[["station_code", "no2_mean", "ok", "station_type"]], on="station_code"); d = d[d.ok].reset_index(drop=True)
X = M.features(d); y = d.no2_mean.to_numpy(); X = X.drop(columns=["no2_mean", "ok", "station_type"], errors="ignore")
X["s5p_no2_umol"] = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol.loc[d.station_code].to_numpy()   # method v2
print("features:", X.shape[1])
art = [c for c in X if c.startswith(("road_major", "road_secondary", "road_arterial", "dist_road_major", "dist_road_secondary", "dist_road_arterial"))]
sets = {"wszystkie": list(X.columns), "bez arterii (bez major/secondary/arterial i odleglosci do nich)": [c for c in X if c not in art],
        "tylko odleglosc do arterii + reszta bez dlugosci arterii": [c for c in X if c not in art or c == "dist_road_arterial"],
        "tylko dlugosci arterii + reszta bez odleglosci": [c for c in X if c not in art or c.startswith("road_arterial_len")]}
for name, cols in sets.items():
    r = []
    for s in range(5):
        f = M.block_folds(d.x, d.y, seed=s); o = M.cv_predict(X[cols].to_numpy(), y, f, seed=s); r.append(M.metrics(y, o))
    t = d.station_type == "komunikacyjna"; ot = o
    print(f"{name}: n_cech={len(cols)} R2={np.mean([m['R2'] for m in r]):.2f} RMSE={np.mean([m['RMSE'] for m in r]):.2f}")
a100 = X.road_arterial_len_100; da = X.dist_road_arterial
print("a100>0:", int((a100 > 0).sum()), "stacji, sr NO2", round(y[a100 > 0].mean(), 1), "vs a100=0:", round(y[a100 == 0].mean(), 1))
print("komunikacyjne: a100>0:", int(((a100 > 0) & (d.station_type == "komunikacyjna")).sum()), "z", int((d.station_type == "komunikacyjna").sum()))
print("spearman NO2 vs dist_arterial:", round(spearmanr(da, y)[0], 2), "| vs a100:", round(spearmanr(a100, y)[0], 2), "| vs a300:", round(spearmanr(X.road_arterial_len_300, y)[0], 2))
print("tlo only spearman dist:", round(spearmanr(da[d.station_type == "tło"], y[d.station_type == "tło"])[0], 2))
print("corr(a100, f(dist)) dla stacji z a100>0 i prostą drogą: dist<100:", int((da < 100).sum()), " a100>0:", int((a100 > 0).sum()))
