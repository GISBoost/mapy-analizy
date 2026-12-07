"""Validation of the model's traffic signal: 24 h traffic counts from the Lodz strategic noise map 2022-2027
(tables 17-18, points PD1-PD30) vs the arterial increment (art_inc) and NO2 of the nearest 100 m grid cell.
No NO2 is measured at these points: this checks whether the model's road effect follows traffic volume, not concentrations.
Needs pdftotext (poppler) and data/raw/ruch_lodz/WOSR_mapaakust_2022-2027__20230901.pdf (manual download, see SOURCES.md).
Writes data/processed/traffic_check.csv, traffic_check.json, outputs/fig5_traffic_check.png.
Run: py -X utf8 scripts/19_traffic_check.py  (after 06)"""
import json, re, subprocess
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

PDF = "data/raw/ruch_lodz/WOSR_mapaakust_2022-2027__20230901.pdf"
txt = subprocess.run(["pdftotext", "-enc", "UTF-8", "-raw", "-f", "34", "-l", "35", PDF, "-"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r", "")
num = r"(\d+(?:,\d+)?)"
# table 17: "1. PD1 10-11.05.2022 5741334,219 6606211,070 4,0 69,7 64,4 24h" (PL-2000 zone 6: northing, easting)
t17 = re.findall(rf"^\d+\. (PD\d+) (\S+) {num} {num} {num} {num} {num} 24h$", txt, re.M)
# table 18: "1. PD1 15482 400 532 40 60 1010 53 143 1 1" (cat 1, 2, 3, 4a, 4b day 6-22; same night 22-6)
t18 = re.findall(r"^\d+\. (PD\d+)((?: \d+){10})$", txt, re.M)
assert len(t17) == len(t18) == 30, (len(t17), len(t18))
f = lambda s: float(s.replace(",", "."))
p = pd.DataFrame([{"pd": r[0], "date": r[1], "n2000": f(r[2]), "e2000": f(r[3]), "laeq_d": f(r[5])} for r in t17])
c = pd.DataFrame([[r[0]] + [int(v) for v in r[1].split()] for r in t18], columns=["pd"] + [f"{k}_{t}" for t in ("d", "n") for k in ("k1", "k2", "k3", "k4a", "k4b")])
d = p.merge(c, on="pd")
d["veh_24h"] = d.filter(regex="^k").sum(axis=1)
d["heavy_24h"] = d.k3_d + d.k3_n

g = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.e2000, d.n2000), crs=2177).to_crs(2180)
city = gpd.read_file("data/interim/boundary.gpkg").to_crs(2180).union_all()
assert g.within(city).all(), "PD point outside Lodz: check coordinate order"
gp = pd.read_parquet("data/processed/no2_grid_pred.parquet")
cells = gpd.GeoDataFrame(gp, geometry=gpd.points_from_xy(gp.x, gp.y), crs=2180)
j = gpd.sjoin_nearest(g, cells, distance_col="d_cell").drop(columns=["index_right", "x", "y"])
roads = gpd.read_file("data/interim/roads.gpkg").to_crs(2180)
j["d_road"] = j.geometry.apply(lambda q: roads.distance(q).min())

res = {"source": "Strategiczna mapa hałasu Łodzi 2022-2027, tab. 17-18", "n": len(j)}
for y in ("art_inc", "no2"):
    for x in ("veh_24h", "heavy_24h"):
        r = spearmanr(j[x], j[y]); res[f"spearman_{x}_{y}"] = {"rho": round(r.statistic, 2), "p": round(r.pvalue, 3)}
lo, hi = j[j.veh_24h < 12000], j[j.veh_24h > 25000]
res["bins"] = {k: {"n": len(v), "veh_24h_mean": int(v.veh_24h.mean()), "art_inc_mean": round(v.art_inc.mean(), 1), "no2_mean": round(v.no2.mean(), 1)} for k, v in (("lt_12k", lo), ("gt_25k", hi))}
res["d_cell_max_m"], res["d_road_max_m"] = round(j.d_cell.max()), round(j.d_road.max())
j.drop(columns="geometry").to_csv("data/processed/traffic_check.csv", index=False, encoding="utf-8")
json.dump(res, open("data/processed/traffic_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))

fig, ax = plt.subplots(figsize=(7, 6.2))
ax.scatter(j.veh_24h / 1000, j.art_inc, s=30, c="#d73027", edgecolor="k", lw=.3)
for r in j.itertuples(): ax.annotate(r.pd, (r.veh_24h / 1000, r.art_inc), fontsize=6, xytext=(3, 2), textcoords="offset points", color="#555")
a, b = np.polyfit(j.veh_24h / 1000, j.art_inc, 1); xs = np.linspace(0, j.veh_24h.max() / 1000 * 1.05, 50)
ax.plot(xs, a * xs + b, "k-", lw=1, label=f"OLS: y = {a:.2f}x + {b:.1f}")
s = res["spearman_veh_24h_art_inc"]
ax.set_title(f"Przyrost NO2 od arterii w modelu v3 a natężenie ruchu\nSpearman ρ = {s['rho']:.2f} (p = {s['p']:.3f}), n = {len(j)}")
ax.set_xlabel("natężenie ruchu, liczenie 24 h, maj–czerwiec 2022 [tys. pojazdów/dobę]"); ax.set_ylabel("przyrost od arterii w modelu (art_inc) [µg/m³]"); ax.legend(fontsize=8)
fig.text(0.01, 0.005, "Jak czytać: punkt = punkt pomiaru hałasu PD z mapy akustycznej Łodzi; oś X: zmierzona liczba pojazdów w ciągu doby (wszystkie kategorie); oś Y: ile NO2 model przypisuje\n"
         "arteriom w najbliższej komórce 100 m. Gdyby model znał natężenie, punkty układałyby się wzdłuż rosnącej linii. W punktach PD nie mierzono NO2.\n"
         "Źródło: Strategiczna mapa hałasu Łodzi 2022–2027 (UMŁ), tab. 17–18; model v3. Skrypt: scripts/19_traffic_check.py", fontsize=6.5, va="bottom", color="#333")
fig.subplots_adjust(bottom=0.2); fig.savefig("outputs/fig5_traffic_check.png", dpi=130); plt.close(fig)
