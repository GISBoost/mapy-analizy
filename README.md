# mapy-analizy

Hub interaktywnych map dla analiz przestrzennych [GISBoost](https://gisboost.github.io/).
Jedna analiza = jeden folder = jedna statyczna podstrona (vanilla JS + Leaflet, zero
build stepu — ten sam wzorzec bez frameworka co
[gtfs-dashboard](https://github.com/GISBoost/gtfs-dashboard), tylko lekki i bez własnego
CI, więc nie zasługuje na osobne repo per analiza).

Wdrożenie: GitHub Pages z brancha `main`, `index.html` w korzeniu = strona-spis
(`gisboost.github.io/mapy-analizy/`), każdy folder = osobna podstrona
(`gisboost.github.io/mapy-analizy/<folder>/`).

## Analizy

- **[uczelnie-dostepnosc](uczelnie-dostepnosc/)** — dostępność do uczelni, 6 miast.
- **[odstepy-przystankow](odstepy-przystankow/)** — mediana odstępu między przyjazdami na przystanku, 4 miasta.
- **[izochrony-transport](izochrony-transport/)** — interaktywna izochrona dojazdu (hover/klik/suwak pory dnia), 6 miast. Też
  lustrzana na [Cloudflare Pages](https://mapy-analizy.pages.dev/izochrony-transport/) — patrz README tego folderu.
- **[opoznienia-dostepnosc](opoznienia-dostepnosc/)** — gdzie rozkład zrealizowany P50 zmienia dostępność (szkoły, apteki, uczelnie, centra handlowe) względem statycznego, siatka 250 m i 500 m, 6 miast.
- **[badanie-opoznienia](badanie-opoznienia/)** — raport z tej analizy: hipoteza stref przesiadkowych (obalona poza Łodzią), dlaczego znak efektu zależy od napięcia rozkładu, rozbicie na heksagony.
- **[badanie-uczelnie](badanie-uczelnie/)** — raport towarzyszący `uczelnie-dostepnosc`: korekta metody (heksagony vs populacja), dochód jako słaby predyktor. Eksperymentalne — treść w całości wygenerowana przez AI z kodu/danych, oznaczone tagiem na stronie-spisie.
- **[badanie-dochod-obwody](badanie-dochod-obwody/)** — jak oszacowano dochód na poziomie obwodu spisowego metodą MRP, skoro polski spis go nie mierzy. Eksperymentalne.
- **[badanie-dochod-dostepnosc](badanie-dochod-dostepnosc/)** — dochód a dostępność transportowa w Łodzi na zrealizowanym GTFS. Eksperymentalne.
- **[lodzkie-dostepnosc](lodzkie-dostepnosc/)** — dostępność transportowa całego województwa łódzkiego na statycznym GTFS (10 kategorii, siatka 1000 m), plus zmiana dostępności Łodzi między rozkładem a realizacją (21 kategorii, siatka 250 m, trzy warianty dnia).
- **[gdzie-mieszkac-lodz](gdzie-mieszkac-lodz/)** — narzędzie wyboru lokalizacji mieszkania w Łodzi: hexy 250 m, do 5 celów dojazdu, przystanki, zieleń, hałas, ceny transakcyjne (RCN) i ofertowe (deweloperuch.pl); czasy z rozkładu i ze zrekonstruowanego GTFS-RT (P50/P85). Dane (macierze czasów, odczyt po zakresach bajtów) w osobnym repo [gdzie-mieszkac-lodz-data](https://github.com/GISBoost/gdzie-mieszkac-lodz-data), metoda i pipeline: [easy-R5/tools/apartment_finder](https://github.com/GISBoost/easy-R5/tree/main/tools/apartment_finder).
- **[no2-szkoly-lodz](no2-szkoly-lodz/)** — modelowane NO₂ (LUR/Random Forest, 2024) przy łódzkich szkołach i przedszkolach, z przedziałem niepewności; prototyp, model niewalidowany lokalnie. Raport z metody: [badanie-no2-szkoly-lodz](badanie-no2-szkoly-lodz/).
- **[schemat-linii-lodz](schemat-linii-lodz/)** — schemat linii tramwajowych, autobusowych i nocnych Łodzi z rozkładu od 5.10.2026 (GTFS ZDiT, układ oktylinearny LOOM + własny renderer): statyczny SVG z zoomem i wyróżnianiem linii, PDF/SVG do druku w `druk/`, potok w `pipeline/`. Przełącznik „Od 5.10.2026 / Przed 5.10.2026” z listą zmian linii policzoną z GTFS. Tramwaje od 5.10 także w widoku geograficznym (przełącznik „Schemat | Mapa”, kafle OSM).
- **[lodz-dostepnosc-godzinowa](lodz-dostepnosc-godzinowa/)** — animacja godzina po godzinie (6–22): liczba miejsc z 4 grup (21 typów OSM) osiągalnych w 30 min komunikacją miejską w Łodzi, sierpień vs wrzesień vs październik 2026, na zrealizowanych rozkładach P50 (3 dni robocze na miesiąc, bez ŁKA). Dane i obliczenia: easy-R5/tools/lodz_hourly_seasons.
- **[kierunki-linii](kierunki-linii/)** — „W którą stronę jedzie tramwaj?”: róże kierunków tramwajów i autobusów w 7 sieciach (6 miast i GZM) z rozkładu na 25.11.2026, uporządkowanie kierunków wg Boeinga, słupek połączony z mapą, filtr linii, pora dnia, grafiki do mediów społecznościowych. Potok w `pipeline/`.
- **[predkosc-rozklad-lodz](predkosc-rozklad-lodz/)** — prędkość tramwajów i autobusów MPK Łódź na odcinkach między przystankami: z rozkładu (GTFS ZDiT) i z nagrań GTFS-RT (34 dni robocze od 5.10.2026, próg ≥10 obserwacji z ≥5 dni), mapa z łukami (MapLibre + deck.gl, 3D z awaryjnym 2D), pasma 07–10, 10–16, 16–20 i dzień 06–22, różnica na ciągach 3 par. Dane w `data/` (GeoJSON.gz + manifest z sumami kontrolnymi); potok: easy-R5/tools/predkosc_rozklad_lodz.
- **[badanie-lodzkie-dostepnosc](badanie-lodzkie-dostepnosc/)** — raport z tej analizy: metoda, 8 feedów GTFS, próg przycięcia kategorii POI, wzrost dostępności 30→60 min jako zamiennik delty RT poza Łodzią, i czy jednorodna ujemna delta Łodzi to efekt powrotu do szkoły czy cecha sieci.

- **[easy-matplayer](https://gisboost.github.io/easy-matplayer/)** — odtwarzacz wyników symulacji ruchu MATSim w przeglądarce (scenariusze: Kutno 25%, Berlin 1% i Kelheim 10% z wyników TU Berlin, auta i transport publiczny na mapie z budynkami 3D). Kod i budowa strony: [GISBoost/easy-matplayer](https://github.com/GISBoost/easy-matplayer); to osobne repo, tu jest tylko karta w spisie.

## Dodawanie nowej analizy

1. Nowy folder w korzeniu repo (`nazwa-analizy/`), własny `index.html` + `app.js` +
   `styles.css` + `data/*.geojson` — w pełni samodzielny, nie zależy od plików innych
   analiz.
2. Dopisz kartę w `index.html` (korzeń repo) w sekcji `.cards`.
3. Dopisz link w tym README.

Górna belka (`.topbar`, tokeny w `gisboost-1.css`) jest teraz na każdej podstronie —
`href="../"` do spisu + link/aria-current do bieżącej strony + przełącznik języka, ten sam
markup wszędzie (kontrakt opisany w `gisboostgithub/PROMPT_redesign-system.md` §6.1).
Strony z mapą mają w belce też przycisk „Motyw”: jawny wybór jasny/ciemny ponad ustawieniem systemu,
jeden klucz `mapyAnalizyTheme` w `localStorage` dla wszystkich map (poza `schemat-linii-lodz`, który ma własny).
Ciemny podkład to te same kafle OSM odwrócone filtrem CSS na `.leaflet-tile-pane` (bez innego dostawcy), a granice
biorą kolor z `--boundary` przez CSS, więc zmieniają się od razu po przełączeniu.

Współdzielenie kodu między folderami ma sens dopiero gdy widać, co faktycznie się powtarza:
`charts.js` (korzeń repo) powstał dopiero przy trzecim raporcie typu `badanie-*` (obok
`badanie-opoznienia`), gdy dublowanie tych samych funkcji rysujących SVG stało się
realnym problemem — nie wyciągaj podobnych rzeczy wcześniej "na zapas".

## Licencja

Copyright (C) 2026 Michał Kaczorowski (GISBoost)

AGPL-3.0-or-later (kod); pełny tekst w pliku `LICENSE`. Dane pochodne mają własne licencje wskazane w README każdego folderu
(zwykle OpenStreetMap/ODbL + GTFS operatorów).
