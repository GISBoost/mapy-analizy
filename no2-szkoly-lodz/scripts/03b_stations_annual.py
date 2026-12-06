"""Archiwum godzinowe GIOŚ (2024_NO2_1g.xlsx) -> średnie roczne NO2 (pokrycie >=75%) + metadane -> data/processed/no2_stations_<rok>.parquet"""
import sys, yaml, pathlib, pandas as pd, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2 import stations as S

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
raw = pd.read_excel(f"data/raw/gios_archive2024/{year}_NO2_1g.xlsx", header=None)
codes = raw.iloc[1, 1:].tolist()
body = raw.iloc[6:].copy(); body.columns = ["time"] + codes
body["time"] = pd.to_datetime(body["time"]) - pd.Timedelta(hours=1)   # etykieta = koniec godziny -> początek, by 1.01 00:00-24:00 = 2024
long = body.melt("time", var_name="station", value_name="no2")
long["no2"] = pd.to_numeric(long["no2"], errors="coerce")
neg = long.no2 < 0; print("ujemne wartości:", int(neg.sum())); long.loc[neg, "no2"] = np.nan
ann = S.annual_mean_from_hourly(long, year=year).rename(columns={"station": "station_code"})

meta = pd.read_csv("data/raw/gios_stations_meta.csv")
st = ann.merge(meta[["station_code", "eea_code", "name", "station_type", "area_type", "voivodeship", "city", "lat", "lon"]], on="station_code", how="left")
print("bez metadanych:", int(st.name.isna().sum()), "| bez współrzędnych:", int(st.lat.isna().sum()))

# kontrola krzyżowa z oficjalnymi statystykami GIOŚ (dostępne tylko dla części stacji)
off = pd.read_csv("data/raw/gios_stats_no2.csv"); off = off[off.year == year][["station_code", "no2_mean", "coverage_pct"]].rename(columns={"no2_mean": "no2_mean_gios", "coverage_pct": "coverage_pct_gios"})
st = st.merge(off, on="station_code", how="left")
c = st.dropna(subset=["no2_mean_gios"]); dd = (c.no2_mean - c.no2_mean_gios)
print(f"kontrola vs statystyki GIOŚ: n={len(c)}, max|różnica|={dd.abs().max():.3f} µg/m3, mediana={dd.abs().median():.3f}")

st = st[st.lat.notna()]
g = S.to_geo(st, crs_out=cfg["crs"]); st["x"] = g.geometry.x.values; st["y"] = g.geometry.y.values
st["source"] = "GIOS_archiwum_1g"
st.to_parquet(f"data/processed/no2_stations_{year}.parquet", index=False)
print(f"stacji: {len(st)}, ok (pokrycie>=75%): {int(st.ok.sum())}; typy:", st[st.ok].station_type.value_counts().to_dict(), "| obszar:", st[st.ok].area_type.value_counts().to_dict())
print("NO2 średnie roczne ok: min/med/max =", st[st.ok].no2_mean.agg(["min", "median", "max"]).round(1).tolist())
print(st[st.city.astype(str).str.contains("Łódź")][["station_code", "eea_code", "name", "station_type", "no2_mean", "coverage", "ok"]].round(2).to_string())
