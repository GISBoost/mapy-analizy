"""Population from NSP 2021 census enumeration districts (obwody spisowe) as RF features, then block CV: v2 vs v2 + population.
Inputs (outside repo, paths via args): GUS xlsx 'ludnosc_nsp_2021.xlsx' (population per rejon/obwod, all voivodeships) and
SU_BREC_2021_OBW.shp (obwod boundaries, EPSG:2180). Areal weighting of obwod population onto 100 m squares, then sums within
300 / 1000 / 3000 m of each station and grid cell. Pipeline outputs untouched.
Writes data/processed/pop_stations.parquet, pop_grid.parquet, pop_cv_compare.json.
Run: .venv/Scripts/python.exe -X utf8 scripts/17_census_population.py <xlsx> <obw.shp>"""
import sys, json, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd, geopandas as gpd, openpyxl, shapely
from scipy.signal import fftconvolve
from lodzno2 import model as M

XLSX, SHP = sys.argv[1], sys.argv[2]
RADII, CELL = (300, 1000, 3000), 100

# 1. population per obwod: an 'obwód spisowy' row's id is its number within the preceding 'rejon statystyczny' row
rows, rej = [], None
for ws in openpyxl.load_workbook(XLSX, read_only=True).worksheets:
    for r in ws.iter_rows(min_row=8, values_only=True):
        if r[3] == "rejon statystyczny": rej = f"{int(r[4]):06d}"
        elif r[3] == "obwód spisowy": rows.append((rej + str(int(r[4])), r[5]))
pop = pd.DataFrame(rows, columns=["OBWOD", "pop"])
pop["pop"] = pd.to_numeric(pop["pop"], errors="coerce")
# ~110 obwody straddle a gmina border: listed once per gmina part in the xlsx, one polygon in the shp -> sum the parts
pop = pop.groupby("OBWOD", as_index=False)["pop"].sum(min_count=1)
obw = gpd.read_file(SHP, columns=["OBWOD"]).set_crs(2180, allow_override=True)
obw = obw.merge(pop, on="OBWOD", how="left")
print(f"obwody: shp {len(obw)}, xlsx {len(pop)}, unmatched shp {obw['pop'].isna().sum()}, non-numeric xlsx {pop['pop'].isna().sum()}; "
      f"population in polygons {obw['pop'].sum():,.0f} (NSP 2021 Poland 38 036 118)")
obw["pop"] = obw["pop"].fillna(0); obw["dens"] = obw["pop"] / obw.area
tree = shapely.STRtree(obw.geometry.values)


def pop_raster(x0, y0, nx, ny):
    """Population per 100 m square (areal weighting), squares with lower-left corner x0 + i*CELL, y0 + j*CELL; array [j, i]."""
    i, j = np.meshgrid(np.arange(nx), np.arange(ny)); i, j = i.ravel(), j.ravel()
    sq = shapely.box(x0 + i * CELL, y0 + j * CELL, x0 + (i + 1) * CELL, y0 + (j + 1) * CELL)
    s, o = tree.query(sq, predicate="intersects")
    a = shapely.area(shapely.intersection(sq[s], obw.geometry.values[o])) * obw.dens.values[o]
    out = np.zeros(nx * ny); np.add.at(out, s, a); return out.reshape(ny, nx)


def kernel(r):
    k = int(np.ceil(r / CELL)); u = np.arange(-k, k + 1) * CELL
    return (np.add.outer(u ** 2, u ** 2) <= r ** 2).astype(float)


def sums(R):
    return {f"pop_{r}": fftconvolve(R, kernel(r), mode="same") for r in RADII}


# 2. stations: window centred on the station's square
st = pd.read_parquet("data/processed/stations_predictors_2024.parquet")[["station_code", "x", "y"]]
m = int(np.ceil(max(RADII) / CELL)); recs = []
for c, x, y in st.itertuples(index=False):
    R = pop_raster(x - CELL / 2 - m * CELL, y - CELL / 2 - m * CELL, 2 * m + 1, 2 * m + 1)
    recs.append({"station_code": c} | {k: float(v[m, m]) for k, v in sums(R).items()})
PS = pd.DataFrame(recs); PS.to_parquet("data/processed/pop_stations.parquet", index=False)
# 3. Lodz grid: cell centres at ..50, so squares share the grid's edges
G = pd.read_parquet("data/processed/predictors.parquet", columns=["cell_id", "x", "y"])
x0, y0 = G.x.min() - CELL / 2 - m * CELL, G.y.min() - CELL / 2 - m * CELL
nx, ny = int((G.x.max() - G.x.min()) / CELL) + 1 + 2 * m, int((G.y.max() - G.y.min()) / CELL) + 1 + 2 * m
R = pop_raster(x0, y0, nx, ny); S = sums(R)
ii, jj = ((G.x - CELL / 2 - x0) / CELL).round().astype(int), ((G.y - CELL / 2 - y0) / CELL).round().astype(int)
PG = G[["cell_id"]].assign(**{k: v[jj, ii] for k, v in S.items()}); PG.to_parquet("data/processed/pop_grid.parquet", index=False)
lodz_in_grid = R[m:-m, m:-m].sum()
print("stations:", PS.drop(columns="station_code").describe().round(0).loc[["min", "50%", "max"]].to_dict())
print(f"grid: population inside grid bbox {lodz_in_grid:,.0f}; pop_1000 median {np.median(S['pop_1000'][jj, ii]):,.0f}")
# self-check: square-by-square weighting == one direct intersection of the whole window with the obwody
win = shapely.box(x0, y0, x0 + nx * CELL, y0 + ny * CELL); hit = obw[obw.intersects(win)]
direct = float((hit.intersection(win).area * hit.dens).sum()); assert abs(direct - R.sum()) / direct < 1e-6, (direct, R.sum())
print(f"self-check ok: window population {direct:,.0f} (direct) vs {R.sum():,.0f} (squares)")

# 4. block CV: v2 (OSM + S5P) vs v2 + population, same folds/seeds as 06/15
d0 = pd.read_parquet("data/processed/no2_stations_2024.parquet"); P = pd.read_parquet("data/processed/stations_predictors_2024.parquet")
d = d0.merge(P.drop(columns=["x", "y"]), on="station_code")
X = M.features(P.drop(columns=["x", "y"])).set_axis(P.station_code.to_numpy().astype(str)).loc[d.station_code.astype(str)]
X["s5p_no2_umol"] = pd.read_parquet("data/processed/s5p_stations.parquet").set_index("station_code").s5p_no2_umol.loc[d.station_code].to_numpy()
pcols = [f"pop_{r}" for r in RADII]; Xp = X.assign(**{c: PS.set_index("station_code")[c].loc[d.station_code].to_numpy() for c in pcols})
y = d.no2_mean.to_numpy(); lodz = d.city.astype(str).str.contains("Łódź").to_numpy(); out = {}
for name, XX in {"v2": X, "v2+pop": Xp}.items():
    oof = np.array([M.cv_predict(XX.to_numpy(), y, M.block_folds(d.x, d.y, 5, 60_000, s), s) for s in range(5)])
    r = {"all": pd.DataFrame([M.metrics(y, o) for o in oof]).mean().round(3).to_dict()}
    for t in ["tło", "komunikacyjna"]:
        mm = (d.station_type == t).to_numpy(); r[t] = pd.DataFrame([M.metrics(y[mm], o[mm]) for o in oof]).mean().round(3).to_dict()
    r["q80"] = round(M.interval_halfwidth(np.abs(oof - y).ravel(), .8), 2)
    r["lodz_oof"] = dict(zip(d.station_code[lodz], oof.mean(0)[lodz].round(1)))
    out[name] = r
    print(name, {k: r["all"][k] for k in ("R2", "RMSE", "bias")}, "| tło R2", r["tło"]["R2"], "| kom. R2", r["komunikacyjna"]["R2"], "RMSE", r["komunikacyjna"]["RMSE"], "| q80", r["q80"], "| Lodz", r["lodz_oof"])
rf = M.new_rf(0, 600).fit(Xp.to_numpy(), y); imp = pd.Series(rf.feature_importances_, index=Xp.columns).sort_values(ascending=False)
out["pop_importance_rank"] = {c: int(list(imp.index).index(c)) + 1 for c in pcols}; out["top5"] = imp.head(5).round(3).to_dict()
out["spearman_pop_obs"] = {c: round(float(pd.Series(Xp[c].to_numpy()).corr(pd.Series(y), method="spearman")), 2) for c in pcols}
print("importance rank:", out["pop_importance_rank"], "| spearman vs obs:", out["spearman_pop_obs"])
json.dump(out, open("data/processed/pop_cv_compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
