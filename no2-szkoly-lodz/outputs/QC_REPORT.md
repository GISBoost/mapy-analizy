# Raport QC: NO2 przy łódzkich szkołach (rok bazowy 2024)

Wygenerowano `scripts/08_qc_report.py`. Wersja robocza, wyniki modelowe, nie pomiary.

## 1. Liczebności

- Siatka 100 m: 29918 komórek (29272 z centroidem w granicy), powierzchnia miasta 292.9 km²
- Predyktory siatki: 29918 × 36 cech; kolumny z NaN: 0 (brak)
- Stacje NO2 2024: 134 (pokrycie ≥ 75%: 130); typy: {'tło': 108, 'komunikacyjna': 19, 'przemysłowa': 3}; obszar: {'miejski': 99, 'pozamiejski': 20, 'podmiejski': 11}
- Stacje w Łodzi: Łódź, ul. Czernika (tło, 11.3 µg/m³, kod PL0096A); Łódź, ul. Gdańska (tło, 17.1 µg/m³, kod PL0543A); Łódź, al. Jana Pawła II (komunikacyjna, 23.3 µg/m³, kod PL0635A)
- Stacje z predyktorami: 130
- Placówki SIO w Łodzi: 855, zgeokodowane: 843 (99%), bez współrzędnych: 12

## 2. Kontrole predyktorów siatki

- Centrum (<1,5 km od Pl. Wolności) vs peryferie (>9 km): udział zabudowy 500 m = 0.28 vs 0.03; długość dróg secondary 500 m = 8182 vs 749 m; major 500 m = 231 vs 608 m
- Uwaga: w centrum Łodzi arterie (al. Mickiewicza, Kościuszki, Piłsudskiego) mają w OSM klasę `secondary`, nie `primary`; klasa `major` ich nie widzi. Model używa klasy pochodnej `arterial` = major + secondary.
- Zakresy (min / mediana / max): road_major_len_500 0/0/7860; road_secondary_len_500 0/1160/17780; road_minor_len_500 0/8200/45280; bldg_share_500 0.00/0.06/0.43; lu_residential_500 0.00/0.20/0.96; lu_green_500 0.00/0.19/1.00

## 3. Korelacje predyktorów z NO2 na stacjach (Spearman, n=130)

| predyktor | ρ |
|---|---|
| road_secondary_len_1000 | +0.68 |
| bldg_share_1000 | +0.68 |
| road_minor_len_1000 | +0.67 |
| road_secondary_len_500 | +0.65 |
| road_secondary_len_300 | +0.63 |
| road_minor_len_500 | +0.62 |
| road_minor_len_300 | +0.60 |
| bldg_share_500 | +0.59 |
| bldg_share_300 | +0.59 |
| dist_road_secondary | -0.58 |
| road_secondary_len_100 | +0.51 |
| lu_industrial_500 | +0.49 |

## 4. Model i walidacja

Stacje w modelu: 130, Random Forest, CV blokowa (bloki 60 km, 5 foldów × 5 powtórzeń).

| zestaw | n | RMSE | MAE | R² | %RMSE | bias |
|---|---|---|---|---|---|---|
| spatial_cv_all | 130 | 4.37 | 2.79 | 0.66 | 31% | -0.13 |
| spatial_cv_all_rf_only (v2) | 130 | 4.75 | 2.98 | 0.59 | 34% | -0.15 |
| random_cv_all (diagnostyka, zawyża) | 130 | 4.64 | 2.91 | 0.61 | 33% | -0.08 |
| baseline_mean_all | 130 | 7.44 | 5.22 | 0.00 | 53% | +0.00 |
| spatial_cv_tło | 108 | 2.86 | 2.15 | 0.58 | 25% | +0.23 |
| spatial_cv_komunikacyjna | 19 | 9.13 | 6.66 | -0.06 | 34% | -2.09 |
| spatial_cv_przemysłowa | 3 | 1.71 | 1.55 | 0.77 | 11% | -0.43 |

Przedział 80%: ±3.57 µg/m³ (kwantyl |reszt| z CV blokowej); pokrycie na foldach niewidzianych: 78%.
Najważniejsze cechy (RF): road_arterial_len_100 (0.154), dist_road_arterial (0.141), s5p_no2_umol (0.13), road_arterial_len_50 (0.065), road_minor_len_1000 (0.047), road_arterial_len_300 (0.037)

Predykcja siatki Łodzi: min 6.06, mediana 11.33, max 30.07 µg/m³.

## 5. Narażenie szkół i strefy kandydackie

- Szkoły i przedszkola z narażeniem: 587, uczniów łącznie 114703 (bez liczby uczniów: 23 szkół)
- Uczniowie w placówkach ze średnią modelu (bufor 100 m) ≥ 10 µg/m³: 114626; ≥ 15: 64267; ≥ 20: 16794
- Z uwzględnieniem przedziału 80%: pewnie ≥ 20 (dolna granica): 248; możliwe ≥ 20 (górna granica): 47898
- Strefy kandydackie: 2, razem 4.09 km² z 292.7 km²; podstawa progu: `absolute_20` (20.0 µg/m³). Szkoły w strefach: 64, uczniowie: 14988

Scenariusz czułości (usunięcie udziału przyrostu NO2 od arterii w strefach; NIE prognoza):

| udział usunięty | uczniowie ≥ 20 | uczniowie ≥ 15 | śr. spadek w strefach |
|---|---|---|---|
| 10% | 14459 | 64267 | 0.696 µg/m³ |
| 20% | 13247 | 64267 | 1.392 µg/m³ |
| 30% | 11240 | 64267 | 2.088 µg/m³ |

## 5a. Sygnał ruchu: liczenia 24 h z mapy hałasu Łodzi (walidacja, nie pomiar NO2)

- 30 punktów PD (maj–czerwiec 2022), najbliższa komórka siatki (≤ 60 m). Przyrost od arterii a liczba pojazdów na dobę: Spearman ρ = 0.49 (p = 0.005); ciężarowe: ρ = 0.28 (p = 0.136).
- Ulice < 12 tys. poj./dobę (n = 10, średnio 8796): przyrost 5.2 µg/m³; > 25 tys. (n = 8, średnio 33945): 10.7 µg/m³. Ruch ok. 4×, przyrost 2.1×.
- Rozrzut w obie strony: część cichych ulic dostaje przyrost jak arterie, część ulic z 15–21 tys. poj./dobę prawie zero. Model widzi geometrię dróg OSM, nie natężenie. Rysunek: `outputs/fig5_traffic_check.png`.

## 6. Problemy i ostrzeżenia

- 12 placówek SIO bez współrzędnych (lista: data/processed/schools_lodz_not_geocoded.csv); uczniowie w nich: 532
- 23 szkół bez liczby uczniów w SIO (liczone jako 0)
- Przyrost od arterii słabo związany z natężeniem ruchu (ρ = 0.49, n = 30 liczeń 24 h): ciche ulice mogą być przeszacowane, ruchliwe niedoszacowane

## 7. Rysunki

- `outputs/fig1_grid_predictors.png`
- `outputs/fig2_stations_pl.png`
- `outputs/fig3_cv_scatter.png`
- `outputs/fig4_no2_map.png`
- `outputs/fig5_traffic_check.png`
