# SPEC: Narażenie na NO₂ przy łódzkich szkołach (GISBoost / mapy-analizy)

Status: wersja 1, 2026-12-06. Dokument nadrzędny dla całego projektu `lodz-no2`. Jeśli kod, prompt lub rozmowa są sprzeczne z tym plikiem, wygrywa ten plik, a rozbieżność zgłaszasz jako pytanie. Zmiany w specyfikacji wprowadzasz tylko za zgodą Michała i z wpisem w sekcji "Log decyzji".

---

## 1. Cel

**Pytanie badawcze:** jakie jest modelowane średnioroczne stężenie NO₂ przy budynkach łódzkich szkół, ilu uczniów uczy się w szkołach powyżej norm, i co by się zmieniło przy strefie czystego transportu (SCT) w centrum?

**Skąd to się wzięło:** post na Instagramie (codewithboi, 5/7) proponuje: Sentinel‑5P NO₂ + stacje naziemne + predyktory (gęstość dróg, landuse, wiatr) → kriging → Random Forest → mapa niepewności → narażenie przy każdej szkole względem limitu WHO. Kierunek bierzemy, ale metodę korygujemy (sekcja 3).

**Produkt końcowy:**
1. Interaktywna warstwa w **mapy-analizy**: siatka NO₂ 100 m, szkoły w klasach, przedział niepewności, suwak scenariusza SCT.
2. Repozytorium na GitHubie z odtwarzalnym pipeline'em (Python, Quarto), licencja otwarta.
3. Dystrybucja: karuzela na LinkedIn (problem → metoda → jedna liczba → mapa → link), opcjonalnie film na kanale GISBoost o kampanii pomiarowej. Artykuł naukowy tylko jeśli walidacja wyjdzie dobrze.

**Jedna liczba do posta:** odsetek uczniów w szkołach powyżej 20 µg/m³ (norma UE obowiązująca od 2030, dyrektywa 2024/2881) oraz powyżej progów pośrednich WHO. Nie dajemy rankingu "najgorszych szkół" z nazwami w poście; nazwy tylko w mapie, razem z niepewnością.

**Kryteria sukcesu (mierzalne):**
- Spatial CV (blokowa, nie losowa): raportujemy RMSE, MAE, R², osobno dla stacji tła i komunikacyjnych. Punkt odniesienia z literatury: JRC osiągnął R² = 0,53 dla Europy na modelu LUR/Random Forest; naszym celem jest nie gorzej lokalnie, ale nie obiecujemy liczby z góry.
- Walidacja zewnętrzna: porównanie z mapą EEA 1 km i JRC 100 m (benchmark, nie cel treningu) oraz z własnymi pomiarami rurkami pasywnymi.
- Każdy wynik na szkołę ma przedział niepewności. Wynik bez przedziału nie wychodzi do publikacji.

---

## 2. Zakres i nie-zakres

**W zakresie:** NO₂ (średnia roczna), Łódź w granicach administracyjnych + bufor 2 km do predyktorów, rok bazowy z `config.yaml` (dziś 2024; zmiana na 2025 dopiero gdy GIOŚ zwaliduje dane).

**Poza zakresem (nie robimy, chyba że Michał zmieni spec):**
- PM2.5, PM10, benzo(a)piren. Ten sam pipeline może to obsłużyć później, ale to osobny projekt.
- Hipoteza paczkomatowa (InPost). Osobny obszar; ten pipeline LUR go tylko zasili.
- Dane i narzędzia TomTom (licencja + konflikt służbowy). Zero wyjątków, także jako "tylko benchmark".
- Ocena zdrowotna (zgony, choroby). Pokazujemy narażenie, nie skutki.

---

## 3. Dlaczego nie kopiujemy metody ze screena

| Pomysł z posta | Problem w Łodzi | Co robimy zamiast |
|---|---|---|
| Sentinel‑5P jako dane do mapy ulicznej | To kolumna troposferyczna, piksel ok. 3,5×5,5 km. Nie jest stężeniem przy ziemi. | Tylko jako predyktor tła regionalnego. Nigdy jako zmienna objaśniana. |
| Kriging ze stacji | W Łodzi jest kilka stacji GIOŚ (w tym komunikacyjna Gdańska 16, PL0543A). Z tylu punktów nie interpoluje się miasta. | LUR + Random Forest/XGBoost uczony na stacjach z całej Polski (opcjonalnie pas sąsiednich krajów z EEA). |
| Limit WHO 10 µg/m³ | Prawie każda szkoła będzie powyżej, wynik nic nie różnicuje. | Norma UE 20 µg/m³ jako główny próg, WHO jako kontekst, plus klasy i ranking z niepewnością. |
| Brak walidacji lokalnej | Model trenowany na stacjach tła i komunikacyjnych, a my predykujemy przy szkołach. | Własna kampania z rurkami pasywnymi. To odróżnia projekt od posta ze screena. |

---

## 4. Metoda

1. **Siatka** 100 m, EPSG:2180, ID komórek zakotwiczone na wielokrotnościach rozmiaru komórki (stabilne między uruchomieniami).
2. **Predyktory:** długości dróg wg klas (major/secondary/minor) w buforach 25–1000 m, odległość do dróg, udział zabudowy, udziały landuse (mieszkaniowe/przemysłowe/zielone), ludność (siatka GUS rozproszona dasymetrycznie po zabudowie), odległość od centrum, tło Sentinel‑5P, wiatr i warstwa mieszania z ERA5/CAMS (opcjonalnie).
   - **Stan (metoda v2, 2026-12-07):** tło Sentinel‑5P włączone jako cecha `s5p_no2_umol`: średnia roczna 2024 troposferycznej kolumny NO₂ (µmol/m²) z dobowych mozaik Sentinel Hub Process API (CDSE; RPRO przed OFFL, qa ≥ 75, 90–183 ważnych dni na piksel), próbkowana dwuliniowo w punktach stacji i środkach komórek. Skrypty 13 (pobranie), 14 (cecha), 15 (porównanie CV). Pozostałe predyktory bez zmian (OSM); ERA5/CAMS, GUS i MATSim dalej nie są użyte.
   - **Stan (metoda v3, 2026-12-07):** v2 + korekta resztami: od predykcji RF odejmowana jest średnia reszt OOF (pred − obs) stacji tła ważona jądrem Gaussa (h = 60 km, pseudo-waga zera 0,5). W CV korekta stacji z foldu k używa tylko stacji z innych foldów. `model.residual_correction`, `cv_correct`, skrypt 06; diagnoza: skrypt 18.
3. **Natężenie ruchu** z MATSim Łódź jako predyktor. To nasza przewaga nad "typem drogi". Zależność od jakości kalibracji MATSim: model ruchu bez kalibracji do pomiarów ZDiT/GDDKiA to ryzyko, opisujemy je w limitacjach.
4. **Model:** Random Forest / XGBoost, cel: średnia roczna NO₂ na stacjach. Niepewność: quantile RF lub bootstrap.
5. **Walidacja:** (a) spatial block CV, (b) benchmark EEA 1 km i JRC 100 m, (c) rurki pasywne przy ok. 30–40 szkołach, 2–3 serie po 4 tygodnie, z korektą sezonową według stacji GIOŚ.
6. **Narażenie szkoły:** średnia i maksimum w buforze 50 m i 100 m od budynku, nie od punktu adresowego.
7. **Scenariusz SCT:** zmiana ruchu w MATSim → ponowne przeliczenie predyktorów ruchu → ten sam model. Podajemy to jako scenariusz z przedziałem, nie prognozę.

---

## 5. Źródła danych

| Dane | Źródło | Uwagi |
|---|---|---|
| Pomiary NO₂ | GIOŚ (API Portalu Jakości Powietrza, archiwum) | Endpointy API v1 niezweryfikowane. Pokrycie roczne min. 75%. |
| Stacje do treningu | GIOŚ + EEA (e-Reporting) | Cała PL, opcjonalnie sąsiedzi do ok. 200 km. |
| Oceny roczne | GIOŚ, w tym dodatkowa ocena za 2024 wg norm nowej dyrektywy dla woj. łódzkiego | Punkt odniesienia dla wyników. |
| Mapy benchmarkowe | EEA (interpolowana 1 km, zbiór za rok bazowy), JRC (LUR 100 m) | Tylko do porównania. |
| Satelita | Sentinel‑5P L3 (Copernicus Data Space lub GEE) | Tylko tło. |
| Meteorologia | ERA5, CAMS | Średnie roczne, opcjonalnie. |
| Przestrzeń | OSM (Geofabrik PBF), BDOT10k, Urban Atlas, granice z PRG | Landuse w OSM bywa nakładające się: dissolve przed liczeniem udziałów. |
| Ludność | GUS (NSP 2021, siatka) | Rozproszenie do 100 m po zabudowie. |
| Szkoły | RSPO (adresy, typ, liczba uczniów), OSM `amenity=school` jako uzupełnienie | Liczba uczniów może być niedostępna: patrz pytania. |
| Ruch | MATSim Łódź, pomiary ZDiT (jeśli udostępnią) | |

Każde pobranie loguj w `data/raw/SOURCES.md`: URL, data pobrania, licencja.

---

## 5a. Fakty kontekstowe (sprawdzone w sieci 2026-12-05, zweryfikuj przed publikacją)

- Wg serwisu zbierającego strefy (tyremap, "zweryfikowano 2026-07-22") w Łodzi nie ma SCT: przepisy pozwalają, rada miasta jej nie uchwaliła. To źródło wtórne. Przed postem sprawdź w BIP UMŁ.
- Ustawa nakłada obowiązek ustanowienia SCT w miastach >100 tys. mieszkańców po stwierdzeniu przekroczeń NO₂. Dokładne warunki i terminy sprawdź w tekście ustawy (Dz.U. 2024 poz. 1853), nie w prasie.
- **Zweryfikowano w tekście 2026-12-06:** art. 39 ust. 3a ustawy o elektromobilności (dodany Dz.U. 2024 poz. 1853): jeśli ocena z art. 89 ust. 1 POŚ wykazała przekroczenie **średniorocznego poziomu dopuszczalnego NO₂** w mieście >100 tys. mieszkańców, rada gminy **ustanawia** SCT od 1 stycznia roku następującego po roku, w którym prezydent otrzymał wyniki oceny (art. 89 ust. 1a POŚ). Ust. 3b: strefę można znieść, gdy ocena w kolejnych 3 latach nie wykaże przekroczenia. Liczba: **40 µg/m³** (rozporządzenie MŚ z 24.08.2012, Dz.U. 2012 poz. 1031, zał. 1; brzmienie z 2012, późniejszych zmian nie sprawdzono). Wyzwalaczem jest ocena GIOŚ, nie nasz model.
- Dodatkowa ocena GIOŚ za 2024 używa progu NO₂ rocznego 20 µg/m³ (norma dyrektywy 2024/2881, od 2030; termin transpozycji 2026-12-11, przyjętego aktu krajowego nie znaleziono). To nasz **dodatkowy** próg informacyjny, nie próg prawny.
- Pliki EEA za 2024 na danych zwalidowanych mają ukazać się w 2026. Sprawdź, czy już są.

---

## 6. Czego NIE robić

1. Nie traktuj Sentinel‑5P jako stężenia przyziemnego.
2. Nie rób krigingu wewnątrz Łodzi ze stacji miejskich.
3. Nie używaj losowego podziału train/test. Stacje są skorelowane przestrzennie, losowy CV zawyża jakość.
4. Nie raportuj wyniku bez przedziału niepewności.
5. Nie dopisuj danych, wartości, liczb uczniów ani stacji z pamięci. Brak danych = brak wiersza + wpis w raporcie QC.
6. Nie używaj danych TomTom, także pośrednio.
7. Nie publikuj rankingu nazwanych szkół w poście ani w README. Nazwy tylko w interaktywnej mapie z niepewnością.
8. Nie używaj tonu "te szkoły są niebezpieczne". Piszemy: "model szacuje", "przy założeniach X".
9. Nie zmieniaj CRS, rozmiaru siatki, roku bazowego ani listy predyktorów bez wpisu w logu decyzji.
10. Nie commituj surowych danych >50 MB do repo; tylko skrypty pobierające i checksumy.
11. Nie wywołuj usług płatnych (laboratorium, API) bez zgody Michała.

---

## 7. Wskazówki inżynierskie

- **Odtwarzalność:** wszystko przez skrypty `scripts/NN_*.py` i `config.yaml`. Jedno polecenie od surowych danych do wyników. Stałe ziarna losowe.
- **Testy:** każdą funkcję przestrzenną testuj na syntetyku ze znanym wynikiem (są takie w `tests/`). Przed refaktorem predyktorów uruchom testy i `tests/bench.py` (cel: poniżej ok. 10 s dla 29 tys. komórek).
- **Dokładność:** predyktory liczymy próbkowaniem co 10 m (błąd <~1% dla buforów ≥25 m). Dla bufora 25 m rozważ mniejszy krok i sprawdź błąd.
- **Przecieki danych:** predyktory wyliczone tak samo dla stacji i dla siatki, w tym samym CRS i z tym samym OSM. Bufor 2 km wokół miasta, żeby brzeg nie tracił dróg.
- **Stacje komunikacyjne vs tło:** dodaj typ stacji jako cechę lub trenuj osobno; sprawdź, czy model nie myli ulicy z tłem.
- **Rurki pasywne:** stratyfikuj szkoły wg odległości od ruchliwej drogi i typu zabudowy, żeby pokryć zakres predyktorów, nie tylko "ładne" przypadki. Zachowaj 1–2 punkty przy stacjach GIOŚ do kalibracji.
- **Niepewność na mapie:** pokazuj jako osobną warstwę lub przedział w dymku. Kolor wyniku nie powinien sugerować pewności, której nie ma.
- **Etyka publikacji:** szkoły to instytucje publiczne, ale dzieci i rodzice odbiorą ranking emocjonalnie. Rozważ kontakt z miastem/ZDiT przed publikacją, a metodę opisz z limitacjami.
- **Dokumentacja:** README z opisem metody, limitacjami i instrukcją odtworzenia. Model card w jednym pliku.

---

## 8. Plan i bramki

Ok. 10–14 tygodni, bramki to punkty "stop i pokaż Michałowi".

| Etap | Zakres | Bramka |
|---|---|---|
| 1 (tyg. 1–2) | Dane, siatka 100 m, predyktory, szkoły, stacje | Raport QC, kod z testami. Stan: kod gotowy, dane do pobrania przez Claude Code. |
| 2 (tyg. 2–3) | Zamówienie rurek, wybór szkół | Zgoda na budżet i listę szkół. |
| 3 (tyg. 3–6) | Model LUR, spatial CV, porównanie z JRC i EEA | Wyniki CV i opis wad modelu. |
| 4 (tyg. 4–12) | Seria pomiarów rurkami, korekta sezonowa, kalibracja | Dane pomiarowe + porównanie model vs pomiar. |
| 5 (tyg. 10–12) | Narażenie szkół, scenariusz SCT w MATSim | Tabela szkół z przedziałami; decyzja, co publikować. |
| 6 (tyg. 12–14) | Warstwa w mapy-analizy, README, karuzela LinkedIn, ewentualny film | Przegląd końcowy przed publikacją. |

---

## 9. Pytania do Michała (blokujące oznaczone [B])

1. [B] Budżet i kanał na rurki pasywne: czy jest budżet, jakie laboratorium (np. IOŚ-PIB, uczelnia, komercyjne)? Bez tego etap 2 i walidacja lokalna odpadają, a wtedy zmienia się sformułowanie wyników na "model niewalidowany lokalnie".
2. [B] Czy mamy zgodę/kontakt do miasta (UMŁ, ZDiT) w sprawie pomiarów przy szkołach i danych o ruchu? Bez danych ZDiT kalibracja MATSim opiera się tylko na OSM i GTFS.
3. [B] Rok bazowy: 2024 czy czekamy na zwalidowane 2025?
4. Stan MATSim Łódź: czy jest skalibrowany i czy da się z niego wyciągnąć natężenia na odcinkach drogowych w formacie do GIS?
5. Czy liczymy wszystkie szkoły (podstawowe, średnie, przedszkola, żłobki) czy tylko podstawowe i średnie? Czy RSPO daje liczbę uczniów, czy ją pomijamy i liczymy tylko szkoły?
6. Prawa do publikacji nazw szkół w mapie: czy tak, czy tylko kategorie i dzielnice?
7. Gdzie ma żyć warstwa: istniejące mapy-analizy (jaki stos: MapLibre + PMTiles? coś innego?), czy osobna strona?
8. Czy publikujemy też kod i dane pomiarowe rurek na otwartej licencji?
9. Czy scenariusz SCT ma mieć konkretny zasięg (np. Śródmieście, wewnątrz obwodnicy), czy kilka wariantów?
10. Czy przy publikacji używamy afiliacji (PŁ, TomTom, prywatnie GISBoost)? Zakładam: prywatnie jako GISBoost, bez TomTom. Potwierdź.
11. Pas sąsiednich krajów w treningu: czy dołączamy stacje EEA z DE/CZ/SK, czy zostajemy przy Polsce?

---

## 10. Log decyzji

| Data | Decyzja | Kto |
|---|---|---|
| 2026-12-05 | Formą główną jest warstwa w mapy-analizy, post LinkedIn jako zapowiedź | Claude, do potwierdzenia |
| 2026-12-05 | LUR + RF/XGBoost zamiast krigingu; satelita tylko jako tło | Claude, do potwierdzenia |
| 2026-12-05 | Próg główny 20 µg/m³, WHO jako kontekst | Claude, do potwierdzenia |
| 2026-12-06 | Predyktory przez próbkowanie 10 m + cKDTree | Claude |
| 2026-12-06 | Prototyp: statyczna mapa HTML (Leaflet) + raport MD; analiza SCT jako screening hotspotów + scenariusz czułości (nie prognoza), bo brak MATSim/ZDiT | Michał (w rozmowie) |
| 2026-12-06 | Bez Sentinel-5P/ERA5 w prototypie (wymagają konta); hooki dodać później | Michał (w rozmowie) |
| 2026-12-07 | **Metoda v2:** Sentinel‑5P (średnia roczna kolumny troposferycznej, cecha tła regionalnego, nie zmienna objaśniana) dodany do RF. CV blokowa (te same foldy i seedy): R² 0,47→0,59, RMSE 5,42→4,75 µg/m³ (39%→34%), tło R² 0,25→0,48, komunikacyjne R² −0,48→−0,22 (nadal ujemne), przedział 80% ±5,1→±3,9 (pokrycie 79%). Ważność S5P: 3. miejsce. Strefy kandydackie: 2 (4,8 km², 17 037 uczniów) → 1 (7,0 km², 20 699 uczniów). Wyniki v1 i v2 nie są porównywalne; v1 zachowane w `model_cv_v1_osm.json`, `sct_summary_v1_osm.json`. Alternatywa odrzucona: pobranie granuł STAC (835 plików, ~511 GB za 2024) | Michał (polecenie w rozmowie) |
| 2026-12-06 | Rok bazowy zostaje 2024; średnie roczne z archiwum godzinowego GIOŚ (statystyki API za 2024 niepełne: 47 stacji) | Michał (zgoda na pobranie 2024.zip) |
| 2026-12-06 | Predyktory stacji z lokalnych ekstraktów wojewódzkich Geofabrik (Overpass publiczny zbyt wolny); cechy: `arterial` = major+secondary, odległości cenzurowane do 1000 m, bez `dist_centre` | Michał (zgoda na pobranie), cechy: Claude, do potwierdzenia |
| 2026-12-06 | Szkoły z wykazu SIO 30.09.2024 (dane.gov.pl) zamiast API RSPO (wymaga loginu); geokodowanie przez adresy OSM | Claude, do potwierdzenia |
| 2026-12-06 | Próg prawny SCT = 40 µg/m³ (poziom dopuszczalny, rozp. MŚ 2012), wyzwalacz = ocena GIOŚ (art. 39 ust. 3a ustawy o elektromobilności); 20 µg/m³ (UE od 2030) zostaje progiem głównym analizy jako dodatkowy, informacyjny, zawsze opisany osobno od progu prawnego. Dashboard i README pokazują oba. Zmiana wobec wpisu z 2026-12-05 (20 jako „główny”): doprecyzowanie, nie odwołanie | Michał (polecenie w rozmowie) |
| 2026-12-07 | Zestaw cech zostaje pełny (43). Wariant „sama odległość do arterii” (23 cechy) ma lepszą CV blokową (R² 0,66 vs 0,59, 20/20 powtórzeń), ale ok. 3× większy obszar ≥ 20 µg/m³ w Łodzi i nierozstrzygające stacje łódzkie; wybór po walidacji lokalnej (rurki pasywne w miejscach różnic). Skrypt 16 | Michał (w rozmowie) |
| 2026-12-07 | Metoda v3 = v2 + korekta resztami stacji tła, jądro h = 60 km. CV blokowa RMSE 4,79 → 4,38 (10/10 seedów), R² 0,59 → 0,66; Łódź −0,66 µg/m³, obszar ≥ 20: 18,7 → 15,8 km². Alternatywa h = 30 km (RMSE 4,46, Łódź −1,42, 13,3 km²) odrzucona: lepsza CV krajowa przy 60 km; CV nie testuje korekty wewnątrz Łodzi (3 stacje w 1 bloku). Ludność NSP 2021 (skrypt 17) nie dodana: +0,007 R². Wyniki v2 nieporównywalne z v3 | Michał (w rozmowie) |
| 2026-12-07 | Natężenie ruchu w Łodzi tylko do walidacji, nie jako cecha (cecha musi istnieć na 130 stacjach w PL; GPR GDDKiA nie obejmuje ulic miejskich). Źródło: mapa hałasu Łodzi 2022–2027, 30 liczeń 24 h. Przyrost od arterii v3 a ruch: ρ = 0,49. Odrzucone na teraz: skalowanie przyrostu natężeniem z tab. 3 (brak kalibracji: 1 stacja komunikacyjna w Łodzi). Skrypt 19 | Michał (w rozmowie) |
| 2026-12-23 | Publikacja mapy (z nazwami szkół i przedziałami, bez rankingu) i raportu na mapy-analizy, z opisem „prototyp badawczy”. Zamyka pytanie §9.6. Rurki pasywne i walidacja lokalna nadal otwarte | Michał (w rozmowie) |
| 2026-12-06 | Wnioski ze screeningu nie są uzasadnieniem SCT: do oceny, czy Łódź spełnia warunek ustawowy, potrzebna roczna ocena GIOŚ dla aglomeracji łódzkiej (jeszcze nie sprawdzona) | Claude, do potwierdzenia |
