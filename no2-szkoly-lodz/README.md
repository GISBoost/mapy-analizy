# lodz-no2 — krok 1: dane i predyktory (stacje, siatka 100 m, predyktory LUR)

Status: kod gotowy i przetestowany na danych syntetycznych (`pytest tests`, `python tests/bench.py`).
NIE uruchomiono na prawdziwych danych — środowisko bez dostępu do GIOŚ/OSM/EEA. Dokończenie: `PROMPT_CLAUDE_CODE.md`.

Kolejność: `scripts/01_boundary_and_grid.py` -> `02_osm_predictors.py` -> `03_stations.py` (+ dalsze kroki z promptu).
Parametry: `config.yaml` (CRS EPSG:2180, siatka 100 m, bufory 25–1000 m, rok bazowy).
Metoda predyktorów: długości dróg i udziały powierzchni liczone przez próbkowanie co 10 m + cKDTree (błąd <~1%).
