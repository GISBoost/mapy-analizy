# W którą stronę jedzie tramwaj? (`kierunki-linii`)

Róże kierunków tramwajów i autobusów w 7 sieciach: Łódź, Warszawa, Kraków, Poznań, Gdańsk,
Szczecin i GZM (6 miast i metropolia, nie wszystkie polskie tramwaje). Rozkład na środę
25.11.2026, razem z objazdami i liniami zastępczymi z tego dnia.

Strona: <https://gisboost.github.io/mapy-analizy/kierunki-linii/>

## Co pokazuje

- **Róża**: udział długości trasy w 18 kierunkach osiowych (przedziały 10°, wyśrodkowane na 0°,
  10°…; tor działa w obie strony, więc wycinki naprzeciw siebie są równe). Pole wycinka ∝ udział.
- **Trzy ważenia**: *Linie* (główny wariant każdej linii i kierunku, widok domyślny), *Sieć*
  (każdy odcinek raz; na nim stoi ranking), *Kursy* (długość × liczba kursów, z porą dnia).
- **Uporządkowanie kierunków φ** wg G. Boeinga, *Urban spatial order* (2019,
  <https://arxiv.org/abs/1808.00600>): 0 = brak dominującego kierunku, 1 = jedna idealna siatka.
  To miara „kratowości”, nie jakości transportu. Miejsca wspólne, gdy kolejność zmienia się przy
  przesunięciu przedziałów o 0°, 2,5°, 5° lub 7,5°.
- Słupek ↔ mapa, filtr linii, suwak godzin z odtwarzaniem, PL/EN, motyw jasny i ciemny,
  „Pobierz PNG” (1080×1350).
- Grafiki do mediów społecznościowych w `grafiki/pl|en/` (4:5, 9:16, karuzela PDF) i `og.png`.

Ranking tramwajów (sieć, migawka 25.11.2026) czyta się z `data/index.json`; strona i grafiki nie
mają liczb wpisanych na sztywno.

## Struktura

```
index.html app.js rose.js i18n.js styles.css tokens.css   strona
poster.html poster.js                                       plansze (render_posters.py)
fonts/        Hanken Grotesk, Archivo Narrow (woff2, OFL)
data/         index.json + <sieć>-<tram|bus>.json (≤4 MB każdy, ładowane po wyborze)
grafiki/      PNG i PDF do pobrania
pipeline/     obliczenia, testy i bramki, patrz pipeline/README.md
```

`rose.js` to jedyne źródło geometrii róży i φ w przeglądarce (strona, eksport PNG, plansze).

## Dane i licencje

Rozkłady to statyczne GTFS operatorów z tego dnia, zarchiwizowane bez zmian w release'ach
[GISBoost/easy-GTFS-RT](https://github.com/GISBoost/easy-GTFS-RT) (URL-e i SHA-256 w
`pipeline/sources.json`). Ich warunki należą do operatorów; easy-GTFS-RT ich nie relicencjonuje.

| Sieć | Wydawca w `feed_info` / `attributions` | Źródło pierwotne | Licencja |
|---|---|---|---|
| Łódź | ZDiT Łódź (plik przygotowuje R&G PLUS) | otwarte.miasto.lodz.pl | [UZUPEŁNIJ] |
| Warszawa | ZTM Warszawa; GTFS: Mikołaj Kuranowski (`attributions.txt`) | mkuran.pl/gtfs | [UZUPEŁNIJ] |
| Kraków | ZTP Kraków (wydawca pliku: kiedyPrzyjedzie.pl) | gtfs.ztp.krakow.pl | [UZUPEŁNIJ] |
| Poznań | ZTM Poznań | ztm.poznan.pl, dla deweloperów | [UZUPEŁNIJ] |
| Gdańsk | ZTM w Gdańsku | ckan.multimediagdansk.pl (Otwarte Dane Gdańsk) | [UZUPEŁNIJ] |
| Szczecin | ZDiTM Szczecin | zditm.szczecin.pl | [UZUPEŁNIJ] |
| GZM | ZTM GZM | otwartedane.metropoliagzm.pl | [UZUPEŁNIJ] |

Granice (`pipeline/boundaries/`) to kopie `izochrony-transport/data/<sieć>/boundary.geojson`:
obrys siatki heksagonów z analizy izochron, przybliżenie granic administracyjnych. Pochodzenie i
wymagane uznanie autorstwa: [UZUPEŁNIJ] (README izochron wskazuje dane pochodne z OSM, ODbL).
Podkład mapy: © OpenStreetMap contributors.

Stopka strony i plansz podaje: „Dane: rozkłady GTFS operatorów (data) przez easy-GTFS-RT ·
metoda wg G. Boeinga (2019)”. Jeśli któryś operator wymaga konkretnej formuły, dopisać ją do
sekcji „Dane i licencje” w `app.js` (stała `SOURCES`) i tutaj.

Fonty: Hanken Grotesk i Archivo Narrow, SIL Open Font License 1.1 (`fonts/OFL-*.txt`, pliki z
pakietów `@fontsource/*` 5.2.6).

## Decyzje i założenia

- Kolory linii kodują dane. Design system transit-index rezerwuje paletę `--line-*` na
  dekorację; tu użyta świadomie do kodowania linii (decyzja autora). Łódź ma barwy ze
  `schemat-linii-lodz`, pozostałe sieci: 8 barw `--line-*` × 3 jasności w OKLCH (ciemna czerń i
  jasna żółć zastąpione petrolem i musztardą), przydział zachłanny od najdłuższych linii.
- Autobusy w kolorach kierunku (6 pasm po 30°, ten sam kolor na róży i mapie); linie w kolorach dopiero po wybraniu w filtrze.
- Autobusy to wszystkie linie `route_type` 3 i 700, także nocne i zastępcze; tramwaje 0 i 900;
  trolejbusy, metro i kolej pominięte.
- Godzina kursu = odjazd z pierwszego przystanku, pełna godzina czasu GTFS modulo 24 (24:10 → 0);
  godzina 0 łączy więc 0:xx i 24:xx tej samej doby usługowej. Suwak: 4…23, 0…3. Mała próba:
  <20 kursów.
- Kursy bez kształtu trasy pominięte (Łódź: tramwaj 10, autobus 24), pokazane w opisie metody.
- Przycięcie do granic ma znaczenie: bez niego Łódź spada z 0,26 do 0,23 (nadal 1. miejsce).
- Grafiki tylko w motywie jasnym; strona w jasnym i ciemnym.

## Odświeżanie

Patrz `pipeline/README.md`. Skrót:

```
python pipeline/build_data.py --date RRRR-MM-DD --update-sources
python pipeline/render_posters.py
python pipeline/verify.py --no-golden
```
