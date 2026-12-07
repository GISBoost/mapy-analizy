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
| OSM wokół stacji | Overpass (overpass-api.de) | 2026-12-06 | ODbL | NIE użyte w wynikach: HTTP 429, zastąpione ekstraktami Geofabrik poniżej (test na 3 stacjach: predyktory identyczne) |
| Roczna ocena jakości powietrza, woj. łódzkie, raport za 2024 (GIOŚ) | https://powietrze.gios.gov.pl/pjp/documents/download/118448 → `gios_ocena/ocena_lodzkie_2024.pdf` (6 107 176 B) | 2026-12-07 | dane publiczne GIOŚ | sha256 `dcde8b6fff4cd688eae87a21df43654fb2897e6f7de4282c819a90cb15886d39`. Tylko benchmark (rozdz. 7.1.2, rys. 7.12, s. 54). |
| Dodatkowa ocena 2024 wg AAQD (dyrektywa 2024/2881), woj. łódzkie (GIOŚ) | https://krakowskialarmsmogowy.pl/wp-content/uploads/2026/01/Dodatkowa-ocena-jakosci-powietrza-za-rok-2024-dla-woj.-lodzkiego-wykonana-wg-kryteriow-dyrektywy-AAQD-2.pdf → `gios_ocena/dodatkowa_ocena_lodzkie_2024_aaqd2.pdf` (4 346 252 B) | 2026-12-07 | dokument GIOŚ (kopia na stronie PAS; oryginału na gios.gov.pl nie znaleziono) | sha256 `509773e5966fc029070194fa58a3404b6a4eb4ff0f2ddfde0e278154f9d27d02`. Tylko benchmark (rozdz. 5.2.2, tab. 5.26, rys. 5.18–5.19). |
| Ludność NSP 2021 w rejonach i obwodach spisowych (GUS) | lokalnie: `easy\easy-OTP\docs\gis\ludnosc_nsp_2021.xlsx` (wcześniejsze pobranie Michała) | 2026-12-07 (użycie) | dane publiczne GUS | Kolumna „Ogółem”. Obwody na granicy gmin są w 2 wierszach, sumowane. |
| Granice obwodów spisowych NSP 2021 (GUS, BREC) | lokalnie: archiwum `G:\ARCHIWUM_easy_2026-10-01_zwolnienie-miejsca-na-C\easy-OTP_docs_gis_SU_BREC_2021_OBW.7z` → `SU_BREC_2021_OBW.shp` (189 569 obwodów, EPSG:2180) | 2026-12-07 (użycie) | dane publiczne GUS | Rozpakowane do katalogu tymczasowego, poza repo. Ludność w poligonach 38 034 014 (NSP: 38 036 118). |

| Geokodowanie uzupełniające szkół | Nominatim (nominatim.openstreetmap.org), wyszukiwanie strukturalne ulica + numer + kod, 1 zapytanie/s, cache `data/interim/nominatim_cache.json` | 2026-12-07 | ODbL © OpenStreetMap contributors | Tylko 35 placówek niedopasowanych w 04; przyjęte 23 z zgodnym numerem domu (skrypt 04b). |
| GDDKiA GPR 2025 (wykazy punktów DK/DW, SDRR) | lokalnie: `MATSim\matsim-kutno\data\raw\g5\gpr2025\` (pobranie do projektu Kutno) | 2026-12-07 (sprawdzenie) | dane publiczne GDDKiA | NIE użyte: w Łodzi 4 punkty (S14, A1, DW488), 17 z 19 stacji komunikacyjnych > 1,6 km od odcinka DK z GPR. |
| Strategiczna mapa hałasu Łodzi 2022–2027 (Lemitor dla UMŁ) | https://bip.uml.lodz.pl/files/bip/public/BIP_TW_23/WOSR_mapaakust_2022-2027__20230901.pdf → `ruch_lodz/` (2 158 854 B, zapisany ręcznie przez Michała: BIP blokuje skrypty) | 2026-12-07 | dokument publiczny UMŁ | sha256 `754410db59f451f07da0c582d7cad5cdb41a7c7185b4ac51ec5e6afcced06987`. Tab. 3 (s. 14–15): 79 ulic, jedna wartość poj./dobę na ulicę (17–71 tys.). Tab. 17–18 (s. 34–35): 30 punktów PD z liczeniem 24 h (05–06.2022, kat. 1–4b, dzień/noc), współrzędne PL-2000 strefa 6 (EPSG:2177, kolejność N, E). Użyte tylko do walidacji (spike). |

Nie użyto: TomTom (SPEC 6.6), Sentinel-5P / ERA5 / CAMS (wymagają konta, decyzja: później), MATSim (brak).

## Ekstrakty wojewódzkie Geofabrik (pobrane 2026-12-06, ODbL, https://download.geofabrik.de/europe/poland/<woj>-latest.osm.pbf)

Plik `lodzkie` jak wyżej; `kujawsko-pomorskie` 106 144 656 B (pobrany pierwszy, bez sumy w logu). Pozostałe (nazwa, bajty, sha256):

- mazowieckie, 303418257 B, `cfa13f44d543d54561f43debcc86d60f5136f634375b8e9419184308cc76720e`
- wielkopolskie, 160120822 B, `3a835f25521b08d7c3f17eec0ce535d304b351448768f1b767b24b1c2771f8e1`
- slaskie, 187434534 B, `a575a664dcb52ba3a92ebf248cfc30f70e97681f115fb441f5840088b1ecc653`
- dolnoslaskie, 182969771 B, `18ba4f436684252e5e437ccb86ba367c911271b7dc8a5b8870020c468e48c56e`
- malopolskie, 204406763 B, `a6cc68bb985e7a0aafc94f39de095167550e6b60a940765ab8fc44248d739b51`
- pomorskie, 118951506 B, `4afd97ccc57d4b1d6a15bf3b799f6f8d57af642c50ec06fd85d6c96066eee6e0`
- podkarpackie, 156314859 B, `43309a7a75105b9608bf1f470f981ce892e0ff1353cc9c7f2a9bbc1ad87a7b1d`
- lubelskie, 140105385 B, `93e860f5c2d9518530aa961cc877b9c33fac95324270825fa2ee5dd61ea104a8`
- zachodniopomorskie, 98370762 B, `6ac7b3e84e1f7335c97e31c7cf95845e86a6eeec718cb713a81fb8f88a7a2f01`
- podlaskie, 78184386 B, `bf82e4494d20fe9b2546c81441203c460b6f62af83e7e989f8ac2e602286a408`
- warminsko-mazurskie, 85852785 B, `148b488bec33e135b84a2490640dccf45c4c0edf405bab74761ce6a73501fd44`
- opolskie, 55296436 B, `dc157b85185a5cd50582da8e09a0b4c42529c8793a35fe9fa0ec1f27f10d4c03`
- lubuskie, 63365105 B, `15afdc9cfaa6562a80ef342037388fa7150b1553b62100367082082bdbbe0255`
- swietokrzyskie, 89271173 B, `629bfda600e4d062bee53c3a5403fe2079a1db73497cc7178bc8159416da0f9c`
