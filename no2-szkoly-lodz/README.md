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
| `04b_geocode_nominatim.py` | placówki niedopasowane w 04 → Nominatim (tylko trafienia z numerem domu); potem ponownie 04 | `schools_nominatim.csv` |
| `05_station_predictors.py` | te same predyktory dla stacji w całej PL (ekstrakty Geofabrik, równolegle, wznawialne) | `data/processed/stations_predictors_2024.parquet` |
| `06_model.py` | RF, blokowy spatial CV, przedział 80%, kontrfaktyk „bez arterii”, narażenie szkół | `no2_grid_pred.parquet`, `schools_exposure.*`, `model_cv.json` |
| `07_sct_screening.py` | obszary kandydackie + scenariusz czułości | `sct_zones.gpkg`, `sct_summary.json` |
| `08_qc_report.py` | raport QC i mapy PNG | `outputs/` |
| `09_build_web.py` | samodzielna mapa Leaflet | `index.html` (mapa: https://gisboost.github.io/mapy-analizy/no2-szkoly-lodz/) |
| `13_fetch_s5p_no2.py`, `14_s5p_feature.py` | Sentinel‑5P NO₂ 2024 (Sentinel Hub Process API, dane logowania w `.env`) → cecha tła; uruchom przed 06 | `data/raw/s5p_no2/`, `s5p_stations/grid.parquet` |
| `15_validate_s5p.py` | porównanie CV z S5P i bez | `s5p_cv_compare.json` |
| `16_feature_set_check.py` | pełny zestaw cech vs sama odległość do arterii | konsola |
| `17_census_population.py` | ludność NSP 2021 z obwodów jako cecha (test, nieprzyjęta) | `pop_*.parquet`, `pop_cv_compare.json` |
| `18_lodz_bias_check.py` | diagnoza przeszacowania w Łodzi (liczona na wynikach v2) | `lodz_bias_check.json` |
| `19_traffic_check.py` | walidacja: przyrost od arterii a liczenia ruchu 24 h z mapy hałasu Łodzi (PDF ręcznie, wymaga `pdftotext`); uruchom po 06, przed 08 | `traffic_check.json`, `fig5_traffic_check.png` |

Surowe dane (poza gitem) i ich źródła: `data/raw/SOURCES.md`. Ekstrakty wojewódzkie Geofabrik (`data/raw/osm_woj/`, ok. 2 GB) trzeba pobrać ręcznie; listę i sumy kontrolne zapisano w `SOURCES.md`.

## Metoda w skrócie

- **Cel modelu:** średnia roczna NO₂ ze stacji GIOŚ (2024, pokrycie ≥ 75%). **Predyktory (metoda v2):** OSM (długości dróg major/secondary/minor/arterial, odległości do dróg, udział zabudowy, udziały landuse), liczone tak samo dla stacji i siatki, plus tło regionalne Sentinel‑5P (średnia roczna kolumny troposferycznej NO₂ 2024, piksel ok. 3,5 km). **Metoda v3:** od predykcji RF odejmowana jest wygładzona (jądro Gaussa 60 km) reszta stacji tła. CV blokowa v3: R² 0,66, RMSE 4,37 µg/m³ (31%); v2 (bez korekty) R² 0,59; v1 (bez S5P) R² 0,47.
- **Model:** Random Forest, walidacja przestrzenna blokowa (bloki 60 km, 5 foldów × 5 powtórzeń). Losowy CV podany tylko jako diagnostyka zawyżenia.
- **Niepewność:** przedział 80% = kwantyl bezwzględnych reszt CV blokowej (stała szerokość), z kontrolą pokrycia na foldach niewidzianych.
- **Narażenie szkoły:** średnia i maksimum w buforze 50 m i 100 m od obrysu budynku (z OSM, gdy adres dopasowano do budynku), liczba uczniów z SIO.
- **SCT:** screening obszarów kandydackich (wygładzone 500 m, próg 20 µg/m³ albo względny gdy model nie sięga 20) i scenariusz czułości: usunięcie udziału 10/20/30% przyrostu NO₂ przypisanego arteriom (kontrfaktyk modelu). To nie prognoza.

## Limitacje (ważne)

- Brak ruchu i meteorologii (MATSim, ERA5/CAMS) oraz ludności GUS. Sentinel‑5P daje tylko tło regionalne (piksel ok. 3,5 km), nie zmienność uliczną; to kolumna, nie stężenie przy ziemi. Stacje komunikacyjne dalej mają R² < 0. Klasa `major` z OSM nie obejmuje centralnych arterii Łodzi (to `secondary`).
- Próba treningowa to kilkadziesiąt stacji tła i mało komunikacyjnych; w Łodzi są tylko 3 stacje z danymi za 2024.
- Migawka OSM z 2026-12-05 przy roku bazowym 2024; SIO ze stanu 30.09.2024.
- Brak walidacji lokalnej (rurki pasywne) i brak porównania z mapami EEA 1 km i JRC 100 m.
- Model nie zna natężenia ruchu (sprawdzone na 30 liczeniach 24 h z mapy hałasu Łodzi: przyrost od arterii a ruch ρ = 0,49; ciche ulice bywają przeszacowane, część ruchliwych niedoszacowana): każda arteria dostaje podobny przyrost, a obszar ≥ 20 µg/m³ to głównie pasy 100 m wzdłuż arterii. GIOŚ (ocena dodatkowa AAQD 2024) wskazuje przekroczenie 20 µg/m³ tylko na 0,8 km² przy al. Jana Pawła II; nasz model nadal daje ok. 15,8 km² (różna rozdzielczość, ale to sygnał przeszacowania). Korekta v3 nie jest testowana wewnątrz Łodzi (3 stacje w jednym bloku CV) i wg CV pogarsza dopasowanie stacji łódzkich.
- Przedział niepewności jest stały w przestrzeni (homoskedastyczny), więc nie odzwierciedla lokalnie większej niepewności przy arteriach.
- **Prawo (sprawdzone w tekście 2026-12-06):** SCT w mieście >100 tys. mieszkańców jest obowiązkowa, gdy ocena GIOŚ (art. 89 ust. 1 POŚ) wykaże przekroczenie średniorocznego poziomu dopuszczalnego NO₂, czyli **40 µg/m³** (art. 39 ust. 3a ustawy o elektromobilności z Dz.U. 2024 poz. 1853 i rozporządzenie MŚ, Dz.U. 2012 poz. 1031). Znieść można po 3 latach bez przekroczeń (ust. 3b). **Nasz próg 20 µg/m³** (norma UE od 2030, dyrektywa 2024/2881) jest dodatkowy i informacyjny, nie prawny. Wyzwalaczem jest ocena GIOŚ, nie ten model. Nie sprawdzono rocznej oceny GIOŚ dla Łodzi ani zmian rozporządzenia po 2012 r.
