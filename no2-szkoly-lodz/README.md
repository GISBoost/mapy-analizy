# lodz-no2: NO₂ przy łódzkich szkołach (prototyp)

Status (2026-12-06): krok 1 uruchomiony na prawdziwych danych; dodany model LUR/Random Forest, screening stref SCT i robocza mapa. **Wersja robocza, niewalidowana lokalnie, nie do publikacji.** Nadrzędny dokument: `SPEC.md`. Wyniki liczbowe: `outputs/QC_REPORT.md`. Błędy i pułapki: `docs/ERRORS.md`.

## Uruchomienie (Windows, `py`)

```powershell
py -m venv --system-site-packages .venv      # openpyxl tylko lokalnie; reszta z globalnego Pythona 3.11
.venv\Scripts\python.exe -m pip install openpyxl
py -X utf8 -m pytest tests
```

Kolejność skryptów (wszystko przez `py -X utf8`; skrypty 04 i 03b czytają xlsx, więc `.venv\Scripts\python.exe`):

| Skrypt | Co robi | Wynik |
|---|---|---|
| `01_boundary_and_grid.py` | granica Łodzi (OSM/Nominatim) + siatka 100 m | `data/interim/grid.gpkg` |
| `02_osm_predictors.py` | drogi, zabudowa, landuse w buforach 25–1000 m | `data/processed/predictors.parquet` |
| `03_stations.py`, `03b_stations_annual.py` | stacje GIOŚ (metadane) + średnie roczne NO₂ z archiwum godzinowego | `data/processed/no2_stations_2024.parquet` |
| `04_schools.py` | wykaz SIO 2024, geokodowanie adresów przez OSM | `data/processed/schools_lodz.gpkg` |
| `05_station_predictors.py` | te same predyktory dla stacji w całej PL (ekstrakty Geofabrik, równolegle, wznawialne) | `data/processed/stations_predictors_2024.parquet` |
| `06_model.py` | RF, blokowy spatial CV, przedział 80%, kontrfaktyk „bez arterii”, narażenie szkół | `no2_grid_pred.parquet`, `schools_exposure.*`, `model_cv.json` |
| `07_sct_screening.py` | obszary kandydackie + scenariusz czułości | `sct_zones.gpkg`, `sct_summary.json` |
| `08_qc_report.py` | raport QC i mapy PNG | `outputs/` |
| `09_build_web.py` | samodzielna mapa Leaflet | `web/index.html` |

Surowe dane (poza gitem) i ich źródła: `data/raw/SOURCES.md`. Ekstrakty wojewódzkie Geofabrik (`data/raw/osm_woj/`, ok. 2 GB) trzeba pobrać ręcznie; listę i sumy kontrolne zapisano w `SOURCES.md`.

## Metoda w skrócie

- **Cel modelu:** średnia roczna NO₂ ze stacji GIOŚ (2024, pokrycie ≥ 75%). **Predyktory:** tylko OSM (długości dróg major/secondary/minor/arterial, odległości do dróg, udział zabudowy, udziały landuse), liczone tak samo dla stacji i siatki.
- **Model:** Random Forest, walidacja przestrzenna blokowa (bloki 60 km, 5 foldów × 5 powtórzeń). Losowy CV podany tylko jako diagnostyka zawyżenia.
- **Niepewność:** przedział 80% = kwantyl bezwzględnych reszt CV blokowej (stała szerokość), z kontrolą pokrycia na foldach niewidzianych.
- **Narażenie szkoły:** średnia i maksimum w buforze 50 m i 100 m od obrysu budynku (z OSM, gdy adres dopasowano do budynku), liczba uczniów z SIO.
- **SCT:** screening obszarów kandydackich (wygładzone 500 m, próg 20 µg/m³ albo względny gdy model nie sięga 20) i scenariusz czułości: usunięcie udziału 10/20/30% przyrostu NO₂ przypisanego arteriom (kontrfaktyk modelu). To nie prognoza.

## Limitacje (ważne)

- Brak predyktorów regionalnych i ruchu (Sentinel‑5P, ERA5/CAMS, MATSim, GUS): model widzi tylko geometrię OSM. Klasa `major` z OSM nie obejmuje centralnych arterii Łodzi (to `secondary`).
- Próba treningowa to kilkadziesiąt stacji tła i mało komunikacyjnych; w Łodzi są tylko 3 stacje z danymi za 2024.
- Migawka OSM z 2026-12-05 przy roku bazowym 2024; SIO ze stanu 30.09.2024.
- Brak walidacji lokalnej (rurki pasywne) i brak porównania z mapami EEA 1 km i JRC 100 m.
- Przedział niepewności jest stały w przestrzeni (homoskedastyczny), więc nie odzwierciedla lokalnie większej niepewności przy arteriach.
- **Prawo (sprawdzone w tekście 2026-12-06):** SCT w mieście >100 tys. mieszkańców jest obowiązkowa, gdy ocena GIOŚ (art. 89 ust. 1 POŚ) wykaże przekroczenie średniorocznego poziomu dopuszczalnego NO₂, czyli **40 µg/m³** (art. 39 ust. 3a ustawy o elektromobilności z Dz.U. 2024 poz. 1853 i rozporządzenie MŚ, Dz.U. 2012 poz. 1031). Znieść można po 3 latach bez przekroczeń (ust. 3b). **Nasz próg 20 µg/m³** (norma UE od 2030, dyrektywa 2024/2881) jest dodatkowy i informacyjny, nie prawny. Wyzwalaczem jest ocena GIOŚ, nie ten model. Nie sprawdzono rocznej oceny GIOŚ dla Łodzi ani zmian rozporządzenia po 2012 r.
