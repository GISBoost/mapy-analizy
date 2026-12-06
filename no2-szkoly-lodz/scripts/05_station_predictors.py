"""Predyktory OSM dla stacji NO2 (cała PL) z lokalnych ekstraktów Geofabrik (ta sama migawka OSM co siatka), równolegle.
  py scripts/05_station_predictors.py [liczba_procesów] [tylko_woj_np_lodzkie]  -> data/processed/stations_predictors_<rok>.parquet
Ograniczenie: stacje < ~1,1 km od granicy województwa tracą OSM po drugiej stronie (ekstrakty są przycięte do granicy)."""
import os, sys, yaml, pathlib, time, warnings
os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "1500")   # indeks węzłów GDAL w RAM (domyślnie spill na dysk po 100 MB: 6 procesów dławi dysk)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
from lodzno2 import osm
from lodzno2.predictors import build_predictors
from lodzno2.schools import _fold

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
CACHE = pathlib.Path("data/interim/stpred")


def pbf_for(woj):
    k = _fold(woj).replace(" ", "-")
    return "data/raw/lodzkie-latest.osm.pbf" if k == "lodzkie" else f"data/raw/osm_woj/{k}.osm.pbf"


def one(row):
    warnings.filterwarnings("ignore")
    code, lon, lat, woj, x, y = row
    t = time.time()
    R, B, L = osm.load_layers_around(pbf_for(woj), lon, lat, CFG)
    st = pd.DataFrame({"station_code": [code], "x": [x], "y": [y]})
    df = build_predictors(st, R, B, L, CFG, id_col="station_code")
    df.to_parquet(CACHE / f"{code}.parquet", index=False)   # wynik na stację: skrypt jest wznawialny
    return (code, len(R), len(B), round(time.time() - t))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    year = CFG["year"]
    S = pd.read_parquet(f"data/processed/no2_stations_{year}.parquet"); S = S[S.ok].sort_values("station_code").reset_index(drop=True)
    only = sys.argv[2] if len(sys.argv) > 2 else None
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = [(r.station_code, r.lon, r.lat, r.voivodeship, r.x, r.y) for r in S.itertuples() if not (CACHE / f"{r.station_code}.parquet").exists() and pathlib.Path(pbf_for(r.voivodeship)).exists() and (only is None or only in pbf_for(r.voivodeship))]
    print(f"stacji ok: {len(S)}, z dostępnym PBF: {len(todo)}", flush=True)
    todo.sort(key=lambda t: -pathlib.Path(pbf_for(t[3])).stat().st_size)   # największe pliki najpierw
    with ProcessPoolExecutor(n) as ex:
        for info in ex.map(one, todo):
            print(info, flush=True)
    files = [CACHE / f"{c}.parquet" for c in S.station_code if (CACHE / f"{c}.parquet").exists()]
    P = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    P.to_parquet(f"data/processed/stations_predictors_{year}.parquet", index=False)
    print(P.shape, "NaN:", int(P.isna().sum().sum()), "| bez PBF/predyktorów:", len(set(S.station_code) - set(P.station_code)))
