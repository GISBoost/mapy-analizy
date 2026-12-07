"""Exports compact JSON for the explainer page (docs/explainer): stations, CV, grid layers, roads, zones, school numbers (no names), hourly profiles.
Run with .venv\Scripts\python.exe (reads xlsx)."""
import json, base64, pathlib, yaml, numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box
cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
P = pathlib.Path("data/processed"); out = {}
cv = json.load(open(P / "model_cv.json", encoding="utf-8")); sct = json.load(open(P / "sct_summary.json", encoding="utf-8"))
out["cv_v1"] = {k: v for k, v in json.load(open(P / "model_cv_v1_osm.json", encoding="utf-8")).items() if k.startswith(("spatial_cv", "random_cv", "interval")) }
out["cv_v2"] = {k: v for k, v in json.load(open(P / "model_cv_v2_osm_s5p.json", encoding="utf-8")).items() if k.startswith(("spatial_cv", "random_cv", "interval")) }
out["sct_v1"] = {k: v for k, v in json.load(open(P / "sct_summary_v1_osm.json", encoding="utf-8")).items() if not isinstance(v, (dict, list))}
out["cv"] = {k: cv[k] for k in ["n", "spatial_cv_all", "random_cv_all (diagnostyka, zawyża)", "baseline_mean_all", "spatial_cv_tło", "spatial_cv_komunikacyjna",
             "spatial_cv_przemysłowa", "interval_halfwidth_80", "interval_coverage_heldout_80", "top_features", "block_km", "k", "seeds"]}
out["sct"] = sct
# stations
oof = pd.read_parquet(P / "cv_oof.parquet"); st = pd.read_parquet(P / f"no2_stations_{year}.parquet"); sp = pd.read_parquet(P / "stations_predictors_2024.parquet")
sp["arterial_len_100"] = sp.road_major_len_100 + sp.road_secondary_len_100; sp["arterial_len_300"] = sp.road_major_len_300 + sp.road_secondary_len_300
sp["dist_arterial"] = sp[["dist_road_major", "dist_road_secondary"]].min(axis=1).fillna(1000).clip(upper=1000)   # as model.features: no arterial within the query radius = cap
d = oof.merge(st[["station_code", "name", "city", "lat", "lon", "coverage"]], on="station_code").merge(pd.read_parquet(P / "s5p_stations.parquet"), on="station_code").merge(sp[["station_code", "arterial_len_100", "arterial_len_300", "dist_arterial", "bldg_share_300"]], on="station_code")
X0, Y0 = d.x.min(), d.y.min()
out["stations"] = [{"c": r.station_code, "n": r.name, "city": r.city, "t": r.station_type, "o": round(r.obs, 2), "ps": round(r.pred_spatial_cv, 2), "pr": round(r.pred_random_cv, 2),
                    "x": round(r.x / 1000, 1), "y": round(r.y / 1000, 1), "a100": round(r.arterial_len_100, 1), "a300": round(r.arterial_len_300, 1), "da": round(r.dist_arterial, 1), "b300": round(r.bldg_share_300, 3), "s5p": round(r.s5p_no2_umol, 1)} for r in d.itertuples()]
st_n = len(pd.read_csv("data/raw/gios_stations_meta.csv")); out["counts"] = {"meta": st_n, "archive": int(len(st)), "ok": int(st.ok.sum())}
# grid layers (uint8, 255 = no data)
G = pd.read_parquet(P / "no2_grid_pred.parquet")
ix = ((G.x - 50) / 100).astype(int); iy = ((G.y - 50) / 100).astype(int); ix0, iy0 = ix.min(), iy.min(); nx, ny = ix.max() - ix0 + 1, iy.max() - iy0 + 1
def layer(col, vmax):
    a = np.full((ny, nx), 255, np.uint8); a[(iy.max() - iy).to_numpy(), (ix - ix0).to_numpy()] = np.clip(np.round(G[col].to_numpy() / vmax * 254), 0, 254).astype(np.uint8)
    return base64.b64encode(a.tobytes()).decode()
out["grid"] = {"nx": int(nx), "ny": int(ny), "x0": float(ix0 * 100), "y1": float((iy.max() + 1) * 100), "cell": 100,
               "layers": {"no2": [layer("no2", 36), 36], "noart": [layer("no2_noart", 36), 36], "art": [layer("art_inc", 18), 18], "lo": [layer("lo", 36), 36], "hi": [layer("hi", 36), 36]}}
city = gpd.read_file("data/interim/boundary.gpkg").union_all()
ins = np.asarray(gpd.GeoSeries(gpd.points_from_xy(G.x, G.y, crs=2180)).within(city)); ia = np.zeros((ny, nx), np.uint8); ia[(iy.max() - iy).to_numpy(), (ix - ix0).to_numpy()] = ins
out["grid"]["inside"] = base64.b64encode(ia.tobytes()).decode()
def gx(x): return round((x - out["grid"]["x0"]) / 100, 2)
def gy(y): return round((out["grid"]["y1"] - y) / 100, 2)
# arterial roads (major+secondary classes) simplified, grid units
R = gpd.read_file("data/interim/roads.gpkg"); cls = {h: "major" for h in cfg["road_classes"]["major"]} | {h: "secondary" for h in cfg["road_classes"]["secondary"]} | {h: "minor" for h in cfg["road_classes"]["minor"]}
R["cls"] = R.highway.map(cls); R = R[R.cls.notna()].copy()
def lines(gdf, f=lambda x, y: (x, y)):
    res = []
    for g in gdf.geometry:
        for ln in getattr(g, "geoms", [g]):
            res.append([round(v, 1) for xy in ln.coords for v in f(*xy)])
    return res
A = R[R.cls.isin(["major", "secondary"])].copy(); A["geometry"] = A.geometry.simplify(15)
out["roads_art"] = {"major": lines(A[A.cls == "major"], lambda x, y: (gx(x), gy(y))), "secondary": lines(A[A.cls == "secondary"], lambda x, y: (gx(x), gy(y)))}
# zones
Z = gpd.read_file(P / "sct_zones.gpkg"); zs = []
for r in Z.itertuples():
    g = r.geometry.simplify(20); polys = getattr(g, "geoms", [g])
    zs.append({"id": int(r.zone_id), "km2": r.area_km2, "mean": r.no2_mean, "max": r.no2_max, "art": r.art_inc_mean, "ns": int(r.n_schools), "pupils": int(r.pupils),
               "rings": [[round(v, 2) for xy in p.exterior.coords for v in (gx(xy[0]), gy(xy[1]))] for p in polys]})
out["zones"] = zs
# schools: numbers only (no names)
S = gpd.read_file(P / "schools_exposure.gpkg"); S = S[S.no2_mean_100.notna() & S.category.isin(["podstawowa", "ponadpodstawowa_lub_zespol", "specjalna", "inna_szkola", "przedszkole"])].copy()
zone_of = {}
for r in Z.itertuples():
    for i in S.index[S.geometry.intersects(r.geometry)]: zone_of[i] = int(r.zone_id)
c = S.geometry.centroid
out["schools"] = [[gx(c[i].x), gy(c[i].y), None if pd.isna(r.ucz_ogolem) else int(r.ucz_ogolem), round(r.no2_mean_100, 2), round(r.lo_mean_100, 2), round(r.hi_mean_100, 2), round(r.art_inc_mean_100, 2), zone_of.get(i, 0)] for i, r in S.iterrows()]
# local roads around 3 Łódź stations
loc = {}
for code in ["LdLodzCzerni", "LdLodzGdansk", "LdLodzJanPaw"]:
    s = st[st.station_code == code].iloc[0]; cx, cy = s.x, s.y; bb = box(cx - 1100, cy - 1100, cx + 1100, cy + 1100)
    sub = R[R.intersects(bb)].copy(); sub["geometry"] = sub.geometry.intersection(bb)
    loc[code] = {"name": s["name"], "type": s.station_type, "no2": round(s.no2_mean, 2), "x": cx, "y": cy,
                 "roads": {k: lines(sub[sub.cls == k], lambda x, y: (round(x - cx), round(y - cy))) for k in ["major", "secondary", "minor"]}}
out["local"] = loc
# hourly profiles for Łódź stations
raw = pd.read_excel(f"data/raw/gios_archive2024/{year}_NO2_1g.xlsx", header=None); codes = raw.iloc[1, 1:].tolist(); body = raw.iloc[6:].copy(); body.columns = ["time"] + codes
body["time"] = pd.to_datetime(body["time"]) - pd.Timedelta(hours=1); prof = {}
for code in loc:
    v = pd.to_numeric(body[code], errors="coerce").where(lambda s: s >= 0); df = pd.DataFrame({"t": body.time, "v": v}); df = df[df.t.dt.year == year]
    prof[code] = {"month": [round(x, 1) for x in df.groupby(df.t.dt.month).v.mean()], "hour": [round(x, 1) for x in df.groupby(df.t.dt.hour).v.mean()], "valid": int(df.v.notna().sum()), "hours": int(len(df))}
out["profiles"] = prof
# basemap for the Poland station plot: Natural Earth 110m countries (public domain; fixture shipped with pyogrio), reprojected to EPSG:2180, km
import pyogrio, glob
ne = gpd.read_file(glob.glob(str(pathlib.Path(pyogrio.__file__).parent / "tests/fixtures/naturalearth_lowres/*.shp"))[0]).to_crs(2180)
clip = box(0, 0, 1100000, 1000000); ne["geometry"] = ne.geometry.intersection(clip); ne = ne[~ne.geometry.is_empty & (ne.continent.isin(["Europe"]) | (ne.name == "Russia"))]
def rings(g): return [[round(v / 1000, 1) for xy in p.exterior.coords for v in xy] for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
cities = {"Warszawa": (21.01, 52.23), "Kraków": (19.94, 50.06), "Gdańsk": (18.65, 54.35), "Wrocław": (17.04, 51.11), "Poznań": (16.93, 52.41), "Łódź": (19.46, 51.76), "Katowice": (19.02, 50.26), "Szczecin": (14.55, 53.43), "Lublin": (22.57, 51.25), "Białystok": (23.17, 53.13)}
cx = gpd.GeoSeries(gpd.points_from_xy([c[0] for c in cities.values()], [c[1] for c in cities.values()], crs=4326)).to_crs(2180)
out["basemap"] = {"pl": rings(ne[ne.iso_a3 == "POL"].geometry.iloc[0]), "nbr": [r for g in ne[ne.iso_a3 != "POL"].geometry for r in rings(g)],
                  "cities": [[n, round(p.x / 1000, 1), round(p.y / 1000, 1)] for n, p in zip(cities, cx)]}
# Sentinel-5P annual mean resampled to a 4 km grid in EPSG:2180 (km) for the Poland map background
from pyproj import Transformer
from scipy.ndimage import map_coordinates
S5 = np.load(P / "s5p_mean_2024.npy"); BB = (14.0, 48.9, 24.3, 54.95); CELL = 4
gx0, gx1, gy0, gy1 = 140, 900, 120, 800
xs = np.arange(gx0, gx1, CELL) + CELL / 2; ys = np.arange(gy1, gy0, -CELL) - CELL / 2; XX, YY = np.meshgrid(xs * 1000, ys * 1000)
lo, la = Transformer.from_crs(2180, 4326, always_xy=True).transform(XX.ravel(), YY.ravel())
col = (lo - BB[0]) / ((BB[2] - BB[0]) / S5.shape[1]) - .5; row = (BB[3] - la) / ((BB[3] - BB[1]) / S5.shape[0]) - .5
v = map_coordinates(S5, [row, col], order=1, mode="nearest").reshape(XX.shape)
out["s5p_grid"] = {"x0": gx0, "y1": gy1, "cell": CELL, "nx": len(xs), "ny": len(ys), "vmax": 80, "data": base64.b64encode(np.clip(np.round(v / 80 * 254), 0, 254).astype(np.uint8).tobytes()).decode()}
pathlib.Path("data/interim/explainer.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
print(round(pathlib.Path("data/interim/explainer.json").stat().st_size / 1e3), "KB", out["counts"], {k: len(v) for k, v in out["roads_art"].items()}, len(out["schools"]), len(zs))
