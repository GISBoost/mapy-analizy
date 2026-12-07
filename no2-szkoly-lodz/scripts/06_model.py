"""Model LUR/RF na stacjach PL (blokowy spatial CV) -> mapa NO2 100 m dla Łodzi z przedziałem + narażenie szkół.
Method v3 = RF (OSM + S5P) + residual correction from background stations (kernel 60 km), see SPEC §10.
Wyjścia: data/processed/no2_grid_pred.parquet, schools_exposure.parquet, model_cv.json, cv_oof.parquet"""
import sys, json, yaml, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd, geopandas as gpd
from lodzno2 import model as M

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
SEEDS, K, LEVEL = range(5), 5, 0.8
RC = {"h": 60_000.0, "shrink": 0.5}   # residual correction (method v3); h chosen from {30, 60} km on block CV, scripts/18
st = pd.read_parquet(f"data/processed/no2_stations_{year}.parquet")
P = pd.read_parquet(f"data/processed/stations_predictors_{year}.parquet")
d = st.merge(P.drop(columns=["x", "y"]), on="station_code")
X = M.features(P.drop(columns=["x", "y"])).set_axis(P.station_code.to_numpy().astype(str)).loc[d.station_code.astype(str)]
# regional background: Sentinel-5P annual mean tropospheric NO2 (scripts 13-14); method v2 (v1 = OSM only, see SPEC §10)
X["s5p_no2_umol"] = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol.loc[d.station_code].to_numpy()
y = d.no2_mean.to_numpy(); Xv = X.to_numpy()
print(f"stacje w modelu: {len(d)}; cech: {X.shape[1]}; typy: {d.station_type.value_counts().to_dict()}")

out = {"method": "v3_osm_s5p_rescorr", "residual_correction": RC, "n": len(d), "seeds": len(SEEDS), "k": K, "block_km": 60, "level": LEVEL}
oof_sp, oof_rnd = [], []
for s in SEEDS:
    f = M.block_folds(d.x, d.y, K, 60_000, s)
    oof_sp.append(M.cv_predict(Xv, y, f, s))
    rng = np.random.default_rng(100 + s); fr = rng.permutation(len(d)) % K          # tylko diagnostyka: losowy CV zawyża jakość
    oof_rnd.append(M.cv_predict(Xv, y, fr, s))
oof_sp, oof_rnd = np.array(oof_sp), np.array(oof_rnd)
xy = d[["x", "y"]].to_numpy(); bgm = (d.station_type == "tło").to_numpy()
oof_rf = oof_sp   # RF alone (method v2 numbers, kept for comparison)
oof_sp = np.array([M.cv_correct(o, y, xy, M.block_folds(d.x, d.y, K, 60_000, s), bgm, **RC) for s, o in zip(SEEDS, oof_rf)])
def agg(oof, mask=None):
    m = np.ones(len(y), bool) if mask is None else mask
    r = pd.DataFrame([M.metrics(y[m], o[m]) for o in oof]); return r.mean().round(3).to_dict()
out["spatial_cv_all"] = agg(oof_sp)
out["spatial_cv_all_rf_only (v2)"] = agg(oof_rf)
out["random_cv_all (diagnostyka, zawyża)"] = agg(oof_rnd)
out["baseline_mean_all"] = M.metrics(y, np.full(len(y), y.mean()))
for t in d.station_type.unique():
    m = (d.station_type == t).to_numpy()
    if m.sum() >= 3: out[f"spatial_cv_{t}"] = agg(oof_sp, m)
res = np.abs(oof_sp.mean(axis=0) - y)
q = M.interval_halfwidth(np.abs(oof_sp - y).ravel(), LEVEL); out["interval_halfwidth_80"] = round(q, 2)
# pokrycie przedziału na foldach niewidzianych (q liczone z reszt pozostałych foldów, seed 0)
f0 = M.block_folds(d.x, d.y, K, 60_000, 0); cov = []
for k in range(K):
    qk = M.interval_halfwidth(np.abs(oof_sp[0][f0 != k] - y[f0 != k]), LEVEL); cov += list(np.abs(oof_sp[0][f0 == k] - y[f0 == k]) <= qk)
out["interval_coverage_heldout_80"] = round(float(np.mean(cov)), 3)
pd.DataFrame({"station_code": d.station_code, "station_type": d.station_type, "obs": y, "pred_spatial_cv": oof_sp.mean(axis=0),
              "pred_rf_only": oof_rf.mean(axis=0), "pred_random_cv": oof_rnd.mean(axis=0), "x": d.x, "y": d.y}).to_parquet("data/processed/cv_oof.parquet")

rf = M.new_rf(0, 600).fit(Xv, y)
imp = pd.Series(rf.feature_importances_, index=X.columns).sort_values(ascending=False); out["top_features"] = imp.head(10).round(3).to_dict()

G = pd.read_parquet("data/processed/predictors.parquet")
G = G.merge(pd.read_parquet("data/processed/s5p_grid.parquet"), on="cell_id", how="left", validate="1:1")
assert G.s5p_no2_umol.notna().all()
XG = M.features(G)[X.columns]
pred = rf.predict(XG.to_numpy())
# residual correction for the grid: OOF residuals (RF alone, mean over seeds) of all background stations
corr = M.residual_correction(G[["x", "y"]].to_numpy(), xy[bgm], (oof_rf.mean(axis=0) - y)[bgm], **RC)
out["grid_correction"] = {k: round(float(v), 2) for k, v in pd.Series(corr).describe().items()}
pred = pred - corr
tree_sd = np.std(np.stack([t.predict(XG.to_numpy()) for t in rf.estimators_]), axis=0)
grid = G[["cell_id", "x", "y"]].copy()
grid["no2"], grid["lo"], grid["hi"], grid["tree_sd"] = pred, np.maximum(pred - q, 0), pred + q, tree_sd
# kontrfaktyk "bez arterii": zerujemy drogi major/secondary/arterial i odległość do nich -> część NO2 przypisywana arteriom (do scenariusza czułości)
X0 = XG.copy()
for c in X0.columns:
    if c.startswith(("road_major_len", "road_secondary_len", "road_arterial_len")): X0[c] = 0.0
    if c in ("dist_road_major", "dist_road_secondary", "dist_road_arterial"): X0[c] = M.DIST_CAP
grid["no2_noart"] = rf.predict(X0.to_numpy()) - corr; grid["art_inc"] = np.maximum(grid.no2 - grid.no2_noart, 0)
import joblib; joblib.dump({"rf": rf, "columns": list(X.columns), "q80": q, "method": out["method"], "residual_correction": RC}, "data/processed/rf.joblib")
grid.to_parquet("data/processed/no2_grid_pred.parquet", index=False)
out["grid_pred"] = {k: round(float(v), 2) for k, v in grid.no2.describe().items()}
# predykcja w miejscu stacji łódzkich (kontrola sensowności; to stacje treningowe, więc in-sample)
loc = d[d.city.astype(str).str.contains("Łódź")][["station_code", "name", "station_type", "no2_mean"]].copy()
loc["pred_spatial_cv"] = pd.Series(oof_sp.mean(axis=0), index=d.index)[loc.index]; out["lodz_stations"] = loc.round(2).to_dict("records")

# szkoły
sch = gpd.read_file("data/processed/schools_lodz.gpkg", layer="schools"); fp = gpd.read_file("data/processed/schools_lodz.gpkg", layer="footprints").set_index("RSPO").geometry
sch["geom_exp"] = [fp.get(r, None) if r in fp.index else None for r in sch.RSPO]
sch["geom_exp"] = [g if g is not None else p for g, p in zip(sch.geom_exp, sch.geometry)]
ge = gpd.GeoSeries(sch.geom_exp.values, index=sch.index, crs=2180)
ex = pd.concat([M.school_exposure(grid, ge, r, cols=("no2", "lo", "hi", "art_inc")) for r in (50, 100)], axis=1)
sch = pd.concat([sch.drop(columns="geom_exp"), ex], axis=1)
no_cov = sch.no2_mean_100.isna(); out["szkoly_bez_komorek_w_100m"] = int(no_cov.sum())
sch.drop(columns="geometry").to_parquet("data/processed/schools_exposure.parquet", index=False)
sch.to_file("data/processed/schools_exposure.gpkg", driver="GPKG")
json.dump(out, open("data/processed/model_cv.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if k != "lodz_stations"}, ensure_ascii=False, indent=1))
