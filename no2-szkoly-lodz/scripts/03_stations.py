"""Stacje NO2 w PL: metadane GIOŚ + oficjalne średnie roczne -> data/raw (CSV). Wymaga sieci, wolne (limit API)."""
import sys, yaml, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2 import stations as S

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
api, cache = cfg["sources"]["gios_api"], "data/raw/gios_cache"
meta = S.fetch_station_metadata(api, cache)
meta.to_csv("data/raw/gios_stations_meta.csv", index=False, encoding="utf-8")
print("stacje (meta):", meta.shape)
stats = S.fetch_annual_stats(api, "NO2", cache)
stats.to_csv("data/raw/gios_stats_no2.csv", index=False, encoding="utf-8")
print("statystyki NO2:", stats.shape, "lata:", stats.year.min(), "-", stats.year.max())
