# Raport QC: NO2 przy łódzkich szkołach (rok bazowy 2024)

Wygenerowano `scripts/08_qc_report.py`. Wersja robocza, wyniki modelowe, nie pomiary.

## 1. Liczebności

- Siatka 100 m: 29918 komórek (29272 z centroidem w granicy), powierzchnia miasta 292.9 km²
- Predyktory siatki: 29918 × 36 cech; kolumny z NaN: 0 (brak)
- Stacje NO2 2024: 134 (pokrycie ≥ 75%: 130); typy: {'tło': 108, 'komunikacyjna': 19, 'przemysłowa': 3}; obszar: {'miejski': 99, 'pozamiejski': 20, 'podmiejski': 11}
- Stacje w Łodzi: Łódź, ul. Czernika (tło, 11.3 µg/m³, kod PL0096A); Łódź, ul. Gdańska (tło, 17.1 µg/m³, kod PL0543A); Łódź, al. Jana Pawła II (komunikacyjna, 23.3 µg/m³, kod PL0635A)
- Stacje z predyktorami: 130
- Placówki SIO w Łodzi: 855, zgeokodowane: 820 (96%), bez współrzędnych: 35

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
| spatial_cv_all | 130 | 5.42 | 3.57 | 0.47 | 39% | -0.01 |
| random_cv_all (diagnostyka, zawyża) | 130 | 5.36 | 3.53 | 0.48 | 38% | -0.01 |
| baseline_mean_all | 130 | 7.44 | 5.22 | 0.00 | 53% | +0.00 |
| spatial_cv_tło | 108 | 3.83 | 2.86 | 0.25 | 33% | +0.38 |
| spatial_cv_komunikacyjna | 19 | 10.76 | 7.79 | -0.48 | 41% | -2.00 |
| spatial_cv_przemysłowa | 3 | 3.38 | 2.43 | 0.10 | 21% | -1.38 |

Przedział 80%: ±5.1 µg/m³ (kwantyl |reszt| z CV blokowej); pokrycie na foldach niewidzianych: 78%.
Najważniejsze cechy (RF): road_arterial_len_100 (0.159), dist_road_arterial (0.144), road_arterial_len_50 (0.067), road_minor_len_1000 (0.05), road_arterial_len_300 (0.046), road_arterial_len_25 (0.04)

Predykcja siatki Łodzi: min 4.61, mediana 11.05, max 32.92 µg/m³.

## 5. Narażenie szkół i strefy kandydackie

- Szkoły i przedszkola z narażeniem: 571, uczniów łącznie 112733 (bez liczby uczniów: 23 szkół)
- Uczniowie w placówkach ze średnią modelu (bufor 100 m) ≥ 10 µg/m³: 112465; ≥ 15: 66936; ≥ 20: 19434
- Z uwzględnieniem przedziału 80%: pewnie ≥ 20 (dolna granica): 231; możliwe ≥ 20 (górna granica): 68532
- Strefy kandydackie: 2, razem 4.8 km² z 292.7 km²; podstawa progu: `absolute_20` (20.0 µg/m³). Szkoły w strefach: 77, uczniowie: 17037

Scenariusz czułości (usunięcie udziału przyrostu NO2 od arterii w strefach; NIE prognoza):

| udział usunięty | uczniowie ≥ 20 | uczniowie ≥ 15 | śr. spadek w strefach |
|---|---|---|---|
| 10% | 16704 | 66936 | 0.872 µg/m³ |
| 20% | 14266 | 66936 | 1.745 µg/m³ |
| 30% | 12797 | 66936 | 2.617 µg/m³ |

## 6. Problemy i ostrzeżenia

- 35 placówek SIO bez współrzędnych (lista: data/processed/schools_lodz_not_geocoded.csv); uczniowie w nich: 2502
- 23 szkół bez liczby uczniów w SIO (liczone jako 0)

## 7. Rysunki

- `outputs/fig1_grid_predictors.png`
- `outputs/fig2_stations_pl.png`
- `outputs/fig3_cv_scatter.png`
- `outputs/fig4_no2_map.png`
