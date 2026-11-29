"use strict";
// PL/EN strings, same pattern as the other map pages (flat dicts, {placeholder}, key mapyAnalizyLang).
// ?lang= in the URL wins over the stored choice.

const LANG_STORAGE_KEY = "mapyAnalizyLang";

const STRINGS = {
  pl: {
    langToggleAriaLabel: "Przełącz język",
    themeToggle: "Motyw",
    themeToggleAriaLabel: "Przełącz motyw jasny/ciemny",
    navAll: "Analizy",
    navHere: "Kierunki linii",
    title: "W którą stronę jedzie tramwaj? — GISBoost",
    h1: "W którą stronę jedzie tramwaj?",
    kicker: "Róża kierunków · {mode} · 7 sieci",
    lead: "Kierunek każdego odcinka trasy tramwajów i autobusów w 7 sieciach (6 miast i GZM). Im dłuższy słupek, tym więcej trasy biegnie w tę stronę. Rozkład na środę {date}.",
    modeTram: "Tramwaje",
    modeBus: "Autobusy",
    modeTramLower: "tramwaje",
    modeBusLower: "autobusy",
    modeAria: "Rodzaj transportu",
    wAria: "Ważenie",
    wLines: "Linie",
    wNetwork: "Sieć",
    wTrips: "Kursy",
    wLinesDesc: "główny wariant każdej linii; odcinek, którym jeżdżą 3 linie, liczy się 3 razy",
    wNetworkDesc: "każdy odcinek sieci liczony raz",
    wTripsDesc: "długość × liczba kursów w ciągu dnia",
    citiesAria: "Sieć",
    phiLabel: "Uporządkowanie kierunków · {view}",
    phiHelp: "0 = brak dominującego kierunku, 1 = jedna idealna siatka prostopadła",
    phiRank: "w rankingu sieci: <b>{v}</b> · {place}. miejsce wśród 7 sieci",
    phiPlace: "{place}. miejsce wśród 7 sieci",
    viewLines: "widok linii",
    viewNetwork: "sieć",
    viewTrips: "widok kursów",
    viewFiltered: "wybrane linie",
    hourLabel: "Pora dnia",
    allDay: "cały dzień",
    play: "Odtwórz godziny",
    pause: "Zatrzymaj",
    hourSwitched: "Pora dnia działa na ważeniu „Kursy”, więc widok przełączył się na kursy.",
    hourStats: "{h}:00–{h}:59 · {trips} kursów · {km} km",
    hourHint: "Róża dla jednej godziny: kursy, które ruszają z pierwszego przystanku w tej godzinie. Przesuń suwak albo naciśnij ▶.",
    smallSample: "mała próba",
    hourEmpty: "Brak kursów o tej godzinie.",
    pinned: "Przypięty kierunek <b>{a}°–{b}°</b> (±5°). Kliknij ponownie albo Esc, żeby odpiąć.",
    hint: "Najedź na słupek, żeby zobaczyć ten kierunek na mapie. Kliknij, żeby przypiąć.",
    scaleCommon: "Skala wspólna dla 7 sieci",
    scaleFitted: "Skala dopasowana do widoku",
    scaleHours: "Skala stała dla wszystkich godzin",
    linesH: "Linie",
    linesSearch: "Szukaj linii, np. 8 albo 10A",
    linesClear: "Wyczyść",
    linesSelected: "Wybrane: {n}",
    busLinesNote: "{n} linii. Kolor autobusów to kierunek odcinka (6 pasm po 30°), ten sam na róży i na mapie; wybierz linie, żeby zobaczyć je osobno.",
    moreLines: "i {n} innych, wpisz numer",
    legendAria: "Filtr linii",
    rankingH: "Która sieć jest najbardziej w kratę?",
    rankingNote: "Ważenie „Sieć”: każdy odcinek liczony raz. Uporządkowanie kierunków: 0 = brak dominującego kierunku, 1 = idealna siatka.",
    rankingFoot: "Wspólne miejsce: kolejność zależy od ustawienia przedziałów kątowych.",
    downloadsH: "Plansze do pobrania",
    downloadPng: "Pobierz PNG tego widoku",
    downloadsNote: "Grafiki 4:5 i 9:16 do mediów społecznościowych oraz karuzela PDF.",
    methodH: "Jak to policzone",
    methodHtml:
      "<p>Trasy z rozkładów GTFS na środę {date} dzielimy na kawałki do 10 m i bierzemy tylko te w granicach miasta. Kierunek kawałka liczymy osiowo (0–180°): tor działa w obie strony, więc słupki naprzeciw siebie są równe. Przedziały mają 10°, wyśrodkowane na 0°, 10°, 20°… Pole wycinka odpowiada udziałowi długości.</p>" +
      "<p><b>Sieć</b>: każdy odcinek liczony raz (równoległe kawałki bliżej niż 25 m o podobnym kierunku to jeden odcinek), wspólny odcinek dzielony po równo między linie. <b>Linie</b>: najczęstszy wariant każdej linii i kierunku. <b>Kursy</b>: długość × liczba kursów; godzina to odjazd z pierwszego przystanku.</p>" +
      "<p>Uporządkowanie kierunków wg G. Boeinga (<a href=\"https://arxiv.org/abs/1808.00600\">Urban spatial order</a>, 2019) z entropii 36 przedziałów. To miara „kratowości” sieci, nie jakości transportu. Ranking na ważeniu „Sieć”; miejsce wspólne, gdy kolejność zmienia się przy przesunięciu przedziałów o 0°, 2,5°, 5° albo 7,5°. Przycięcie do granic ma znaczenie: bez niego Łódź spada z 0,26 do 0,23 (nadal 1. miejsce).</p>" +
      "<p>Autobusy obejmują wszystkie linie, także nocne i zastępcze. Granice to obrys siatki heksagonów z analizy izochron, przybliżenie granic administracyjnych. Kursy bez kształtu trasy pominięte: {noShape}.</p>",
    noShapeNone: "brak",
    sourcesH: "Dane i licencje",
    footerBackLink: "&larr; wszystkie analizy",
    footerData: "Dane: rozkłady GTFS operatorów ({date}) przez easy-GTFS-RT · metoda wg G. Boeinga (2019) · podkład © OpenStreetMap contributors",
    footerCode: "Kod i dane:",
    loading: "wczytywanie danych…",
    errorLoad: "Nie udało się wczytać danych.",
    retry: "Spróbuj ponownie",
    tipDir: "Kierunek {a}°–{b}° (±5°)",
    tipShare: "{v}% widoku",
    tipLines: "Linie: {lines}",
    binAria: "Kierunek {a}° i {b}°: {v}% długości",
    tableCaption: "Udział długości w kierunkach (przedziały 10°)",
    tableDir: "Kierunek",
    tableShare: "Udział",
    pngTitle: "W którą stronę jedzie tramwaj?",
    pngFooter: "Rozkład {date} · gisboost.github.io/mapy-analizy/kierunki-linii · GISBoost",
    pngMoreLines: "+ {n} linii",
    hourShort: "godz. {h}:00",
    cityOrderAria: "{city}, uporządkowanie {v}",
  },
  en: {
    langToggleAriaLabel: "Switch language",
    themeToggle: "Theme",
    themeToggleAriaLabel: "Toggle light/dark theme",
    navAll: "Analyses",
    navHere: "Line orientation",
    title: "Which way does the tram run? — GISBoost",
    h1: "Which way does the tram run?",
    kicker: "Orientation rose · {mode} · 7 networks",
    lead: "The bearing of every stretch of tram and bus route in 7 networks (6 cities and the GZM metropolis). The longer the bar, the more route runs that way. Timetable for Wednesday {date}.",
    modeTram: "Trams",
    modeBus: "Buses",
    modeTramLower: "trams",
    modeBusLower: "buses",
    modeAria: "Mode",
    wAria: "Weighting",
    wLines: "Lines",
    wNetwork: "Network",
    wTrips: "Trips",
    wLinesDesc: "main variant of each line; a stretch used by 3 lines counts 3 times",
    wNetworkDesc: "each stretch of network counted once",
    wTripsDesc: "length × number of trips in the day",
    citiesAria: "Network",
    phiLabel: "Orientation order · {view}",
    phiHelp: "0 = no preferred direction, 1 = one perfect grid",
    phiRank: "in the network ranking: <b>{v}</b> · place {place} of 7 networks",
    phiPlace: "place {place} of 7 networks",
    viewLines: "lines view",
    viewNetwork: "network",
    viewTrips: "trips view",
    viewFiltered: "selected lines",
    hourLabel: "Time of day",
    allDay: "all day",
    play: "Play hours",
    pause: "Pause",
    hourSwitched: "Time of day works on the “Trips” weighting, so the view switched to trips.",
    hourStats: "{h}:00–{h}:59 · {trips} trips · {km} km",
    hourHint: "Rose for one hour: trips leaving their first stop in that hour. Drag the slider or press ▶.",
    smallSample: "small sample",
    hourEmpty: "No trips at this hour.",
    pinned: "Pinned bearing <b>{a}°–{b}°</b> (±5°). Click again or press Esc to unpin.",
    hint: "Hover a bar to see that bearing on the map. Click to pin it.",
    scaleCommon: "Scale shared by all 7 networks",
    scaleFitted: "Scale fitted to this view",
    scaleHours: "Same scale for every hour",
    linesH: "Lines",
    linesSearch: "Find a line, e.g. 8 or 10A",
    linesClear: "Clear",
    linesSelected: "Selected: {n}",
    busLinesNote: "{n} lines. Bus colour shows the direction of each stretch (6 bands of 30°), the same on the rose and the map; pick lines to see them separately.",
    moreLines: "and {n} more, type a number",
    legendAria: "Line filter",
    rankingH: "Which network is the most grid-like?",
    rankingNote: "“Network” weighting: each stretch counted once. Orientation order: 0 = no preferred direction, 1 = perfect grid.",
    rankingFoot: "Shared place: the order depends on how the angle bins are set.",
    downloadsH: "Graphics to download",
    downloadPng: "Download PNG of this view",
    downloadsNote: "4:5 and 9:16 graphics for social media and a PDF carousel.",
    methodH: "How it was measured",
    methodHtml:
      "<p>Routes from the GTFS timetables for Wednesday {date} are cut into pieces of up to 10 m; only pieces inside the city boundary count. The bearing of a piece is axial (0–180°): a track runs both ways, so opposite bars are equal. Bins are 10° wide, centred on 0°, 10°, 20°… The area of a wedge matches the share of length.</p>" +
      "<p><b>Network</b>: each stretch counted once (parallel pieces closer than 25 m with a similar bearing are one stretch), a shared stretch split equally between lines. <b>Lines</b>: the most frequent variant of each line and direction. <b>Trips</b>: length × number of trips; the hour is the departure from the first stop.</p>" +
      "<p>Orientation order after G. Boeing (<a href=\"https://arxiv.org/abs/1808.00600\">Urban spatial order</a>, 2019), from the entropy of 36 bins. It measures how grid-like a network is, not how good the transport is. The ranking uses the “Network” weighting; places are shared when the order changes with bin offsets of 0°, 2.5°, 5° or 7.5°. Clipping to the boundary matters: without it Łódź drops from 0.26 to 0.23 (still first).</p>" +
      "<p>Buses include every line, night and replacement lines too. Boundaries are the outline of the hexagon grid from the isochrone analysis, an approximation of the administrative borders. Trips without a route shape were left out: {noShape}.</p>",
    noShapeNone: "none",
    sourcesH: "Data and licences",
    footerBackLink: "&larr; all analyses",
    footerData: "Data: operators’ GTFS timetables ({date}) via easy-GTFS-RT · method after G. Boeing (2019) · basemap © OpenStreetMap contributors",
    footerCode: "Code and data:",
    loading: "loading data…",
    errorLoad: "Could not load the data.",
    retry: "Try again",
    tipDir: "Bearing {a}°–{b}° (±5°)",
    tipShare: "{v}% of the view",
    tipLines: "Lines: {lines}",
    binAria: "Bearing {a}° and {b}°: {v}% of length",
    tableCaption: "Share of length by bearing (10° bins)",
    tableDir: "Bearing",
    tableShare: "Share",
    pngTitle: "Which way does the tram run?",
    pngFooter: "Timetable {date} · gisboost.github.io/mapy-analizy/kierunki-linii · GISBoost",
    pngMoreLines: "+ {n} lines",
    hourShort: "{h}:00",
    cityOrderAria: "{city}, orientation order {v}",
  },
};

function getLang() {
  const q = new URLSearchParams(location.search).get("lang");
  if (q === "pl" || q === "en") return q;
  try { return localStorage.getItem(LANG_STORAGE_KEY) === "en" ? "en" : "pl"; } catch (e) { return "pl"; }
}

let onLangChange = null;
function setLangChangeHandler(fn) { onLangChange = fn; }

let currentLang = getLang();
function setLang(lang) {
  currentLang = lang === "en" ? "en" : "pl";
  try { localStorage.setItem(LANG_STORAGE_KEY, currentLang); } catch (e) { /* private mode */ }
  document.documentElement.lang = currentLang;
  applyStaticI18n();
  if (onLangChange) onLangChange();
}
function lang() { return currentLang; }

function t(key, vars) {
  const dict = STRINGS[currentLang];
  let str = Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : key;
  if (vars) Object.keys(vars).forEach((k) => { str = str.split(`{${k}}`).join(vars[k]); });
  return str;
}

// numbers in the current language: decimal comma in Polish
function num(v, digits = 2) {
  return v.toLocaleString(currentLang === "en" ? "en-GB" : "pl-PL", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function applyStaticI18n() {
  document.title = t("title");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAriaLabel)); });
  const btn = document.getElementById("langToggleBtn");
  if (btn) btn.textContent = currentLang === "pl" ? "EN" : "PL";
}
