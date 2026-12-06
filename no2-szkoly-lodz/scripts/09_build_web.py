"""Buduje web/index.html: samodzielna mapa (Leaflet z unpkg, dane i raster osadzone). Wersja ROBOCZA - nie publikować bez przeglądu (SPEC 7)."""
import sys, io, json, base64, yaml, pathlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
from matplotlib import cm, colors
from PIL import Image
import pyproj

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
W = pathlib.Path("web"); W.mkdir(exist_ok=True)
G = pd.read_parquet("data/processed/no2_grid_pred.parquet"); cv = json.load(open("data/processed/model_cv.json", encoding="utf-8"))
sct = json.load(open("data/processed/sct_summary.json", encoding="utf-8"))
S = gpd.read_file("data/processed/schools_exposure.gpkg"); Z = gpd.read_file("data/processed/sct_zones.gpkg")
st = pd.read_parquet(f"data/processed/no2_stations_{year}.parquet"); bnd = gpd.read_file("data/interim/boundary.gpkg")

# --- raster NO2 w EPSG:3857 (Leaflet rozciąga imageOverlay liniowo w Mercatorze)
to3857 = pyproj.Transformer.from_crs(2180, 3857, always_xy=True); back = pyproj.Transformer.from_crs(3857, 2180, always_xy=True)
x0, y0, x1, y1 = G.x.min() - 50, G.y.min() - 50, G.x.max() + 50, G.y.max() + 50
corners = [to3857.transform(a, b) for a, b in [(x0, y0), (x0, y1), (x1, y0), (x1, y1)]]
mx0, mx1 = min(c[0] for c in corners), max(c[0] for c in corners); my0, my1 = min(c[1] for c in corners), max(c[1] for c in corners)
PX = 55.0; nx, ny = int((mx1 - mx0) / PX), int((my1 - my0) / PX)
xs = mx0 + (np.arange(nx) + 0.5) * PX; ys = my1 - (np.arange(ny) + 0.5) * PX
XX, YY = np.meshgrid(xs, ys); X2, Y2 = back.transform(XX, YY)
ix = np.floor(X2 / 100).astype(int); iy = np.floor(Y2 / 100).astype(int)
key = pd.Series(G.no2.to_numpy(), index=pd.MultiIndex.from_arrays([np.floor(G.x / 100).astype(int), np.floor(G.y / 100).astype(int)]))
val = key.reindex(pd.MultiIndex.from_arrays([ix.ravel(), iy.ravel()])).to_numpy().reshape(ix.shape)
vmin, vmax = np.nanpercentile(G.no2, 2), np.nanpercentile(G.no2, 98)
rgba = matplotlib.colormaps["YlOrRd"](colors.Normalize(vmin, vmax)(val)); rgba[..., 3] = np.where(np.isnan(val), 0, 0.78)
buf = io.BytesIO(); Image.fromarray((rgba * 255).astype(np.uint8)).save(buf, "PNG", optimize=True)
png = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
inv = pyproj.Transformer.from_crs(3857, 4326, always_xy=True); lo_, la_ = inv.transform(mx0, my0); hi_lo, hi_la = inv.transform(mx1, my1)

# --- dane szkół / stacji / stref (WGS84)
S = S[S.no2_mean_100.notna() & S.category.isin(["podstawowa", "ponadpodstawowa_lub_zespol", "specjalna", "inna_szkola", "przedszkole"])].copy(); S["pt"] = S.geometry; S = S.set_geometry("pt").to_crs(4326)
sch = [{"n": r["Nazwa placówki"].title() if r["Nazwa placówki"].isupper() else r["Nazwa placówki"], "t": r["Typ podmiotu"], "c": r["category"],
        "u": None if pd.isna(r["ucz_ogolem"]) else int(r["ucz_ogolem"]), "lat": round(r["pt"].y, 6), "lon": round(r["pt"].x, 6),
        "m": round(r["no2_mean_100"], 2), "lo": round(r["lo_mean_100"], 2), "hi": round(r["hi_mean_100"], 2), "mx": round(r["no2_max_100"], 2),
        "a": round(r["art_inc_mean_100"], 2), "z": int(r.get("zone_id", 0)) if "zone_id" in r else 0} for _, r in S.iterrows()]
Zs = gpd.GeoDataFrame(Z.drop(columns="geometry"), geometry=Z.geometry, crs=2180).to_crs(4326)
S2 = gpd.read_file("data/processed/schools_exposure.gpkg")
zone_of = {}
for r in Z.itertuples():
    for i in S2.index[S2.geometry.intersects(r.geometry)]: zone_of[S2.loc[i, "RSPO"]] = int(r.zone_id)
for s_, (_, r) in zip(sch, S.iterrows()): s_["z"] = zone_of.get(r["RSPO"], 0)
stn = st[st.ok & (st.lat.between(51.6, 51.95)) & (st.lon.between(19.2, 19.75))]
stations = [{"n": r.name, "t": r.station_type, "v": round(r.no2_mean, 1), "cov": round(100 * r.coverage), "lat": r.lat, "lon": r.lon} for r in stn.itertuples()]
ng = pd.read_csv("data/processed/schools_lodz_not_geocoded.csv")
payload = {"year": year, "q": cv["interval_halfwidth_80"], "cv": cv["spatial_cv_all"], "vmin": round(float(vmin), 1), "vmax": round(float(vmax), 1),
           "bounds": [[la_, lo_], [hi_la, hi_lo]], "png": png, "schools": sch, "stations": stations, "zones": json.loads(Zs.to_json()), "basis": sct["basis"], "thr": sct["threshold"],
           "cvt": cv["spatial_cv_komunikacyjna"], "cov": cv["interval_coverage_heldout_80"],
           "ng": {"n": len(ng), "u": int(ng.ucz_ogolem.fillna(0).sum()), "miss": sct["pupils_missing"]}}
tpl = pathlib.Path("scripts/web_template.html").read_text(encoding="utf-8")
(W / "index.html").write_text(tpl.replace("/*DATA*/null", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")
print("web/index.html", round((W / "index.html").stat().st_size / 1e6, 2), "MB; szkół:", len(sch), "stref:", len(Zs), "stacji:", len(stations))
