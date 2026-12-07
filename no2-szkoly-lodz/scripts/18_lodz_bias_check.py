"""Why does v2 overpredict in Lodz? (GIOS AAQD 2024: >=20 ug/m3 on 0.8 km2; ours 18.7 km2.) Diagnostics only, pipeline untouched.
1. where the >=20 cells are (distance to arterial); 2. honest residual correction: Gaussian-kernel mean of OOF residuals of
background stations from OTHER folds, block CV over 10 seeds; 3. within-Lodz leave-one-out offset; 4. grid area >=20 after offset.
Writes data/processed/lodz_bias_check.json. Run: .venv/Scripts/python.exe -X utf8 scripts/18_lodz_bias_check.py  (~2 min)"""
import sys, json, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from lodzno2 import model as M

out = {}
g = pd.read_parquet("data/processed/no2_grid_pred.parquet")
R = pd.read_parquet("data/processed/predictors.parquet").merge(pd.read_parquet("data/processed/s5p_grid.parquet"), on="cell_id")
assert (R.cell_id.to_numpy() == g.cell_id.to_numpy()).all()
g["dist_art"] = M.features(R).dist_road_arterial.to_numpy()
b = pd.cut(g.dist_art, [-1, 25, 50, 100, 200, 1e9])
out["ge20_by_dist_to_arterial"] = {str(k): int(v) for k, v in g[g.no2 >= 20].groupby(b).size().items()}

st = pd.read_parquet("data/processed/no2_stations_2024.parquet"); P = pd.read_parquet("data/processed/stations_predictors_2024.parquet")
d = st.merge(P.drop(columns=["x", "y"]), on="station_code")
X = M.features(P.drop(columns=["x", "y"])).set_axis(P.station_code.to_numpy().astype(str)).loc[d.station_code.astype(str)]
X["s5p_no2_umol"] = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol.loc[d.station_code].to_numpy()
y = d.no2_mean.to_numpy(); xy = d[["x", "y"]].to_numpy(); bg = (d.station_type == "tło").to_numpy()
D = np.hypot(*(xy[:, None, :] - xy[None, :, :]).transpose(2, 0, 1))


def correct(oof, f, h):
    """Correction for a station in fold k uses only background stations from folds != k; +0.5 shrinks towards 0 with few/far stations."""
    res, c = oof - y, oof.copy()
    for i in range(len(y)):
        m = bg & (f != f[i]); w = np.exp(-(D[i, m] / h) ** 2)
        c[i] = oof[i] - (w * res[m]).sum() / (w.sum() + 0.5)
    return c


rows = []
for s in range(10):
    f = M.block_folds(d.x, d.y, 5, 60_000, s); o = M.cv_predict(X.to_numpy(), y, f, s); r = {"base": M.metrics(y, o)["RMSE"]}
    for h in (30_000, 60_000):
        c = correct(o, f, h); r[f"h{h // 1000}"] = M.metrics(y, c)["RMSE"]
        for t in ("tło", "komunikacyjna"):
            m = (d.station_type == t).to_numpy(); r[f"h{h // 1000}_{t}"] = M.metrics(y[m], c[m])["RMSE"]; r[f"base_{t}"] = M.metrics(y[m], o[m])["RMSE"]
    rows.append(r)
T = pd.DataFrame(rows)
out["residual_correction_rmse_10seeds"] = T.mean().round(3).to_dict() | {f"h{h}_better_seeds": int((T[f"h{h}"] < T.base).sum()) for h in (30, 60)}

oo = pd.read_parquet("data/processed/cv_oof.parquet").set_index("station_code"); res = oo.pred_spatial_cv - oo.obs
BGL = ["LdLodzCzerni", "LdLodzGdansk"]; loo = {}
for s in BGL + ["LdLodzJanPaw"]:
    off = res[[k for k in BGL if k != s]].mean()
    loo[s] = {"obs": round(oo.obs[s], 1), "oof": round(oo.pred_spatial_cv[s], 1), "corrected": round(oo.pred_spatial_cv[s] - off, 1)}
out["lodz_loo_offset"] = loo
off = float(res[BGL].mean()); out["lodz_offset_bg_mean"] = round(off, 2)
out["grid_km2_ge20"] = {"v2": (g.no2 >= 20).sum() / 100, "v2_offset": (g.no2 - off >= 20).sum() / 100,
                        "v2_lo": (g.lo >= 20).sum() / 100, "v2_offset_lo": (g.lo - off >= 20).sum() / 100}
assert out["grid_km2_ge20"]["v2_offset"] <= out["grid_km2_ge20"]["v2"]
json.dump(out, open("data/processed/lodz_bias_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(json.dumps(out, ensure_ascii=False, indent=1, default=float))
