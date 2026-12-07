"""QC: raport markdown + mapy PNG (siatka, drogi, stacje, model, szkoły) -> outputs/. Każdy PNG ma podpis "Jak czytać"."""
import sys, json, yaml, pathlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
OUT = pathlib.Path("outputs"); OUT.mkdir(exist_ok=True)
SCRIPT = "scripts/08_qc_report.py"
TC = {"tło": "#4575b4", "komunikacyjna": "#d73027", "przemysłowa": "#fdae61"}

def save(fig, name, how):
    fig.text(0.01, 0.005, "Jak czytać: " + how + f"\nŹródło: patrz data/raw/SOURCES.md. Skrypt: {SCRIPT}", fontsize=7, va="bottom", color="#333", wrap=True)
    fig.subplots_adjust(bottom=0.13); fig.savefig(OUT / name, dpi=130); plt.close(fig)

grid = gpd.read_file("data/interim/grid.gpkg"); pred = pd.read_parquet("data/processed/predictors.parquet")
bnd = gpd.read_file("data/interim/boundary.gpkg"); roads = gpd.read_file("data/interim/roads.gpkg") if pathlib.Path("data/interim/roads.gpkg").exists() else None
st = pd.read_parquet(f"data/processed/no2_stations_{year}.parquet"); sp = pd.read_parquet(f"data/processed/stations_predictors_{year}.parquet")
sch = gpd.read_file("data/processed/schools_lodz.gpkg", layer="schools"); nog = pd.read_csv("data/processed/schools_lodz_not_geocoded.csv")
gp = pd.read_parquet("data/processed/no2_grid_pred.parquet"); cv = json.load(open("data/processed/model_cv.json", encoding="utf-8"))
oof = pd.read_parquet("data/processed/cv_oof.parquet"); ex = pd.read_parquet("data/processed/schools_exposure.parquet")
sct = json.load(open("data/processed/sct_summary.json", encoding="utf-8")); Z = gpd.read_file("data/processed/sct_zones.gpkg")
problems = []

# --- Rys. 1: siatka + drogi major/secondary + szkoły + stacje łódzkie
fig, ax = plt.subplots(figsize=(8, 9))
m = pred.merge(grid[["cell_id", "geometry"]], on="cell_id"); g = gpd.GeoDataFrame(m, geometry="geometry", crs=2180)
g.plot(column="road_secondary_len_300", ax=ax, cmap="Greys", lw=0, legend=True, legend_kwds={"label": "długość dróg secondary w buforze 300 m [m]", "shrink": 0.6})
bnd.boundary.plot(ax=ax, color="k", lw=0.8)
sch.plot(ax=ax, color="#e6550d", markersize=5, label="szkoły i przedszkola (SIO 2024)")
sl = st[st.city.astype(str).str.contains("Łódź")]; ax.scatter(sl.x, sl.y, c="#2b8cbe", s=90, marker="^", edgecolor="k", label="stacje GIOŚ NO2", zorder=5)
ax.legend(loc="lower left", fontsize=8); ax.set_axis_off(); ax.set_title("Siatka 100 m, predyktor dróg, szkoły i stacje")
save(fig, "fig1_grid_predictors.png", "każdy kwadrat to komórka 100 m; ciemniejszy = więcej dróg drugorzędnych w promieniu 300 m (to klasa głównych arterii Łodzi w OSM). Czarna linia: granica miasta.")

# --- Rys. 2: stacje w Polsce
fig, ax = plt.subplots(figsize=(8, 8)); s2 = st[st.ok]
for t, c in TC.items():
    q = s2[s2.station_type == t]; sc = ax.scatter(q.x, q.y, s=20 + 6 * q.no2_mean, c=c, alpha=.8, edgecolor="k", lw=.3, label=f"{t} (n={len(q)})")
ax.set_aspect("equal"); ax.legend(fontsize=8); ax.set_title(f"Stacje GIOŚ NO2 {year} użyte do uczenia (EPSG:2180)"); ax.set_xticks([]); ax.set_yticks([])
save(fig, "fig2_stations_pl.png", "punkt = stacja z pokryciem godzin >= 75%; rozmiar rośnie ze średnią roczną NO2; kolor = typ stacji wg GIOŚ.")

# --- Rys. 3: scatter walidacji
fig, ax = plt.subplots(figsize=(6.5, 6.5))
for t, c in TC.items():
    q = oof[oof.station_type == t]; ax.scatter(q.pred_spatial_cv, q.obs, c=c, s=26, alpha=.85, edgecolor="k", lw=.3, label=f"{t} (n={len(q)})")
a, b = np.polyfit(oof.pred_spatial_cv, oof.obs, 1); xs = np.linspace(0, max(oof.obs.max(), oof.pred_spatial_cv.max()) + 2, 50)
ax.plot(xs, a * xs + b, "k-", lw=1, label=f"OLS: y={a:.2f}x+{b:.1f}"); ax.plot(xs, xs, "k:", lw=.8, label="1:1")
r = cv["spatial_cv_all"]; ax.set_title(f"Walidacja blokowa: R²={r['R2']:.2f}, RMSE={r['RMSE']:.1f} µg/m³ ({r['%RMSE']:.0f}% średniej)")
ax.set_xlabel("model (predykcja out-of-fold) [µg/m³]"); ax.set_ylabel("pomiar GIOŚ, średnia roczna [µg/m³]"); ax.legend(fontsize=8)
save(fig, "fig3_cv_scatter.png", "oś X: co model przewidział dla stacji, której NIE widział (bloki 60 km); oś Y: pomiar. Punkty na linii 1:1 = idealnie. Linia ciągła: regresja OLS. Kolor: typ stacji.")

# --- Rys. 4: mapa NO2 + strefy + szkoły
fig, ax = plt.subplots(figsize=(8, 9))
gg = gpd.GeoDataFrame(gp.merge(grid[["cell_id", "geometry"]], on="cell_id"), geometry="geometry", crs=2180)
gg.plot(column="no2", ax=ax, cmap="YlOrRd", lw=0, legend=True, legend_kwds={"label": "modelowane NO2, średnia roczna [µg/m³]", "shrink": 0.6})
Z.boundary.plot(ax=ax, color="#1a1a1a", lw=1.2); bnd.boundary.plot(ax=ax, color="#555", lw=.6)
ax.scatter(sl.x, sl.y, c="#2b8cbe", s=90, marker="^", edgecolor="k", zorder=5); ax.set_axis_off()
ax.set_title(f"Modelowane NO2 {year} (metoda v3)\nRF + tło S5P + korekta resztami; kandydackie strefy ({sct['basis']})")
save(fig, "fig4_no2_map.png", f"kolor = średnia roczna NO2 modelu w komórce 100 m, przedział 80% ma ±{cv['interval_halfwidth_80']} µg/m³ (stała szerokość z reszt CV). Czarne kontury: obszary kandydackie (wygładzone 500 m, próg {sct['threshold']} µg/m³). Trójkąty: stacje GIOŚ w Łodzi.")

# --- korelacje (Spearman) predyktorów ze średnią NO2 na stacjach
d = st[st.ok].merge(sp.drop(columns=["x", "y"]), on="station_code")
cols = [c for c in sp.columns if c not in ("station_code", "x", "y", "dist_centre")]
cor = pd.Series({c: spearmanr(d[c].fillna(1000 if c.startswith("dist_") else 0), d.no2_mean).statistic for c in cols}).sort_values(key=abs, ascending=False)

# --- kontrole predyktorów siatki
nan_cols = pred.isna().sum(); nan_cols = nan_cols[nan_cols > 0]
nearest = lambda x, y: pred.iloc[np.argmin(np.hypot(pred.x - x, pred.y - y))]
cen = pred[pred.dist_centre < 1500]; per = pred[pred.dist_centre > 9000]
if len(nan_cols) and set(nan_cols.index) != {"dist_road_major"}: problems.append(f"NaN w predyktorach siatki: {nan_cols.to_dict()}")
if pred.dist_road_major.isna().any(): problems.append(f"dist_road_major = NaN w {int(pred.dist_road_major.isna().sum())} komórkach (brak drogi major w obszarze; model cenzuruje do {1000} m)")
out_g = sch[~sch.within(bnd.union_all())]
if len(out_g): problems.append(f"{len(out_g)} szkół (geokodowanie przez adresy OSM) leży poza granicą miasta")
if len(nog): problems.append(f"{len(nog)} placówek SIO bez współrzędnych (lista: data/processed/schools_lodz_not_geocoded.csv); uczniowie w nich: {int(nog.ucz_ogolem.fillna(0).sum())}")
miss = sorted(set(st[st.ok].station_code) - set(sp.station_code))
if miss: problems.append(f"{len(miss)} stacji ok bez predyktorów: {miss[:10]}")
if cv["spatial_cv_all"]["R2"] < 0.3: problems.append(f"Niskie R² w CV blokowej ({cv['spatial_cv_all']['R2']:.2f}); model niewiele lepszy niż średnia")
tr = cv.get("spatial_cv_komunikacyjna")
if tr and tr["bias"] < -3: problems.append(f"Model zaniża stacje komunikacyjne (średni błąd {tr['bias']:.1f} µg/m³): nie odróżnia ulicy od tła")
if ex.no2_mean_100.isna().any(): problems.append(f"{int(ex.no2_mean_100.isna().sum())} placówek bez komórek siatki w buforze 100 m")
if sct["pupils_missing"]: problems.append(f"{sct['pupils_missing']} szkół bez liczby uczniów w SIO (liczone jako 0)")
w = lambda x: f"{x:.2f}"

L = [f"# Raport QC: NO2 przy łódzkich szkołach (rok bazowy {year})", "", "Wygenerowano `scripts/08_qc_report.py`. Wersja robocza, wyniki modelowe, nie pomiary.", "",
     "## 1. Liczebności", "",
     f"- Siatka 100 m: {len(grid)} komórek ({int(grid.inside.sum())} z centroidem w granicy), powierzchnia miasta {bnd.area.sum()/1e6:.1f} km²",
     f"- Predyktory siatki: {pred.shape[0]} × {pred.shape[1]-3} cech; kolumny z NaN: {len(nan_cols)} ({', '.join(nan_cols.index) or 'brak'})",
     f"- Stacje NO2 {year}: {len(st)} (pokrycie ≥ 75%: {int(st.ok.sum())}); typy: {st[st.ok].station_type.value_counts().to_dict()}; obszar: {st[st.ok].area_type.value_counts().to_dict()}",
     f"- Stacje w Łodzi: " + "; ".join(f"{r.name} ({r.station_type}, {r.no2_mean:.1f} µg/m³, kod {r.eea_code})" for r in sl.itertuples()),
     f"- Stacje z predyktorami: {len(sp)}", f"- Placówki SIO w Łodzi: {len(sch) + len(nog)}, zgeokodowane: {len(sch)} ({100*len(sch)/(len(sch)+len(nog)):.0f}%), bez współrzędnych: {len(nog)}", "",
     "## 2. Kontrole predyktorów siatki", "",
     f"- Centrum (<1,5 km od Pl. Wolności) vs peryferie (>9 km): udział zabudowy 500 m = {w(cen.bldg_share_500.mean())} vs {w(per.bldg_share_500.mean())}; długość dróg secondary 500 m = {cen.road_secondary_len_500.mean():.0f} vs {per.road_secondary_len_500.mean():.0f} m; major 500 m = {cen.road_major_len_500.mean():.0f} vs {per.road_major_len_500.mean():.0f} m",
     "- Uwaga: w centrum Łodzi arterie (al. Mickiewicza, Kościuszki, Piłsudskiego) mają w OSM klasę `secondary`, nie `primary`; klasa `major` ich nie widzi. Model używa klasy pochodnej `arterial` = major + secondary.",
     f"- Zakresy (min / mediana / max): " + "; ".join(f"{c} {pred[c].min():.0f}/{pred[c].median():.0f}/{pred[c].max():.0f}" for c in ["road_major_len_500", "road_secondary_len_500", "road_minor_len_500"]) + "; " + "; ".join(f"{c} {pred[c].min():.2f}/{pred[c].median():.2f}/{pred[c].max():.2f}" for c in ["bldg_share_500", "lu_residential_500", "lu_green_500"]), "",
     "## 3. Korelacje predyktorów z NO2 na stacjach (Spearman, n=" + str(len(d)) + ")", "", "| predyktor | ρ |", "|---|---|"] + [f"| {c} | {v:+.2f} |" for c, v in cor.head(12).items()] + [
     "", "## 4. Model i walidacja", "", f"Stacje w modelu: {cv['n']}, Random Forest, CV blokowa (bloki 60 km, {cv['k']} foldów × {cv['seeds']} powtórzeń).", "",
     "| zestaw | n | RMSE | MAE | R² | %RMSE | bias |", "|---|---|---|---|---|---|---|"]
for k in [k for k in cv if k.startswith(("spatial_cv", "random_cv", "baseline"))]:
    m_ = cv[k]; L.append(f"| {k} | {int(m_['n'])} | {m_['RMSE']:.2f} | {m_['MAE']:.2f} | {m_['R2']:.2f} | {m_['%RMSE']:.0f}% | {m_['bias']:+.2f} |")
L += ["", f"Przedział 80%: ±{cv['interval_halfwidth_80']} µg/m³ (kwantyl |reszt| z CV blokowej); pokrycie na foldach niewidzianych: {cv['interval_coverage_heldout_80']:.0%}.",
      "Najważniejsze cechy (RF): " + ", ".join(f"{k} ({v})" for k, v in list(cv["top_features"].items())[:6]), "",
      f"Predykcja siatki Łodzi: min {cv['grid_pred']['min']}, mediana {cv['grid_pred']['50%']}, max {cv['grid_pred']['max']} µg/m³.", "",
      "## 5. Narażenie szkół i strefy kandydackie", "",
      f"- Szkoły i przedszkola z narażeniem: {sct['schools_total']}, uczniów łącznie {sct['pupils_total']} (bez liczby uczniów: {sct['pupils_missing']} szkół)",
      f"- Uczniowie w placówkach ze średnią modelu (bufor 100 m) ≥ 10 µg/m³: {sct['pupils_mean100_ge_10']}; ≥ 15: {sct['pupils_mean100_ge_15']}; ≥ 20: {sct['pupils_mean100_ge_20']}",
      f"- Z uwzględnieniem przedziału 80%: pewnie ≥ 20 (dolna granica): {sct['pupils_certain_ge_20 (lo>=20)']}; możliwe ≥ 20 (górna granica): {sct['pupils_possible_ge_20 (hi>=20)']}",
      f"- Strefy kandydackie: {sct['n_zones']}, razem {sct['zones_area_km2']} km² z {sct['city_area_km2']} km²; podstawa progu: `{sct['basis']}` ({sct['threshold']} µg/m³). Szkoły w strefach: {sct['schools_in_zones']}, uczniowie: {sct['pupils_in_zones']}", "",
      "Scenariusz czułości (usunięcie udziału przyrostu NO2 od arterii w strefach; NIE prognoza):", "", "| udział usunięty | uczniowie ≥ 20 | uczniowie ≥ 15 | śr. spadek w strefach |", "|---|---|---|---|"]
L += [f"| {k} | {v['pupils_ge_20']} | {v['pupils_ge_15']} | {v['mean_drop_in_zones']} µg/m³ |" for k, v in sct["sensitivity_art_share_removed"].items()]
tc_path = pathlib.Path("data/processed/traffic_check.json")
if tc_path.exists():  # written by scripts/19_traffic_check.py
    tc = json.load(open(tc_path, encoding="utf-8")); s = tc["spearman_veh_24h_art_inc"]; lo_, hi_ = tc["bins"]["lt_12k"], tc["bins"]["gt_25k"]
    L += ["", "## 5a. Sygnał ruchu: liczenia 24 h z mapy hałasu Łodzi (walidacja, nie pomiar NO2)", "",
          f"- {tc['n']} punktów PD (maj–czerwiec 2022), najbliższa komórka siatki (≤ {tc['d_cell_max_m']} m). Przyrost od arterii a liczba pojazdów na dobę: Spearman ρ = {s['rho']:.2f} (p = {s['p']}); ciężarowe: ρ = {tc['spearman_heavy_24h_art_inc']['rho']:.2f} (p = {tc['spearman_heavy_24h_art_inc']['p']}).",
          f"- Ulice < 12 tys. poj./dobę (n = {lo_['n']}, średnio {lo_['veh_24h_mean']}): przyrost {lo_['art_inc_mean']} µg/m³; > 25 tys. (n = {hi_['n']}, średnio {hi_['veh_24h_mean']}): {hi_['art_inc_mean']} µg/m³. Ruch ok. {hi_['veh_24h_mean']/lo_['veh_24h_mean']:.0f}×, przyrost {hi_['art_inc_mean']/lo_['art_inc_mean']:.1f}×.",
          "- Rozrzut w obie strony: część cichych ulic dostaje przyrost jak arterie, część ulic z 15–21 tys. poj./dobę prawie zero. Model widzi geometrię dróg OSM, nie natężenie. Rysunek: `outputs/fig5_traffic_check.png`."]
    if s["rho"] < 0.6: problems.append(f"Przyrost od arterii słabo związany z natężeniem ruchu (ρ = {s['rho']:.2f}, n = {tc['n']} liczeń 24 h): ciche ulice mogą być przeszacowane, ruchliwe niedoszacowane")
L += ["", "## 6. Problemy i ostrzeżenia", ""] + ([f"- {p}" for p in problems] or ["- brak wykrytych"]) + ["", "## 7. Rysunki", ""] + [f"- `outputs/{f}`" for f in ("fig1_grid_predictors.png", "fig2_stations_pl.png", "fig3_cv_scatter.png", "fig4_no2_map.png") + (("fig5_traffic_check.png",) if tc_path.exists() else ())]
(OUT / "QC_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
