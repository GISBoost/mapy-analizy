"""Predyktory OSM dla stacji NO2 (cała PL) przez Overpass.
  py scripts/05_station_predictors.py fetch <część> <liczba_części>   # pobranie do cache (wolne; można równolegle)
  py scripts/05_station_predictors.py build                            # predyktory z cache -> data/processed/stations_predictors_<rok>.parquet
"""
import sys, yaml, pathlib, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from lodzno2 import overpass
from lodzno2.predictors import build_predictors

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); year = cfg["year"]
st = pd.read_parquet(f"data/processed/no2_stations_{year}.parquet"); st = st[st.ok].sort_values("station_code").reset_index(drop=True)
mode = sys.argv[1]
if mode == "fetch":
    part, n = int(sys.argv[2]), int(sys.argv[3])
    for i, r in enumerate(st.itertuples()):
        if i % n != part: continue
        overpass.fetch(r.lon, r.lat, first_url=part); print(i, r.station_code, flush=True)
else:
    parts = []
    for r in st.itertuples():
        R, B, L = overpass.to_layers(overpass.fetch(r.lon, r.lat), cfg)   # z cache; brak cache = pobranie
        parts.append(build_predictors(st[st.station_code == r.station_code], R, B, L, cfg, id_col="station_code"))
        print(r.station_code, flush=True)
    P = pd.concat(parts, ignore_index=True)
    P.to_parquet(f"data/processed/stations_predictors_{year}.parquet", index=False)
    print(P.shape, "NaN:", int(P.isna().sum().sum()))
