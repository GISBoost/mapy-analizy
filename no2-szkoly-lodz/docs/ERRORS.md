# Błędy i pułapki (lodz-no2)

Format: co poszło źle → przyczyna → reguła na przyszłość.

1. **`UnicodeDecodeError` przy `open("config.yaml")` na Windows** → domyślne kodowanie cp1250 → zawsze `open(..., encoding="utf-8")` i `py -X utf8`.
2. **Prompt wskazywał nieistniejące hosty RSPO** (`api-rspo.men.gov.pl`, `api-rspo.mein.gov.pl`) → aktualne API to `api.rspo.gov.pl` i wymaga Basic Auth (401) → nie zgadywać adresów; szkoły z otwartego wykazu SIO na dane.gov.pl (xlsx, stan 30.09.2024).
3. **GIOŚ API v1: `Accept: application/json` daje HTTP 406**, a bez nagłówka działa → nie ustawiać Accept. Limit wywołań (HTTP 429) → odstęp 4 s, backoff, cache stron.
4. **GIOŚ `statistics` za 2024 ma tylko 47 stacji z 8 województw** (rok publikowany województwami) → do średnich rocznych użyto archiwum godzinowego (`2024_NO2_1g.xlsx`, 134 stacje); statystyki służą tylko do kontroli krzyżowej (zgodność 0,000 µg/m³ dla 45 stacji).
5. **Archiwum godzinowe przez API (`getDataForAllStationsByYearAndVoivodeship`) jest za wolne** (500 rekordów/stronę, 156 stron na samo woj. łódzkie) → używać plików zip z `powietrze.gios.gov.pl/pjp/archives`.
6. **Etykieta czasu w archiwum = koniec godziny** (`2024-01-01 01:00` … `2025-01-01 00:00`) → przesunięcie o −1 h przed filtrem roku, inaczej tracimy ostatnią godzinę roku.
7. **Stacja Łódź, ul. Gdańska (PL0543A) jest w metadanych GIOŚ typu „tło”, nie „komunikacyjna”** (prompt twierdził inaczej). Komunikacyjna w Łodzi to al. Jana Pawła II (PL0635A, 23,3 µg/m³ w 2024).
8. **Klasa `major` (motorway/trunk/primary) z OSM nie widzi centralnych arterii Łodzi** (al. Mickiewicza, Kościuszki, Piłsudskiego to `secondary`) → cecha pochodna `arterial` = major + secondary; docelowo natężenie z MATSim.
9. **Overpass publiczny: HTTP 429 „at capacity”, mirror kumi.systems HTTP 500** → ~1 stacja/2–3 min, nie do użycia dla 130 stacji → lokalne ekstrakty Geofabrik, równolegle. Predyktory z Overpass i z PBF były identyczne (test na stacji Czernika, różnica 0,000).
10. **pyogrio/GDAL OSM: każde `read_dataframe(bbox=...)` skanuje cały PBF i buduje indeks węzłów** (46 s dla 133 MB, rośnie z rozmiarem pliku) → nie czytać PBF po jednej stacji, jeśli można pogrupować; I/O dyskowe jest wąskim gardłem przy równoległości.
11. **Nominatim/PBF `landuse` nakłada się (50 tys. małych „grass”)** → `dissolve` per grupa i `explode` przed próbkowaniem.
12. **Podgląd HTML w panelu przeglądarki zamienia plik na `data:` i nie ładuje zasobów względnych ani sieciowych** → testować przez serwer lokalny (`.claude/launch.json`).
13. **Kafelki CARTO (`basemaps.cartocdn.com`) wymagają teraz klucza API** → używać `tile.openstreetmap.org` jak reszta map w repo.
14. **`rm data/raw/osm_woj/*` blokowane przez zabezpieczenie narzędzia** → usuwać po nazwie pliku albo prosić użytkownika.
