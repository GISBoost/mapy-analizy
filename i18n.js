"use strict";

// Lightweight PL/EN i18n for the language toggle -- same pattern as
// gtfs-dashboard's i18n.js (flat string dicts, {placeholder} substitution,
// localStorage-backed). Loaded before any page-specific script (none here --
// this page is static) so data-i18n attributes are ready on DOMContentLoaded.

const LANG_STORAGE_KEY = "mapyAnalizyLang";

const STRINGS = {
  pl: {
    card14Title: "NO₂ przy łódzkich szkołach",
    card14Desc: "Modelowane średnie roczne stężenie NO₂ (2024) przy 587 szkołach i przedszkolach, z przedziałem niepewności i obszarami kandydackimi pod strefę czystego transportu. Prototyp: model szacuje, nie mierzy.",
    reportNo2Title: "NO₂ przy szkołach: jak powstało badanie",
    reportNo2Desc: "Krok po kroku: dane, model, walidacja, sprawdzenie na liczeniach ruchu, warunki prawne SCT i to, czego model nie widzi. Z interaktywnymi wykresami.",
    tagFilterLabel: "Filtruj po tagu:",
    tagFilterAll: "wszystkie",
    capUczelnie: "Gdańsk: dominująca uczelnia w zasięgu 30 minut.",
    capOdstepy: "Warszawa: mediana odstępu między przyjazdami na przystankach.",
    capIzochrony: "Łódź: zasięg dojazdu z wybranego punktu.",
    capOpoznienia: "Łódź: gdzie realizacja rozkładu zmienia dostępność (czerwony: mniej, niebieski: więcej).",
    capLodzkie: "Łódzkie: liczba miejsc osiągalnych w 30 minut (im ciemniej, tym więcej).",
    capGdzie: "Łódź w heksagonach 250 m, punkt wyjścia do filtrowania pod własne wymagania.",
    capSchemat: "Schemat linii tramwajowych Łodzi od 5.10.2026.",
    capMatsim: "Kutno, godz. 6:00: samochody z symulacji MATSim.",
    capGodzinowa: "Październik minus sierpień, godz. 8:00 (czerwony: mniej miejsc w zasięgu, niebieski: więcej).",
    capRemonty: "Łódź: mapa robót drogowych z licznikiem i osią czasu.",
    capDijkstra: "Odcinki osiągalne w 30 minut z przypiętego punktu.",
    capKierunki: "Róże kierunków tramwajów w polskich sieciach.",
    capPredkosc: "Łódź: prędkość tramwajów między przystankami, godz. 7–10.",
    capNo2: "Modelowane NO₂ i szkoły w Łodzi (model, nie pomiar).",
    langToggleAriaLabel: "Przełącz język",
    title: "Analizy mapowe — GISBoost",
    brandSub: "/ analizy mapowe",
    navCatalog: "Analizy",
    navReport: "Badanie: opóźnienia",
    navReportLodz: "Badanie: Łódzkie",
    h1: "Analizy mapowe",
    introHtml:
      'Interaktywne mapy z analiz przestrzennych <a href="https://gisboost.github.io/">GISBoost</a> — ' +
      "dostępność transportowa i pokrewne tematy. Każda analiza to osobny folder tego repo " +
      "i osobna podstrona; kod i metoda liczenia danych są opisane w README każdego folderu.",
    kwEyebrow: "Nowość · grudzień 2026",
    kwDesc: "Twój rok w łódzkiej komunikacji. Wybierz linię, przystanek i godzinę, a zobaczysz, jak naprawdę jeździł Twój kurs. Albo zobacz wyniki całej Łodzi: ponad 20 mln przyjazdów z 124 dni nagrań.",
    kwGo: "Sprawdź swój kurs →",
    kwCity: "Zobacz całą Łódź →",
    eyebrowAnalyses: "Dostępne analizy",
    card1Title: "Dojazd na uczelnię",
    card1Desc:
      "Dostępność do 3 uczelni w 6 polskich miastach w 30 min (spacer + transit), siatka heksagonalna 500 m — " +
      "dominująca uczelnia, liczba dostępnych, nakładanie stref.",
    card2Title: "Jak długo czekać na przystanku?",
    card2Desc:
      "Mediana odstępu między kolejnymi przyjazdami dowolnej linii na przystanku, siatka heksagonalna 500 m — " +
      "4 polskie miasta, dane GTFS-RT.",
    card3Title: "Dokąd dojadę?",
    card3Desc:
      "Interaktywna izochrona dojazdu transportem publicznym — najedź kursorem, przypnij pinezkę, " +
      "przesuwaj porę dnia suwakiem. Rozkład jazdy vs GTFS-RT, pilot: Łódź.",
    card4Title: "Ile kosztują opóźnienia?",
    card4Desc:
      "Gdzie rozkład zrealizowany P50 zmienia dostępność do szkół, aptek, uczelni i centrów handlowych — " +
      "statyczny vs zrealizowany, siatka heksagonalna 250 m i 500 m, 6 miast.",
    card5Title: "Dostępność w Łódzkiem",
    card5Desc:
      "Dostępność transportowa całego województwa łódzkiego na statycznym GTFS (10 kategorii, 177 gmin), " +
      "plus zmiana dostępności Łodzi między rozkładem a realizacją, trzy warianty dnia.",
    card6Title: "Gdzie mieszkać w Łodzi?",
    card6Desc:
      "Ustaw wymagania (do 5 celów dojazdu, przystanki, zieleń, hałas), a mapa heksagonów 250 m pokaże miejsca, które je spełniają. " +
      "Czasy z rozkładu i ze zrekonstruowanego GTFS-RT (P50/P85).",
    card7Title: "Schemat linii Łodzi",
    card7Desc:
      "Schemat linii tramwajowych, autobusowych i nocnych z rozkładu od 5.10.2026 — kliknij linię, żeby ją wyróżnić. " +
      "Porównanie ze stanem sprzed zmian i lista zmian linii. Tramwaje także na mapie miasta. PDF/SVG do druku.",
    card8Title: "Symulacja ruchu: Kutno, Berlin, Kelheim",
    card8Desc:
      "Nagranie jednej doby ruchu z symulacji MATSim (Kutno, Berlin, Kelheim): wybierz scenariusz i oglądaj auta na mapie, także z budynkami 3D " +
      "(obrót i pochylenie kamery). Działa w przeglądarce na komputerze.",
    card10Title: "Remonty dróg w Łodzi",
    card10Desc:
      "Ile remontów jezdni i torowisk trwało w Łodzi każdego dnia od 2021 do listopada 2026, w okresie wydłużonego biletu MPK i po nim. " +
      "Mapa z osią czasu, przetargi BZP, plany zamówień UMŁ i OSM.",
    reportRemontyTitle: "Remonty dróg a wydłużony bilet MPK",
    reportRemontyDesc:
      "Skąd dane o remontach (BZP, plany zamówień UMŁ, OSM), jak je liczyliśmy, czego nie widać i czy po końcu wydłużonego biletu remontów ubyło.",
    card9Title: "Łódź godzina po godzinie",
    card9Desc:
      "Animacja od 6:00 do 22:00: ile miejsc (szkoły, przychodnie, sklepy, kultura) osiągniesz w 30 minut komunikacją miejską, " +
      "w sierpniu, wrześniu i październiku 2026, na zrealizowanych rozkładach.",
    card11Title: "Jak rosną odcinki w Łodzi",
    card11Desc:
      "Najedź na heks 250 m, a zaświecą się prawdziwe odcinki tramwajów i autobusów osiągalne w 30 minut. " +
      "Przypnij punkt i suwakiem 0–60 min wydłuż zasięg. Wtorek 6.10.2026, rano 7–9 i popołudnie 14–18, mediana R5.",
    card12Title: "W którą stronę jedzie tramwaj?",
    card12Desc:
      "Róże kierunków tramwajów i autobusów w 7 sieciach: słupek połączony z mapą, filtr linii, pora dnia. Grafiki do pobrania.",
    tag7networks: "7 sieci",
    card13Title: "Prędkość MPK: rozkład a rzeczywistość",
    card13Desc:
      "Jak szybko naprawdę jeżdżą tramwaje i autobusy między przystankami: prędkość z rozkładu i z nagrań GTFS-RT z 34 dni roboczych " +
      "od 5.10.2026, na mapie z łukami (3D i 2D), z podziałem na pasma dnia.",
    tagTool: "narzędzie",
    tagWoj: "Województwo łódzkie",
    eyebrowReport: "Z tych danych",
    reportCardTitle: "Badanie: co „opóźnienia” robią z dostępnością",
    reportCardDesc:
      "Krótki raport z analizy dla 6 miast — czy opóźnienia uderzają w pierścień przesiadkowy wokół centrum " +
      "(hipoteza), dlaczego znak efektu zależy od tego, jak napięty jest rozkład, i ile heksagonów faktycznie się zmienia.",
    tagReport: "raport",
    tag6cities: "6 miast",
    tag4cities: "4 miasta",
    tagExperimental: "eksperymentalne",
    reportUczelnieTitle: "61% obszaru bez dostępu do uczelni",
    reportUczelnieDesc:
      "Dostępność do uczelni w 6 miastach — korekta metody (heksagony vs populacja), dochód jako słaby predyktor.",
    reportDochodTitle: "Ile zarabia Twój obwód?",
    reportDochodDesc:
      "Szacowanie dochodu na poziomie obwodu spisowego metodą MRP, tam gdzie polski spis go nie mierzy — metoda, walidacja, 6 miast.",
    reportDochodDostepnoscTitle: "Czy bieda oznacza gorszy dojazd?",
    reportDochodDostepnoscDesc:
      "Dochód a dostępność transportowa w Łodzi na zrealizowanym GTFS — korelacja słaba i zmienia znak, odległość od centrum tłumaczy więcej.",
    reportLodzTitle: "Jak zmierzyliśmy dostępność w całym województwie",
    reportLodzDesc:
      "Metoda, 8 feedów GTFS, próg przycięcia kategorii POI, wzrost dostępności 30→60 min zamiast delty RT, " +
      "i czy jednorodna ujemna delta Łodzi to efekt powrotu do szkoły.",
    footerHtml:
      'Kod: <a href="https://github.com/GISBoost/mapy-analizy">github.com/GISBoost/mapy-analizy</a> (AGPL-3.0) ' +
      "· dane pochodne z OpenStreetMap i GTFS poszczególnych operatorów",
  },
  en: {
    card14Title: "NO₂ near Łódź schools",
    card14Desc: "Modelled annual mean NO₂ (2024) at 587 schools and kindergartens, with an uncertainty interval and candidate low-emission zone areas. Prototype: a model estimate, not measurements. In Polish.",
    reportNo2Title: "NO₂ near schools: how the study was made",
    reportNo2Desc: "Step by step: data, model, validation, a check against traffic counts, legal conditions for a low-emission zone and what the model cannot see. Interactive charts, in Polish.",
    tagFilterLabel: "Filter by tag:",
    tagFilterAll: "all",
    capUczelnie: "Gdańsk: the dominant university within 30 minutes.",
    capOdstepy: "Warsaw: median headway at stops.",
    capIzochrony: "Łódź: travel-time reach from a chosen point.",
    capOpoznienia: "Łódź: where realized service changes accessibility (red: less, blue: more).",
    capLodzkie: "Łódzkie: places reachable in 30 minutes (darker means more).",
    capGdzie: "Łódź in 250 m hexes, the starting point for filtering by your own requirements.",
    capSchemat: "Łódź tram line diagram from 5 Oct 2026.",
    capMatsim: "Kutno, 6:00: cars from a MATSim simulation.",
    capGodzinowa: "October minus August, 8:00 (red: fewer places in reach, blue: more).",
    capRemonty: "Łódź: road works map with a counter and timeline.",
    capDijkstra: "Segments reachable in 30 minutes from a pinned point.",
    capKierunki: "Tram orientation roses in Polish networks.",
    capPredkosc: "Łódź: tram speed between stops, 7–10 a.m.",
    capNo2: "Modelled NO₂ and schools in Łódź (a model, not measurements).",
    langToggleAriaLabel: "Switch language",
    title: "Map analyses — GISBoost",
    brandSub: "/ map analyses",
    navCatalog: "Analyses",
    navReport: "Study: delays",
    navReportLodz: "Study: Łódzkie",
    h1: "Map analyses",
    introHtml:
      'Interactive maps from <a href="https://gisboost.github.io/">GISBoost</a>\'s spatial analyses — ' +
      "transit accessibility and related topics. Each analysis is its own folder in this repo " +
      "and its own page; the code and the data methodology are described in that folder's README.",
    kwEyebrow: "New · December 2026",
    kwDesc: "Your year on Łódź public transport. Pick a line, stop and time to see how your trip really ran, or see the whole city: over 20 million arrivals from 124 days of recordings. In Polish.",
    kwGo: "Check your trip →",
    kwCity: "See all of Łódź →",
    eyebrowAnalyses: "Available analyses",
    card1Title: "Getting to university",
    card1Desc:
      "Accessibility to 3 universities in 6 Polish cities within 30 min (walk + transit), 500 m hex grid — " +
      "dominant university, count reachable, overlapping catchments.",
    card2Title: "How long do you wait at the stop?",
    card2Desc:
      "Median headway between consecutive arrivals of any line at a stop, 500 m hex grid — " +
      "4 Polish cities, GTFS-RT data.",
    card3Title: "Where can I get to?",
    card3Desc:
      "Interactive transit-isochrone map — hover to preview, click to pin, scrub the time-of-day slider. " +
      "Scheduled vs. GTFS-RT, pilot: Łódź.",
    card4Title: "What do delays cost?",
    card4Desc:
      "Where the realized P50 schedule shifts reachability of schools, pharmacies, universities and malls — " +
      "scheduled vs. realized, 250 m and 500 m hex grid, 6 cities.",
    card5Title: "Accessibility in Łódzkie",
    card5Desc:
      "Transport accessibility across the whole Łódzkie voivodeship on static GTFS (10 categories, 177 " +
      "communes), plus the Łódź accessibility change between schedule and realized, three day variants.",
    card6Title: "Where to live in Łódź?",
    card6Desc:
      "Set your requirements (up to 5 commute destinations, stops, green space, noise) and the 250 m hex map shows the places that meet them. " +
      "Times from the timetable and from reconstructed GTFS-RT (P50/P85).",
    card7Title: "Łódź line diagram",
    card7Desc:
      "Diagram of tram, bus and night lines from the timetable valid from 5 Oct 2026 — click a line to highlight it. " +
      "Comparison with the network before the change and a list of line changes. Trams also on a city map. PDF/SVG for print.",
    card8Title: "Traffic simulation: Kutno, Berlin, Kelheim",
    card8Desc:
      "A recording of one day of traffic from a MATSim simulation (Kutno, Berlin, Kelheim): pick a scenario and watch the cars on the map, with 3D buildings " +
      "(rotate and tilt the camera). Works in a desktop browser.",
    card10Title: "Road works in Lodz",
    card10Desc:
      "How many road and tram-track works were under way in Lodz each day from 2021 to November 2026, during the extended MPK ticket and after it. " +
      "Map with a timeline, BZP tenders, city procurement plans and OSM.",
    reportRemontyTitle: "Road works and the extended MPK ticket",
    reportRemontyDesc:
      "Where the road-works data comes from (BZP, city procurement plans, OSM), how we counted it, what it misses, and whether works declined after the extended ticket ended.",
    card9Title: "Lodz hour by hour",
    card9Desc:
      "An animation from 6:00 to 22:00: how many places (schools, clinics, shops, culture) you reach in 30 minutes by public transport, " +
      "in August, September and October 2026, on realized timetables.",
    card11Title: "How the segments grow in Łódź",
    card11Desc:
      "Hover a 250 m hex and the real tram and bus segments reachable in 30 minutes light up. " +
      "Pin a point and stretch the reach from 0 to 60 minutes. Tuesday 6 Oct 2026, morning 7–9 and afternoon 14–18, R5 median.",
    card12Title: "Which way does the tram run?",
    card12Desc:
      "Orientation roses of trams and buses in 7 networks: each bar linked to the map, line filter, time of day. Graphics to download.",
    tag7networks: "7 networks",
    card13Title: "Transit speed: timetable vs reality",
    card13Desc:
      "How fast trams and buses really run between stops: speed from the timetable and from GTFS-RT recordings over 34 working days " +
      "from 5 Oct 2026, on an arc map (3D and 2D), by time-of-day band.",
    tagTool: "tool",
    tagWoj: "Łódzkie voivodeship",
    eyebrowReport: "From this data",
    reportCardTitle: "Study: what “delays” do to accessibility",
    reportCardDesc:
      "A short write-up of the 6-city analysis — whether delays hit a transfer ring around the core " +
      "(the hypothesis), why the sign of the effect depends on how tight the timetable is, and how many hexagons actually move.",
    tagReport: "write-up",
    tag6cities: "6 cities",
    tag4cities: "4 cities",
    tagExperimental: "experimental",
    reportUczelnieTitle: "61% of the area without university access",
    reportUczelnieDesc:
      "University accessibility in 6 cities — correcting the method (hexagons vs. population), income as a weak predictor.",
    reportDochodTitle: "How much does your precinct earn?",
    reportDochodDesc:
      "Estimating income at the census-precinct level with MRP, where the Polish census doesn't measure it — method, validation, 6 cities.",
    reportDochodDostepnoscTitle: "Does poverty mean a worse commute?",
    reportDochodDostepnoscDesc:
      "Income and transit accessibility in Łódź on realized GTFS — a weak correlation that flips sign, distance from the centre explains more.",
    reportLodzTitle: "How we measured accessibility across the whole voivodeship",
    reportLodzDesc:
      "Method, 8 GTFS feeds, the POI category coverage threshold, 30→60 min accessibility growth instead " +
      "of an RT delta, and whether Łódź's uniform negative delta is a back-to-school effect.",
    footerHtml:
      'Code: <a href="https://github.com/GISBoost/mapy-analizy">github.com/GISBoost/mapy-analizy</a> (AGPL-3.0) ' +
      "· data derived from OpenStreetMap and each operator's GTFS",
  },
};

function getLang() {
  return localStorage.getItem(LANG_STORAGE_KEY) === "en" ? "en" : "pl";
}

function setLang(lang) {
  const next = lang === "en" ? "en" : "pl";
  localStorage.setItem(LANG_STORAGE_KEY, next);
  document.documentElement.lang = next;
  applyStaticI18n();
  updateLangToggleButton();
}

function t(key, vars) {
  const dict = STRINGS[getLang()];
  let str = Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : key;
  if (vars) {
    Object.keys(vars).forEach((k) => { str = str.split(`{${k}}`).join(vars[k]); });
  }
  return str;
}

function applyStaticI18n() {
  document.title = t("title");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAriaLabel)); });
}
function updateLangToggleButton() {
  const btn = document.getElementById("langToggleBtn");
  if (btn) btn.textContent = getLang() === "pl" ? "EN" : "PL";
}

document.addEventListener("DOMContentLoaded", () => {
  document.documentElement.lang = getLang();
  applyStaticI18n();
  updateLangToggleButton();
  const btn = document.getElementById("langToggleBtn");
  if (btn) btn.addEventListener("click", () => setLang(getLang() === "pl" ? "en" : "pl"));
});
