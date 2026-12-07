"""Block CV: OSM-only vs OSM + Sentinel-5P (same folds and seeds as 06_model.py). Writes data/processed/s5p_cv_compare.json.
Run: py -X utf8 scripts/15_validate_s5p.py  (needs 14_s5p_feature.py first)"""
import sys, json, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from lodzno2 import model as M

st = pd.read_parquet("data/processed/no2_stations_2024.parquet"); P = pd.read_parquet("data/processed/stations_predictors_2024.parquet")
d = st.merge(P.drop(columns=["x", "y"]), on="station_code")
X = M.features(P.drop(columns=["x", "y"])).set_axis(P.station_code.to_numpy().astype(str)).loc[d.station_code.astype(str)]
s5p = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol
y = d.no2_mean.to_numpy(); out = {}
sets = {"osm": X, "osm+s5p": X.assign(s5p_no2_umol=s5p.loc[d.station_code].to_numpy())}
for name, XX in sets.items():
    oof = np.array([M.cv_predict(XX.to_numpy(), y, M.block_folds(d.x, d.y, 5, 60_000, s), s) for s in range(5)])
    r = {"all": pd.DataFrame([M.metrics(y, o) for o in oof]).mean().round(3).to_dict()}
    for t in ["tło", "komunikacyjna"]:
        m = (d.station_type == t).to_numpy(); r[t] = pd.DataFrame([M.metrics(y[m], o[m]) for o in oof]).mean().round(3).to_dict()
    r["q80"] = round(M.interval_halfwidth(np.abs(oof - y).ravel(), 0.8), 2)
    lodz = d.city.astype(str).str.contains("Łódź").to_numpy(); r["lodz_stations"] = dict(zip(d.station_code[lodz], oof.mean(0)[lodz].round(1)))
    out[name] = r
    print(name, "| all", {k: r["all"][k] for k in ("R2", "RMSE", "%RMSE", "bias")}, "| tło R2", r["tło"]["R2"], "RMSE", r["tło"]["RMSE"],
          "| kom. R2", r["komunikacyjna"]["R2"], "RMSE", r["komunikacyjna"]["RMSE"], "| q80", r["q80"], "| Lodz", r["lodz_stations"])
rf = M.new_rf(0, 600).fit(sets["osm+s5p"].to_numpy(), y)
imp = pd.Series(rf.feature_importances_, index=sets["osm+s5p"].columns).sort_values(ascending=False)
out["s5p_importance_rank"] = int(list(imp.index).index("s5p_no2_umol")) + 1; out["top5"] = imp.head(5).round(3).to_dict()
out["spearman_s5p_obs"] = round(float(pd.Series(sets["osm+s5p"].s5p_no2_umol.to_numpy()).corr(pd.Series(y), method="spearman")), 2)
out["lodz_obs"] = dict(zip(d.station_code[d.city.astype(str).str.contains("Łódź")], d.no2_mean[d.city.astype(str).str.contains("Łódź")].round(1)))
print("importance rank of s5p:", out["s5p_importance_rank"], out["top5"], "| spearman s5p vs obs:", out["spearman_s5p_obs"], "| Lodz obs", out["lodz_obs"])
json.dump(out, open("data/processed/s5p_cv_compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
