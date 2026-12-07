# Postęp (lodz-no2)

Stan 2026-12-06: prototyp działa end-to-end (skrypty 01–09). Wyniki: `outputs/QC_REPORT.md`, mapa: `web/index.html` (wersja robocza, nie publikować).

## Zrobione
- Siatka 100 m (29 918 komórek), predyktory OSM (siatka i 130 stacji), 134 stacje GIOŚ NO₂ 2024 (130 ok), 820/855 szkół zgeokodowanych.
- Model RF, CV blokowa: R²=0,47, RMSE=5,4 µg/m³ (39%); przedział 80% ±5,1 (pokrycie na foldach 78%).
- Screening stref SCT (2 obszary, 4,8 km²) + scenariusz czułości; mapa HTML.

## Nie zrobione (z promptu)
- Sentinel‑5P, ERA5/CAMS (decyzja: później, wymagają konta), ludność GUS, benchmarki EEA 1 km i JRC 100 m, stacje EEA z sąsiednich krajów, geokodowanie 35 brakujących adresów (Nominatim), MATSim.

## Następny krok
1. Decyzje Michała (SPEC §9): budżet na rurki, kontakt z UMŁ/ZDiT, zakres szkół, prawa do nazw.
2. Benchmark EEA/JRC, predyktory regionalne, MATSim jako predyktor ruchu (poprawi stacje komunikacyjne: dziś R²<0).
3. Przegląd prawny warunków SCT w tekście ustawy.

- 2026-12-06: review of draft map (PASS Z UWAGAMI) applied: neutral class palette and wording, model quality incl. traffic stations, thresholds 10/20/30 with sources (15 removed), method/limits box with data gaps, a11y (aria-live, legend, alphabetical school list), HTML escaping. Open before publication: school-name rights (SPEC 9.6), passive tubes (9.1), SIO reuse terms, law text.
- 2026-12-06: explainer page (artifact + local build): scripts/10_export_explainer.py (needs .venv, reads xlsx), scripts/11_build_explainer.py, scripts/explainer_template.html -> docs/explainer/index.html (gitignored). Interactive screening reproduces pipeline (2 zones, 4.79 km2, 77 schools, 17037 pupils).
- 2026-12-06: Sentinel-5P access prepared (not run): scripts/13_fetch_s5p_no2.py (Sentinel Hub Process API, daily NO2 mosaics over Poland, resumable; dry run default, --test 1 day, --run year). STAC download rejected: 835 OFFL granules over Lodz in 2024 = ~511 GB. Needs OAuth client (CDSE_CLIENT_ID/SECRET in gitignored .env, template .env.example). Estimate ~64 PU of 10 000/month free; untested against the live API (no credentials yet).
- 2026-12-06: Sentinel-5P NO2 2024 downloaded (366 daily mosaics, data/raw/s5p_no2, gitignored, 717 s). Check: 1 empty day (2024-07-30), valid days per pixel 90-183 (median 138; Lodz 139), annual mean over Lodz 5.75e-5 mol/m2. Not yet used in model; georeference not independently verified.
- 2026-12-07: method v2 = OSM + Sentinel-5P background (scripts 14, 15; 06 reads s5p_*.parquet). Block CV R2 0.47->0.59, RMSE 5.42->4.75, interval +-5.1->+-3.9; screening 1 zone 7.0 km2, 100 schools, 20 699 pupils. 06-09 rerun, map checked (smooth, no pixel blocks). STALE: explainer (scripts/explainer_template.html has v1 numbers hard-coded; artifact not republished).
- 2026-12-07: explainer updated to method v2 (S5P scatter + background raster on PL map, v1/v2 table, ablation rerun with S5P: no-arterial R2 0.57, distance-only 0.66 -> feature selection is an open question). Artifact republished (1796628776-2f92).
- 2026-12-07: feature-set check (scripts/16, 20 seeds paired): dist-only arterial set (23 features) vs all (43): block CV R2 0.66 vs 0.59 (better in 20/20 seeds), traffic RMSE 8.8 vs 9.9; but Lodz grid cells with smoothed NO2>=20: 2298 vs 704 (~3x), Lodz stations OOF MAE 2.9 vs 3.3 (Gdanska +4.2 vs +2.0). Not adopted; waiting for Michal's decision (selection bias: set picked from 4 candidates on the same CV).
- 2026-12-07: benchmarks checked. EEA 1 km: sdi.eea.europa.eu (catalogue + WebDAV `eea_r_3035_1_km_aq-interpolated-NO2_p_<year>_v01_r00`) returns 503 "Temporary disruption to EEA online services" for every year incl. 2020; www.eea.europa.eu is up. Retry later. JRC 100 m: raster not published; JRC FTP (LUISA/SecondaryOutput_Indicators/Europe/REF-2016/UDP/NO2CONCENTRATION) has only aggregates (city/FUA/country xlsx, 2010-2050). Mendeley package = 1730 stations x 23 predictor values for 2010 (82 PL) + R script; the 100 m predictor rasters (LUISA land use, GAINS proxies, emissions, climate) are not included, so the map cannot be rebuilt faithfully.
