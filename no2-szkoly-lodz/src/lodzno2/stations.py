"""Stacje pomiarowe NO2: GIOŚ API v1 (zweryfikowane na żywo 2026-12-06) -> tabela rocznych średnich.

Endpointy (https://api.gios.gov.pl/pjp-api/v1/rest, JSON-LD, pola po polsku):
  metadata/stations   - kod stacji, kod międzynarodowy (EEA), typ stacji, typ obszaru, współrzędne
  statistics/getStatisticsForPollutants?indicator=NO2 - oficjalne średnie roczne + kompletność od 2000 r.
  archivalData/getDataForAllStationsByYearAndVoivodeship - szereg godzinowy (500 rekordów/stronę, wolne)
API ma limit wywołań (HTTP 429): stąd odstęp między zapytaniami, backoff i cache stron na dysku.
"""
import hashlib
import json
import pathlib
import time

import geopandas as gpd
import pandas as pd
import requests

MIN_COVERAGE = 0.75  # min. udział ważnych godzin w roku (dyrektywa 2008/50/WE: 75% dla średniej rocznej)
_last_call = [0.0]


def _get(url, params=None, cache_dir=None, min_interval=4.0, retries=8):
    """GET -> JSON z odstępem, backoffem na 429/5xx i cache na dysku (klucz = url+params)."""
    key = None
    if cache_dir:
        key = pathlib.Path(cache_dir) / (hashlib.md5(json.dumps([url, params], sort_keys=True).encode()).hexdigest() + ".json")
        if key.exists():
            return json.loads(key.read_text(encoding="utf-8"))
    for a in range(retries):
        wait = min_interval - (time.time() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        try:
            r = requests.get(url, params=params, timeout=180)
        except requests.RequestException:
            time.sleep(15 * 2 ** a)
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(15 * 2 ** a, 180))
            continue
        r.raise_for_status()
        j = r.json()
        if key:
            key.parent.mkdir(parents=True, exist_ok=True)
            key.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
        return j
    raise RuntimeError(f"GIOŚ API: {retries} nieudanych prób dla {url} {params}")


def fetch_paged(api_base, path, params=None, size=500, cache_dir=None, max_pages=None):
    """Wszystkie strony endpointu -> lista rekordów (pierwszy klucz-lista odpowiedzi JSON-LD)."""
    rows, page = [], 0
    while True:
        j = _get(f"{api_base}/{path}", {**(params or {}), "page": page, "size": size}, cache_dir)
        key = next(k for k, v in j.items() if isinstance(v, list))
        rows += j[key]
        page += 1
        if page >= j.get("totalPages", 1) or (max_pages and page >= max_pages):
            return rows


def fetch_station_metadata(api_base, cache_dir=None) -> pd.DataFrame:
    """Metadane wszystkich stacji (także zamkniętych): typ stacji/obszaru, kod EEA, współrzędne WGS84."""
    d = pd.DataFrame(fetch_paged(api_base, "metadata/stations", cache_dir=cache_dir))
    d = d.rename(columns={"Kod stacji": "station_code", "Kod międzynarodowy": "eea_code", "Nazwa stacji": "name",
                          "Data uruchomienia": "opened", "Data zamknięcia": "closed", "Typ stacji": "station_type",
                          "Typ obszaru": "area_type", "Rodzaj stacji": "kind", "Województwo": "voivodeship",
                          "Miejscowość": "city", "Adres": "address", "WGS84 φ N": "lat", "WGS84 λ E": "lon"})
    d["lat"] = pd.to_numeric(d["lat"], errors="coerce")
    d["lon"] = pd.to_numeric(d["lon"], errors="coerce")
    return d


def fetch_annual_stats(api_base, indicator="NO2", cache_dir=None) -> pd.DataFrame:
    """Oficjalne statystyki roczne GIOŚ (średnia, liczba pomiarów, kompletność) dla wszystkich stacji i lat."""
    d = pd.DataFrame(fetch_paged(api_base, "statistics/getStatisticsForPollutants", {"indicator": indicator}, cache_dir=cache_dir))
    return d.rename(columns={"Rok": "year", "Kod stacji": "station_code", "Średnia [µg/m3]": "no2_mean",
                             "Liczba pomiarów": "n_valid", "Kompletność [%]": "coverage_pct",
                             "Województwo": "voivodeship_stat", "Czas uśredniania": "averaging"})


def fetch_hourly(api_base, year, voivodeship, pollution="NO2", cache_dir=None) -> pd.DataFrame:
    """Szereg godzinowy z archiwum dla województwa (WOLNE: ok. 150 stron na woj. dla NO2)."""
    rows = fetch_paged(api_base, "archivalData/getDataForAllStationsByYearAndVoivodeship",
                       {"year": year, "voivodeship": voivodeship, "pollution": pollution}, cache_dir=cache_dir)
    d = pd.DataFrame(rows).rename(columns={"Kod stanowiska": "sensor", "Data": "time", "Wartość": "no2", "Nazwa stacji": "name"})
    return d


def annual_mean_from_hourly(df: pd.DataFrame, station_col="station", time_col="time", value_col="no2",
                            year: int = 2024, min_cov: float = MIN_COVERAGE) -> pd.DataFrame:
    """Średnia roczna + pokrycie z szeregu godzinowego. Stacje poniżej progu pokrycia oznaczone ok=False."""
    d = df.copy()
    d[time_col] = pd.to_datetime(d[time_col])
    d = d[d[time_col].dt.year == year]
    hours = 8784 if pd.Timestamp(year=year, month=12, day=31).is_leap_year else 8760
    g = d.groupby(station_col)[value_col].agg(n_valid=lambda s: s.notna().sum(), no2_mean="mean")
    g["coverage"] = g["n_valid"] / hours
    g["year"] = year
    g["ok"] = g["coverage"] >= min_cov
    return g.reset_index()


def to_geo(stations: pd.DataFrame, lon="lon", lat="lat", crs_out="EPSG:2180") -> gpd.GeoDataFrame:
    g = gpd.GeoDataFrame(stations.copy(), geometry=gpd.points_from_xy(stations[lon], stations[lat]), crs=4326)
    return g.to_crs(crs_out)
