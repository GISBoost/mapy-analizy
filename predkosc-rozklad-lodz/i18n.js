"use strict";

// PL/EN i18n, same pattern as the other mapy-analizy pages (flat dicts, {placeholder} substitution,
// shared localStorage key so the language toggle stays in sync across pages). Tone: descriptive, no blame (decision K9).

const LANG_STORAGE_KEY = "mapyAnalizyLang";

const STRINGS = {
  pl: {
    langToggleAriaLabel: "Przełącz język",
    themeToggle: "Motyw",
    themeToggleAriaLabel: "Przełącz motyw jasny/ciemny",
    title: "Prędkość rozkładowa i zrealizowana MPK Łódź — GISBoost",
    topnavAnalyses: "Analizy",
    topnavThis: "Prędkość MPK",
    h1: "Prędkość MPK Łódź",
    leadHtml: "Jak szybko jeżdżą tramwaje i autobusy między przystankami: <b>z rozkładu</b> i <b>z nagrań</b> pozycji pojazdów z 34 dni roboczych.",
    eyebrowMetric: "Co pokazać",
    eyebrowBand: "Pasmo (odjazd z przystanku)",
    eyebrowMode: "Rodzaj i linia",
    line: "Linia",
    lineAll: "Wszystkie linie",
    mode: { all: "Wszystkie", tram: "Tramwaje", bus: "Autobusy" },
    metric: { real: "Realizacja", sched: "Rozkład", diff: "Różnica", ratio: "Stosunek" },
    metricLong: {
      real: "Prędkość zrealizowana (mediana)", sched: "Prędkość rozkładowa (mediana)",
      diff: "Zrealizowana minus rozkładowa", ratio: "Zrealizowana / rozkładowa",
    },
    band: { morning: "07–10", day: "10–16", evening: "16–20", all: "Dzień 06–22" },
    bandLong: { morning: "07–10", day: "10–16", evening: "16–20", all: "cały dzień 06–22" },
    legendSpeed: "Prędkość, km/h",
    legendDiff: "Różnica prędkości, km/h",
    legendRatio: "Stosunek prędkości",
    classSpeed: ["poniżej 10", "10–15", "15–25", "powyżej 25"],
    classDiff: ["wolniej o ponad 4", "wolniej o 1,5–4", "zgodnie (±1,5)", "szybciej o 1,5–4", "szybciej o ponad 4"],
    classRatio: ["poniżej 0,7", "0,7–0,9", "0,9–1,1 (zgodnie)", "1,1–1,3", "powyżej 1,3"],
    legendGrey: "za mało danych, koniec trasy lub brak ciągu",
    noteSpeed: "Progi 10/15/25 km/h jak na mapie z Mediolanu (skala miejska, nie ocena). Łuk jest tym wyższy, im dłużej trwa przejazd kilometra. Brak odcinka = w rozkładzie z dnia referencyjnego nic tam w tym paśmie nie kursuje (zob. Źródła i metoda).",
    noteDiff: "Różnica jest liczona na ciągu 3 kolejnych odcinków z tych samych obserwacji, bo rozkład w pełnych minutach jest zbyt zgrubny dla pojedynczej pary. Wysokość łuku: czas przejazdu kilometra według realizacji.",
    pillStatSpeed: "średnio {v} km/h, {n} odc.",
    pillStatRatio: "mediana {v}, {n} odc.",
    pillNoData: "brak danych",
    tipSeg: "{a} → {b}",
    tipValue: "{m}: {v}",
    tipNoData: "za mało danych",
    detailCloseAria: "Zamknij szczegóły",
    zoomInAria: "Przybliż", zoomOutAria: "Oddal", btn3dAria: "Przełącz widok 3D i 2D",
    hidePanelAria: "Zwiń panel", sheetAria: "Rozwiń lub zwiń menu", panelToggleAria: "Pokaż lub ukryj ustawienia",
    detail: {
      length: "długość {m} m", dir: "kierunek {d}", sched: "Rozkład", real: "Realizacja", obs: "obs. (dni)",
      cur: "Teraz: {m}, {b}", chainTitle: "Na ciągu 3 par", chainSched: "rozkład", chainReal: "realizacja", chainRatio: "stosunek",
      chainNone: { first: "Brak ciągu: pierwsza para trasy.", last: "Brak ciągu: ostatnia para trasy.", insufficient: "Ciąg ma za mało obserwacji (próg: 10 z 5 dni).", none: "Brak ciągu 3 par z obserwacjami w tym paśmie.", nosched: "W paśmie nie ma kursu w rozkładzie." },
      p85: "Wolniejszy koniec: 15% przejazdów tego odcinka trwało dłużej, czyli prędkość poniżej {v} km/h (85. percentyl czasu odcinka, nie całej podróży).",
      pct: "Wolniej niż {p}% widocznych odcinków z danymi.",
      noReal: "Realizacja: za mało obserwacji (próg: 10 z 5 dni).",
      noRealNone: "W tym paśmie w rozkładzie nie ma tu kursów.",
      noSched: "Brak kursów w rozkładzie w tym paśmie.",
      noObs: "Rozkład jest, nagrań brak (np. pojazdy bez pozycji w feedzie).",
      hiddenNone: "Ten odcinek nie kursuje w wybranym paśmie, więc nie ma go na mapie.",
      hiddenFilter: "Ten odcinek jest ukryty przez bieżący rodzaj lub linię, więc nie jest podświetlony na mapie.",
      ids: "Identyfikatory", from: "z", to: "do",
      notes: [
        "Rozkład podaje czas w pełnych minutach, więc prędkość rozkładowa krótkiego odcinka jest przybliżona.",
        "Realizacja to typowa prędkość zrekonstruowana z pozycji pojazdów co ok. 60 s, nie zapis jednego kursu.",
      ],
    },
    methodTitle: "Źródła i metoda",
    sourceShort: "Źródło: ZDiT / Urząd Miasta Łodzi, otwarte.miasto.lodz.pl",
    method: {
      source: "<b>Źródło:</b> ZDiT / Urząd Miasta Łodzi, otwarte.miasto.lodz.pl (rozkład GTFS). Realizacja z nagrań GTFS-RT VehiclePositions: <a href=\"https://github.com/GISBoost/easy-GTFS-RT\">easy-GTFS-RT</a>. Mapa: © <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a>.",
      window: "<b>Okno danych:</b> {n} dni roboczych od {a} do {b} (rozkład obowiązujący od 5.10.2026; dni sprzed zmiany nie są użyte). Pominięte dni: {x} (niepełne nagrania albo dni nietypowe, np. święto). Rozkład, zestaw odcinków, geometria i nazwy pochodzą z publikacji z {ref}; nagrania z całego okna są dopasowane do tych odcinków. Dane zbudowano {built}.",
      method: "<b>Metoda:</b> odcinek to para kolejnych przystanków jednej linii i kierunku. Rozkład: mediana (przyjazd na następnym minus odjazd z poprzedniego), prędkość = długość / mediana czasu. Realizacja: mediana czasu odcinka z różnic kolejnych obserwacji, tylko odcinki z co najmniej 10 obserwacjami z 5 dni. Czas zrealizowany obejmuje postój na przystanku (nie jest wydzielony), a w rozkładzie postoje są zerowe, więc realizacja jest z natury metody nieco wolniejsza. Pasmo wg rozkładowego odjazdu z przystanku początkowego.",
      cleaning: "<b>Czyszczenie rozkładu:</b> z rozkładu z {ref} usunięto {n} kursów ({p}%) o nagłówkach „przejazd techniczny”, „przewóz pracowników” oraz wszystkie zjazdy i dojazdy do zajezdni; pominięte są też linie 6. i 61 do Zgierza (brak ich w nagraniach, {x} kursów). Z mapy zniknęły odcinki, którymi jeździły tylko te kursy (razem ok. 22% km). Założenie, że kursy do zajezdni nie wożą pasażerów, nie jest potwierdzone u operatora.",
      coverage: "<b>Pokrycie</b> (km odcinków, które w paśmie mają kursy w rozkładzie): realizacja spełnia próg na {v}% w paśmie {b}; ciągi 3 par na {c}%.",
      limits: "<b>Ograniczenia:</b> rozkład w pełnych minutach (krótki odcinek jest zgrubny, stąd różnica na ciągach); realizacja to typowa prędkość z pozycji co ok. 60 s, nie punktualność ani ocena przewoźnika; „P85” to wolniejszy koniec rozkładu czasów odcinka; wysokość łuku to grafika (maks. 12 min/km). Część linii nie występuje w nagraniach (szary odcinek). Mapa nie dowodzi winy operatora. Około 17–23% wierszy nagrań dziennie (przystanki bez pomiaru) nie wchodzi do realizacji.",
      avg: "<b>Średnia na pasku</b> to prędkość ważona długością odcinków (każdy odcinek liczy się raz), nie liczbą kursów, więc różni się od średniej po przejazdach.",
      files: "<b>Dane:</b> <a href=\"data/manifest.json\">manifest.json</a> (sumy kontrolne wejść i plików, wykluczenia), wersja metody {mv}.",
    },
    toastFallback: "Telefon ma trudności z 3D, więc przełączyłem na widok 2D. Przycisk 3D włączy łuki z powrotem.",
    loadError: "Nie udało się wczytać danych.",
    loadErrorOld: "Ta przeglądarka jest zbyt stara, żeby rozpakować dane (brak obsługi dekompresji). Zaktualizuj ją i spróbuj ponownie.",
    miniShort: ["<10", "10–15", "15–25", ">25"], miniGrey: "brak danych", miniDiff: ["wolniej", "szybciej"],
    loadMsgs: ["Ładujemy mapę…", "Rozkładamy łuki nad ulicami…", "Liczymy prędkości odcinków…", "Jeszcze tylko chwilka…"],
    segmentsShort: "odc.",
    searchPlaceholder: "Szukaj przystanku (nazwa lub id)",
    searchAria: "Wyszukiwarka przystanku",
    searchNone: "Brak pasujących przystanków",
    analysisBtnAria: "Analiza: podsumowanie, ranking, tabela",
    analysisClose: "Zamknij analizę",
    tabs: { summary: "Podsumowanie", rank: "Najwolniej", table: "Tabela" },
    an: {
      scope: "Zakres: {mode}, {line}, pasmo {band}",
      profile: "Profil sieci w zakresie",
      stat: "{n} odcinków, {km} km, {l} linii",
      schedLbl: "Rozkład", schedOkLbl: "Rozkład na odcinkach q=ok", realLbl: "Realizacja (q=ok)",
      meanMed: "średnia {a} km/h, mediana {b} km/h",
      noData: "Za mało danych (brak realizacji): {p}% km zakresu.",
      noDataNone: "Brak odcinków w zakresie.",
      histSpeed: "Rozkład km odcinków wg prędkości", histDiff: "Rozkład km odcinków wg różnicy (km/h)", histRatio: "Rozkład km odcinków wg stosunku",
      histGrey: "brak", histKm: "km",
      bandsTitle: "Pasma na wspólnej kohorcie",
      bandsNote: "Odcinki z realizacją q=ok w trzech pasmach naraz: {n} odc., {km} km. Prędkość ważona długością; porównanie z rozkładem na tych samych odcinkach.",
      bandsEmpty: "Zbyt mało odcinków z danymi we wszystkich trzech pasmach.",
      rankReal: "Gdzie najwolniej: realizacja", rankSched: "Gdzie najwolniej: rozkład", rankDiff: "Największe spowolnienie względem rozkładu", rankRatio: "Najniższy stosunek do rozkładu",
      rankNote: "Jeden odcinek na linię, długość co najmniej 150 m, bez pętli na tym samym przystanku (tam liczy się też postój na krańcówce). Realizacja tylko przy q=ok (10 obs. z 5 dni), rozkład tylko przy co najmniej 2 kursach, różnica tylko na ciągu 3 par z q=ok.",
      rankEmpty: "Brak odcinków spełniających warunki.",
      th: { line: "Linia", seg: "Odcinek", len: "Dł. m", sched: "Rozkł.", real: "Real.", diff: "Różn.", ratio: "Stosunek", obs: "Obs." },
      tableNote: "Odcinki widoczne na mapie w bieżącym paśmie i filtrach; kliknij nagłówek, żeby sortować, wiersz, żeby zobaczyć odcinek.",
      page: "Strona {a} z {b}", prev: "Poprzednia", next: "Następna", rows: "{n} odcinków",
      csv: "CSV", png: "PNG", link: "Link",
      csvAria: "Pobierz CSV odcinków z bieżącego zakresu", pngAria: "Pobierz obraz widoku mapy", linkAria: "Skopiuj link do bieżącego widoku",
      copied: "Skopiowano link do widoku.", copyFail: "Nie udało się skopiować. Skopiuj adres z paska przeglądarki.",
      pngBusy: "Przygotowuję obraz…", pngFail: "Nie udało się przygotować obrazu.",
      none: "—",
    },
    stopT: { lines: "Linie", out: "Odjeżdżają stąd", inn: "Przyjeżdżają tu", none: "Brak odcinków w bieżących filtrach.", id: "Id przystanku" },
    csvHead: ["linia", "rodzaj", "kierunek", "z_przystanku", "do_przystanku", "id_z", "id_do", "dlugosc_m", "pasmo", "v_rozklad_kmh", "n_rozklad", "v_real_p50_kmh", "v_real_p85_kmh", "n_real", "dni_real", "jakosc", "n_ciag", "dni_ciag", "v_rozklad_ciag_kmh", "v_real_ciag_kmh", "jakosc_ciag", "roznica_kmh", "stosunek", "koniec_trasy", "id_odcinka"],
    pngTitle: "Prędkość MPK Łódź", pngWindow: "Okno danych: {n} dni roboczych {a} do {b}", pngNorth: "N",
  },
  en: {
    langToggleAriaLabel: "Switch language",
    themeToggle: "Theme",
    themeToggleAriaLabel: "Switch light/dark theme",
    title: "Scheduled and realised speed of Lodz public transport: GISBoost",
    topnavAnalyses: "Analyses",
    topnavThis: "Transit speed",
    h1: "Lodz transit speed",
    leadHtml: "How fast trams and buses run between stops: <b>from the timetable</b> and <b>from recorded</b> vehicle positions over 34 working days.",
    eyebrowMetric: "Show",
    eyebrowBand: "Band (departure from the stop)",
    eyebrowMode: "Mode and line",
    line: "Line",
    lineAll: "All lines",
    mode: { all: "All", tram: "Trams", bus: "Buses" },
    metric: { real: "Realised", sched: "Timetable", diff: "Difference", ratio: "Ratio" },
    metricLong: {
      real: "Realised speed (median)", sched: "Timetable speed (median)",
      diff: "Realised minus timetable", ratio: "Realised / timetable",
    },
    band: { morning: "07–10", day: "10–16", evening: "16–20", all: "Day 06–22" },
    bandLong: { morning: "07–10", day: "10–16", evening: "16–20", all: "whole day 06–22" },
    legendSpeed: "Speed, km/h",
    legendDiff: "Speed difference, km/h",
    legendRatio: "Speed ratio",
    classSpeed: ["below 10", "10–15", "15–25", "above 25"],
    classDiff: ["slower by over 4", "slower by 1.5–4", "as scheduled (±1.5)", "faster by 1.5–4", "faster by over 4"],
    classRatio: ["below 0.7", "0.7–0.9", "0.9–1.1 (as scheduled)", "1.1–1.3", "above 1.3"],
    legendGrey: "too little data, route end or no chain",
    noteSpeed: "Thresholds 10/15/25 km/h follow the Milan map (an urban scale, not a rating). The arc is higher the longer one kilometre takes. A missing segment means that in the reference-day timetable nothing runs there in this band (see Sources and method).",
    noteDiff: "The difference is computed on a chain of 3 consecutive segments from the same observations, because a timetable in whole minutes is too coarse for a single pair. Arc height: realised time per kilometre.",
    pillStatSpeed: "avg {v} km/h, {n} seg.",
    pillStatRatio: "median {v}, {n} seg.",
    pillNoData: "no data",
    tipSeg: "{a} → {b}",
    tipValue: "{m}: {v}",
    tipNoData: "too little data",
    detailCloseAria: "Close details",
    zoomInAria: "Zoom in", zoomOutAria: "Zoom out", btn3dAria: "Switch between 3D and 2D",
    hidePanelAria: "Collapse panel", sheetAria: "Expand or collapse the menu", panelToggleAria: "Show or hide the settings",
    detail: {
      length: "length {m} m", dir: "direction {d}", sched: "Timetable", real: "Realised", obs: "obs. (days)",
      cur: "Now: {m}, {b}", chainTitle: "On a chain of 3 pairs", chainSched: "timetable", chainReal: "realised", chainRatio: "ratio",
      chainNone: { first: "No chain: first pair of the route.", last: "No chain: last pair of the route.", insufficient: "The chain has too few observations (threshold: 10 from 5 days).", none: "No 3-pair chain with observations in this band.", nosched: "No scheduled trip in this band." },
      p85: "Slower end: 15% of the runs over this segment took longer, i.e. a speed below {v} km/h (85th percentile of the segment time, not of the whole trip).",
      pct: "Slower than {p}% of the visible segments with data.",
      noReal: "Realised: too few observations (threshold: 10 from 5 days).",
      noRealNone: "The timetable has no trips here in this band.",
      noSched: "No scheduled trips in this band.",
      noObs: "Scheduled, but no recordings (e.g. vehicles without positions in the feed).",
      hiddenNone: "This segment does not run in the selected band, so it is not on the map.",
      hiddenFilter: "This segment is hidden by the current mode or line, so it is not highlighted on the map.",
      ids: "Identifiers", from: "from", to: "to",
      notes: [
        "The timetable gives times in whole minutes, so the scheduled speed of a short segment is approximate.",
        "Realised is a typical speed reconstructed from vehicle positions every ~60 s, not a record of one trip.",
      ],
    },
    methodTitle: "Sources and method",
    sourceShort: "Source: ZDiT / Lodz City Hall, otwarte.miasto.lodz.pl",
    method: {
      source: "<b>Source:</b> ZDiT / Urząd Miasta Łodzi, otwarte.miasto.lodz.pl (GTFS timetable). Realised from recorded GTFS-RT VehiclePositions: <a href=\"https://github.com/GISBoost/easy-GTFS-RT\">easy-GTFS-RT</a>. Map: © <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a>.",
      window: "<b>Data window:</b> {n} working days from {a} to {b} (timetable valid from 5 Oct 2026; days before the change are not used). Skipped days: {x} (incomplete recordings or unusual days, e.g. a public holiday). The timetable, the set of segments, geometry and names come from the publication of {ref}; recordings from the whole window are matched to these segments. Data built {built}.",
      method: "<b>Method:</b> a segment is a pair of consecutive stops of one line and direction. Timetable: median of (arrival at the next stop minus departure from the previous), speed = length / median time. Realised: median segment time from differences of consecutive observations, only segments with at least 10 observations from 5 days. The realised time includes the dwell at the stop (not separated) while the timetable has zero dwell, so realised is slightly slower by construction. Band by the scheduled departure from the first stop.",
      cleaning: "<b>Timetable cleaning:</b> from the timetable of {ref}, {n} trips ({p}%) with headsigns “technical run”, “staff transport” and every run to or from the depot were removed; lines 6. and 61 to Zgierz are left out too (they are absent from the recordings, {x} trips). The segments only these trips ran on disappeared from the map (about 22% of km in all). The assumption that depot trips carry no passengers is not confirmed with the operator.",
      coverage: "<b>Coverage</b> (km of segments with scheduled trips in the band): realised meets the threshold on {v}% in the {b} band; 3-pair chains on {c}%.",
      limits: "<b>Limitations:</b> timetable in whole minutes (a short segment is coarse, hence the difference is computed on chains); realised is a typical speed from positions every ~60 s, not punctuality and not a rating of the operator; “P85” is the slower end of the segment-time distribution; arc height is a graphic (max 12 min/km). Some lines do not appear in the recordings (grey segment). The map does not prove fault of the operator. About 17–23% of the daily recording rows (stops without a measurement) do not enter the realised values.",
      avg: "<b>The average in the bar</b> is a speed weighted by segment length (each segment counts once), not by number of trips, so it differs from an average over journeys.",
      files: "<b>Data:</b> <a href=\"data/manifest.json\">manifest.json</a> (checksums of inputs and files, exclusions), method version {mv}.",
    },
    toastFallback: "This device struggles with 3D, so I switched to the 2D view. The 3D button brings the arcs back.",
    loadError: "Could not load the data.",
    loadErrorOld: "This browser is too old to unpack the data (no decompression support). Update it and try again.",
    miniShort: ["<10", "10–15", "15–25", ">25"], miniGrey: "no data", miniDiff: ["slower", "faster"],
    loadMsgs: ["Loading the map…", "Raising arcs over the streets…", "Computing segment speeds…", "Just a moment more…"],
    segmentsShort: "seg.",
    searchPlaceholder: "Search a stop (name or id)",
    searchAria: "Stop search",
    searchNone: "No matching stops",
    analysisBtnAria: "Analysis: summary, ranking, table",
    analysisClose: "Close analysis",
    tabs: { summary: "Summary", rank: "Slowest", table: "Table" },
    an: {
      scope: "Scope: {mode}, {line}, band {band}",
      profile: "Network profile in scope",
      stat: "{n} segments, {km} km, {l} lines",
      schedLbl: "Timetable", schedOkLbl: "Timetable on q=ok segments", realLbl: "Realised (q=ok)",
      meanMed: "mean {a} km/h, median {b} km/h",
      noData: "Too little data (no realised value): {p}% of km in scope.",
      noDataNone: "No segments in scope.",
      histSpeed: "Km of segments by speed", histDiff: "Km of segments by difference (km/h)", histRatio: "Km of segments by ratio",
      histGrey: "none", histKm: "km",
      bandsTitle: "Bands on a common cohort",
      bandsNote: "Segments with realised q=ok in all three bands at once: {n} seg., {km} km. Length-weighted speed; timetable compared on the same segments.",
      bandsEmpty: "Too few segments with data in all three bands.",
      rankReal: "Slowest places: realised", rankSched: "Slowest places: timetable", rankDiff: "Largest slowdown versus the timetable", rankRatio: "Lowest ratio to the timetable",
      rankNote: "One segment per line, at least 150 m long, without loops on the same stop (they also include the layover at the terminus). Realised only with q=ok (10 obs. from 5 days), timetable only with at least 2 trips, difference only on a 3-pair chain with q=ok.",
      rankEmpty: "No segments meet the conditions.",
      th: { line: "Line", seg: "Segment", len: "Len. m", sched: "Sched.", real: "Real.", diff: "Diff.", ratio: "Ratio", obs: "Obs." },
      tableNote: "Segments shown on the map in the current band and filters; click a header to sort, a row to see the segment.",
      page: "Page {a} of {b}", prev: "Previous", next: "Next", rows: "{n} segments",
      csv: "CSV", png: "PNG", link: "Link",
      csvAria: "Download CSV of the segments in scope", pngAria: "Download an image of the map view", linkAria: "Copy a link to the current view",
      copied: "View link copied.", copyFail: "Could not copy. Copy the address from the browser bar.",
      pngBusy: "Preparing the image…", pngFail: "Could not prepare the image.",
      none: "—",
    },
    stopT: { lines: "Lines", out: "Departing from here", inn: "Arriving here", none: "No segments in the current filters.", id: "Stop id" },
    csvHead: ["line", "mode", "direction", "from_stop", "to_stop", "from_id", "to_id", "length_m", "band", "v_timetable_kmh", "n_timetable", "v_real_p50_kmh", "v_real_p85_kmh", "n_real", "days_real", "quality", "n_chain", "days_chain", "v_timetable_chain_kmh", "v_real_chain_kmh", "quality_chain", "diff_kmh", "ratio", "route_end", "segment_id"],
    pngTitle: "Lodz transit speed", pngWindow: "Data window: {n} working days {a} to {b}", pngNorth: "N",
  },
};

function getLang() {
  try { return localStorage.getItem(LANG_STORAGE_KEY) === "en" ? "en" : "pl"; } catch (e) { return "pl"; }
}

// t("a.b") walks nested dicts; {placeholder} substitution
function t(key, vars) {
  let str = key.split(".").reduce((o, k) => (o && Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined), STRINGS[getLang()]);
  if (str === undefined) return key;
  if (vars && typeof str === "string") Object.keys(vars).forEach((k) => { str = str.split(`{${k}}`).join(vars[k]); });
  return str;
}

let onLangChange = null;
function setLangChangeHandler(fn) { onLangChange = fn; }

function applyStaticI18n() {
  document.title = t("title");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder)); });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAriaLabel)); });
}
function updateLangToggleButton() {
  const btn = document.getElementById("langToggleBtn");
  if (btn) btn.textContent = getLang() === "pl" ? "EN" : "PL";
}
function setLang(lang) {
  const next = lang === "en" ? "en" : "pl";
  try { localStorage.setItem(LANG_STORAGE_KEY, next); } catch (e) { /* private mode */ }
  document.documentElement.lang = next;
  applyStaticI18n();
  updateLangToggleButton();
  if (onLangChange) onLangChange();
}

document.addEventListener("DOMContentLoaded", () => {
  document.documentElement.lang = getLang();
  applyStaticI18n();
  updateLangToggleButton();
  const btn = document.getElementById("langToggleBtn");
  if (btn) btn.addEventListener("click", () => setLang(getLang() === "pl" ? "en" : "pl"));
});
