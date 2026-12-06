# Źródła danych (pobrane 2026-12-06)

Surowe pliki leżą w `data/raw/` i nie są w gicie (`.gitignore`). Tu: URL, data, licencja, checksum.

| Dane | URL | Pobrano | Licencja | Uwagi |
|---|---|---|---|---|
| Granica Łodzi | Nominatim `lookup?osm_ids=R2413295` (OSM, relacja miasta) → `lodz_boundary.gpkg` | 2026-12-06 | ODbL © OpenStreetMap contributors | Powierzchnia 292,9 km² (zgodna z oczekiwaniem). Alternatywa PRG/GUGiK nie użyta. |
| OSM województwo łódzkie | https://download.geofabrik.de/europe/poland/lodzkie/lodzkie-261205.osm.pbf (133 310 392 B) | 2026-12-06 | ODbL | sha256 `3e054c122b04ac063547a78fd77a6ce60acf393d7295c0b3008af904e5465057`. Migawka z 2026-12-05, rok bazowy modelu to 2024 → rozjazd czasowy opisany w limitacjach. URL w `config.yaml` jest przekierowaniem 301. |
| Stacje GIOŚ, metadane | https://api.gios.gov.pl/pjp-api/v1/rest/metadata/stations | 2026-12-06 | dane publiczne GIOŚ (źródło: GIOŚ) | `gios_stations_meta.csv`, 1134 stacje (także zamknięte), typ stacji/obszaru, kod EEA |
| Statystyki roczne NO2 GIOŚ | https://api.gios.gov.pl/pjp-api/v1/rest/statistics/getStatisticsForPollutants?indicator=NO2 | 2026-12-06 | j.w. | `gios_stats_no2.csv`. Za 2024 tylko 47 stacji z 8 woj. (niepełne); używane wyłącznie do kontroli krzyżowej. |
| Archiwum godzinowe NO2 2024 | https://powietrze.gios.gov.pl/pjp/archives/downloadFile/582 → `2024.zip` (49 482 718 B), użyty `2024_NO2_1g.xlsx` | 2026-12-06 | j.w. | sha256 `571dfa56866388c2904284ca6029bbf6016af3905b95bcacc5b3b6f6fa2d00e1`. 134 stacje. Etykieta czasu = koniec godziny (przesunięta o −1 h). |
| Szkoły (SIO/RSPO) | https://api.dane.gov.pl/resources/65342,wykaz-szko-i-placowek-oswiatowych-wg-stanu-bazy-sio-na-30092024/file (17 561 475 B) | 2026-12-06 | dane.gov.pl, dane publiczne MEN (sprawdź warunki ponownego użycia przed publikacją) | sha256 `590d7f0c4c9f565c60d85489d3f32b1bf0406dab9de46252744bcaae65655d32`. Stan 30.09.2024, adresy, typ, `ucz_ogolem`. Brak współrzędnych → geokodowanie przez adresy OSM. |
| RSPO API | https://api.rspo.gov.pl (dokumentacja: `/files/RSPO-API-doc.pdf`) | 2026-12-06 | — | NIE użyte: wymaga Basic Auth (401). Hosty z promptu (`api-rspo.men.gov.pl`, `api-rspo.mein.gov.pl`) nie istnieją. |
| OSM wokół stacji | https://overpass-api.de/api/interpreter, zapas: overpass.kumi.systems (zapytania `around:1100`) | 2026-12-06 | ODbL | cache: `data/raw/overpass_cache/` |

Nie użyto: TomTom (SPEC 6.6), Sentinel-5P / ERA5 / CAMS (wymagają konta, decyzja: później), MATSim (brak).
