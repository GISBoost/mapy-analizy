"""Screening kandydackich stref SCT + scenariusz CZUŁOŚCI (nie prognoza).
Strefa kandydacka = spójny obszar, gdzie wygładzone (500 m) modelowane NO2 >= próg. Próg: 20 ug/m3 (norma UE od 2030); jeśli model
nie daje takich komórek, próg względny (górny decyl miasta) i jest to jawnie oznaczone w wyniku.
Scenariusz: SCT usuwa udział s (10/20/30%) przyrostu NO2 przypisanego arteriom (kontrfaktyk "bez arterii" z modelu) w obrębie strefy.
Wyjścia: data/processed/sct_zones.gpkg, sct_summary.json"""
import sys, json, yaml, pathlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, geopandas as gpd
from scipy.spatial import cKDTree
from scipy.ndimage import label
from shapely.geometry import box
from shapely.ops import unary_union

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
G = pd.read_parquet("data/processed/no2_grid_pred.parquet")
city = gpd.read_file("data/interim/boundary.gpkg").union_all()
inside = gpd.points_from_xy(G.x, G.y).within(city) if hasattr(gpd.points_from_xy(G.x, G.y), "within") else None
G["inside"] = np.asarray(gpd.GeoSeries(gpd.points_from_xy(G.x, G.y, crs=2180)).within(city))
S = gpd.read_file("data/processed/schools_exposure.gpkg")
THR, SMOOTH_R, MIN_CELLS, SHARES = 20.0, 500, 15, (0.1, 0.2, 0.3)

xy = G[["x", "y"]].to_numpy(); tree = cKDTree(xy)
nb = tree.query_ball_point(xy, SMOOTH_R)
G["no2_s"] = [G.no2.to_numpy()[i].mean() for i in nb]
ins = G[G.inside]
n_above = int((ins.no2_s >= THR).sum()); share_above = n_above / len(ins)
basis = f"absolute_{THR:g}"
thr = THR
if share_above < 0.005:                       # model nie daje wartości >= 20 (lub prawie): próg względny, jawnie oznaczony
    thr = float(ins.no2_s.quantile(0.90)); basis = "relative_top10pct"
G["hot"] = (G.no2_s >= thr) & G.inside
ix = np.floor(G.x / 100).astype(int); iy = np.floor(G.y / 100).astype(int)
ix0, iy0 = ix.min(), iy.min(); arr = np.zeros((iy.max() - iy0 + 1, ix.max() - ix0 + 1), bool); arr[iy - iy0, ix - ix0] = G.hot.to_numpy()
lab, nlab = label(arr, structure=np.ones((3, 3)))
G["zone"] = lab[iy - iy0, ix - ix0]
sizes = G[G.zone > 0].groupby("zone").size(); keep = sizes[sizes >= MIN_CELLS].index
zones = []
for z in keep:
    cells = G[G.zone == z]
    poly = unary_union([box(x - 50, y - 50, x + 50, y + 50) for x, y in zip(cells.x, cells.y)]).buffer(30).buffer(-30)
    zones.append({"zone_id": int(z), "n_cells": len(cells), "area_km2": round(len(cells) * 0.01, 2), "no2_mean": round(cells.no2.mean(), 2),
                  "no2_max": round(cells.no2.max(), 2), "art_inc_mean": round(cells.art_inc.mean(), 2), "geometry": poly})
Z = gpd.GeoDataFrame(zones, geometry="geometry", crs=2180).sort_values("area_km2", ascending=False).reset_index(drop=True)

S["zone_id"] = 0
for r in Z.itertuples():
    S.loc[S.geometry.intersects(r.geometry), "zone_id"] = r.zone_id
sch = S[S.category.isin(["podstawowa", "ponadpodstawowa_lub_zespol", "specjalna", "inna_szkola", "przedszkole"]) & S.no2_mean_100.notna()].copy()
pup = sch.ucz_ogolem.fillna(0)
Z["n_schools"] = [int((sch.zone_id == z).sum()) for z in Z.zone_id]; Z["pupils"] = [int(pup[sch.zone_id == z].sum()) for z in Z.zone_id]
out = {"basis": basis, "threshold": round(thr, 2), "share_cells_above_20_in_city": round(share_above, 4), "n_zones": len(Z),
       "zones_area_km2": round(float(Z.area_km2.sum()), 2), "city_area_km2": round(len(ins) * 0.01, 1),
       "schools_total": int(len(sch)), "pupils_total": int(pup.sum()), "pupils_missing": int(sch.ucz_ogolem.isna().sum()),
       "pupils_in_zones": int(pup[sch.zone_id > 0].sum()), "schools_in_zones": int((sch.zone_id > 0).sum())}
def above(v, lim): return int(pup[v >= lim].sum())
base = sch.no2_mean_100
for lim in (10, 15, 20):
    out[f"pupils_mean100_ge_{lim}"] = above(base, lim)
out["pupils_certain_ge_20 (lo>=20)"] = above(sch.lo_mean_100, 20); out["pupils_possible_ge_20 (hi>=20)"] = above(sch.hi_mean_100, 20)
sens = {}
for s in SHARES:
    new = base - s * sch.art_inc_mean_100.where(sch.zone_id > 0, 0)
    sens[f"{int(s*100)}%"] = {"pupils_ge_20": above(new, 20), "pupils_ge_15": above(new, 15), "mean_drop_in_zones": round(float((base - new)[sch.zone_id > 0].mean()), 3) if (sch.zone_id > 0).any() else 0}
out["sensitivity_art_share_removed"] = sens
Z.to_file("data/processed/sct_zones.gpkg", driver="GPKG")
json.dump(out, open("data/processed/sct_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(json.dumps(out, ensure_ascii=False, indent=1)); print(Z.drop(columns="geometry").head(10).to_string())
