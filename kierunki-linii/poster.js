"use strict";
// Static graphics: poster.html?slide=01_okladka&format=4x5|9x16|og&lang=pl|en
// Every number comes from data/; render_posters.py waits for window.__posterReady.
(async () => {
  const q = new URLSearchParams(location.search);
  const slide = q.get("slide") || "01_okladka", fmt = q.get("format") || "4x5", L = q.get("lang") === "en" ? "en" : "pl";
  // safe area: 9:16 keeps the top 250 px and the bottom 340 px free of anything important
  const F = { "4x5": { w: 1080, h: 1350, top: 72, bottom: 56 }, "9x16": { w: 1080, h: 1920, top: 250, bottom: 340 },
    og: { w: 1200, h: 630, top: 48, bottom: 40 } }[fmt];
  const INK = "#1E1D26", PAPER = "#EFE8D8";
  const T = {
    pl: {
      kickTram: "Róża kierunków · tramwaje", kickBus: "Róża kierunków · autobusy",
      title: "W którą stronę jedzie tramwaj?",
      cover: "7 sieci: 6 miast i GZM. Rozkład na środę {date}.",
      gridH: "Siedem sieci, siedem kształtów", gridS: "Każdy odcinek sieci liczony raz. Wspólna skala.",
      gridNote: "Pole wycinka = udział długości sieci w danym kierunku. Kolory to linie; odcinek wspólny dzielony po równo.",
      rankH: "Która sieć jest najbardziej w kratę?", rankS: "Uporządkowanie kierunków: 0 = brak dominującego kierunku, 1 = idealna siatka.",
      rank0: "0 · brak dominującego kierunku", rank1: "1 · idealna siatka",
      shared: "Wspólne miejsce: kolejność zależy od ustawienia przedziałów kątowych.",
      lodzH2: "Łódź: dwie główne osie", lodzH1: "Łódź: najczęstsze kierunki",
      lodzS: "Najczęstsze kierunki: {a1}°–{b1}° i {a2}°–{b2}°. Uporządkowanie {phi}.",
      busH: "A autobusy?", busH0: "Uporządkowanie kierunków sieci autobusowych",
      busS: "{leader} ma {phi}, pozostałe sieci {min}–{max}.", busS0: "Wartości od {min} do {max}. Każdy odcinek sieci liczony raz.",
      methodH: "Jak to policzone",
      method: [
        "Trasy z rozkładów GTFS dzielimy na kawałki do 10 m i bierzemy te w granicach miasta.",
        "Kierunek liczymy w przedziałach co 10°. Tor liczy się w obu kierunkach, więc słupki naprzeciw siebie są równe.",
        "Pole wycinka odpowiada udziałowi długości. Każdy odcinek sieci liczony raz.",
        "Uporządkowanie wg G. Boeinga (2019). Wynik zależy od przycięcia do granic; miejsca wspólne, gdy kolejność zmienia się przy przesunięciu przedziałów.",
      ],
      methodUrl: "Interaktywna wersja z mapą: gisboost.github.io/mapy-analizy/kierunki-linii",
      linesH: "Łódź: róża 26 linii tramwajowych", linesS: "Każda linia w swoim kolorze, główny wariant trasy.",
      linesCap: "widok linii: {a} · w rankingu sieci: {b}",
      place: "{p}. miejsce", networks7: "7 sieci",
      foot: "Dane: rozkłady GTFS operatorów ({date}) przez easy-GTFS-RT · metoda wg G. Boeinga (2019)",
    },
    en: {
      kickTram: "Orientation rose · trams", kickBus: "Orientation rose · buses",
      title: "Which way does the tram run?",
      cover: "7 networks: 6 cities and the GZM metropolis. Timetable for Wednesday {date}.",
      gridH: "Seven networks, seven shapes", gridS: "Each stretch of network counted once. Common scale.",
      gridNote: "Wedge area = share of network length in that bearing. Colours are lines; a shared stretch is split equally.",
      rankH: "Which network is the most grid-like?", rankS: "Orientation order: 0 = no preferred direction, 1 = perfect grid.",
      rank0: "0 · no preferred direction", rank1: "1 · perfect grid",
      shared: "Shared place: the order depends on how the angle bins are set.",
      lodzH2: "Łódź: two main axes", lodzH1: "Łódź: most common bearings",
      lodzS: "Most common bearings: {a1}°–{b1}° and {a2}°–{b2}°. Orientation order {phi}.",
      busH: "And the buses?", busH0: "Orientation order of bus networks",
      busS: "{leader}: {phi}; the other networks: {min}–{max}.", busS0: "Values from {min} to {max}. Each stretch of network counted once.",
      methodH: "How it was measured",
      method: [
        "Routes from GTFS timetables are cut into pieces of up to 10 m; only pieces inside the city count.",
        "Bearings fall into 10° bins. A track runs both ways, so opposite bars are equal.",
        "Wedge area matches the share of length. Each stretch of network counted once.",
        "Orientation order after G. Boeing (2019). Clipping to the boundary matters; places are shared when the order changes with the bin offset.",
      ],
      methodUrl: "Interactive version with a map: gisboost.github.io/mapy-analizy/kierunki-linii",
      linesH: "Łódź: rose of 26 tram lines", linesS: "Each line in its own colour, main route variant.",
      linesCap: "lines view: {a} · network ranking: {b}",
      place: "place {p}", networks7: "7 networks",
      foot: "Data: operators’ GTFS timetables ({date}) via easy-GTFS-RT · method after G. Boeing (2019)",
    },
  }[L];
  const tr = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
  const num = (v, d = 2) => v.toLocaleString(L === "en" ? "en-GB" : "pl-PL", { minimumFractionDigits: d, maximumFractionDigits: d });
  const get = async (u) => (await fetch(u)).json();

  const IDX = await get("data/index.json");
  const date = L === "en" ? new Date(IDX.date).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })
    : IDX.date.split("-").reverse().join(".");
  const city = (id) => IDX.cities.find((c) => c.id === id);
  const name = (c) => (L === "en" ? c.name_en : c.name_pl);
  const placeOf = (rank, id) => { const t = rank.find((x) => x.cities.includes(id)); return t.places[0] === t.places[1] ? `${t.places[0]}` : `${t.places[0]}–${t.places[1]}`; };
  const tramNet = (c) => c.modes.tram.network.by_line.km.map((km, i) => ({ km, color: c.modes.tram.network.by_line.colors[i] }));
  const busNet = (c) => Rose.byDirection(c.modes.bus.network.share.slice(0, 18), Rose.DIR_LIGHT);
  const rose = (series, max, size, labels = true) => Rose.roseSVG(series, max, { size, labels, labelSize: 24, sep: PAPER, ink: INK });

  const board = document.getElementById("board");
  board.style.width = F.w + "px"; board.style.height = F.h + "px";
  document.body.style.width = F.w + "px";
  const foot = `<div class="foot" data-text><span>${tr(T.foot, { date })}</span><b>GISBoost</b></div>`;
  const head = (kick, h, sub, cls = "") => `<div class="rule"></div><div class="kick" data-text>${kick}</div><h1 class="${cls}" data-text>${h}</h1>` + (sub ? `<p class="sub" data-text>${sub}</p>` : "");
  const tall = fmt === "9x16";

  const lodz = city("lodz"), LT = lodz.modes.tram;
  const S = {};

  S["01_okladka"] = () => {
    const size = tall ? 640 : 500; // header ~370 px, phi row ~190 px, footer ~70 px
    return head(T.kickTram, T.title, tr(T.cover, { date })) +
      `<div class="body"><div class="center">${rose(tramNet(lodz), Math.max(...LT.network.share), size)}</div>
       <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:8px">
         <div class="cap" data-text>${name(lodz)} · ${T.networks7}</div>
         <div style="text-align:right"><div class="big-phi" data-text>${num(LT.network.order)}</div><div class="cap" data-text>${tr(T.place, { p: placeOf(IDX.ranking.tram, "lodz") })}</div></div>
       </div></div>` + foot;
  };

  S["02_siatka"] = () => {
    const order = IDX.ranking.tram.flatMap((x) => x.cities);
    const size = tall ? 250 : 196;
    const cells = order.map((id) => {
      const c = city(id);
      return `<div class="cell"><div class="pl" data-text>${placeOf(IDX.ranking.tram, id)}.</div>${rose(tramNet(c), IDX.scale.tram.network, size, false)}<div class="n" data-text>${name(c)}</div><div class="v" data-text>${num(c.modes.tram.network.order)}</div></div>`;
    }).join("");
    return head(T.kickTram, T.gridH, T.gridS, "m") +
      `<div class="body"><div class="cells">${cells}<div class="note" data-text>${T.gridNote}</div></div></div>` + foot;
  };

  S["03_ranking"] = () => {
    const rank = IDX.ranking.tram, mx = Math.max(...IDX.cities.map((c) => c.modes.tram.network.order));
    const rows = rank.flatMap((t) => t.cities.map((id) => {
      const c = city(id), v = c.modes.tram.network.order;
      return `<div class="row${t.places[0] === 1 ? " lead" : ""}"><span class="p" data-text>${placeOf(rank, id)}.</span><span data-text>${name(c)}</span><span class="bar" style="width:${(v / mx * 100).toFixed(1)}%"></span><span class="v" data-text>${num(v)}</span></div>`;
    })).join("");
    const shared = rank.some((t) => t.places[0] !== t.places[1]);
    return head(T.kickTram, T.rankH, T.rankS, "m") +
      `<div class="body"><div class="rank">${rows}</div><div class="scale"><span data-text>${T.rank0}</span><span data-text>${T.rank1}</span></div>
       ${shared ? `<p class="sub" style="font-size:26px" data-text>${T.shared}</p>` : ""}</div>` + foot;
  };

  S["04_lodz"] = async () => {
    const f = await get("data/lodz-tram.json");
    const [a1, a2] = LT.network.top_axes_deg;
    const gap = Math.abs(((a1 - a2) % 180 + 180) % 180 - 90); // two axes close to perpendicular = a grid
    const h = gap <= 20 ? T.lodzH2 : T.lodzH1;
    const sub = tr(T.lodzS, { a1, b1: a1 + 180, a2, b2: a2 + 180, phi: num(LT.network.order) });
    const box = tall ? 460 : 440;
    const roseSize = tall ? Math.min(F.w - 144, 560) : 460;
    return head(T.kickTram, h, sub, "m") +
      `<div class="body"><div class="${tall ? "" : "duo"}" style="${tall ? "display:flex;flex-direction:column;align-items:center;gap:24px" : ""}">
        <div class="center">${rose(tramNet(lodz), Math.max(...LT.network.share), roseSize)}</div>
        <div class="center">${mapSVG(f, box)}</div></div></div>` + foot;
  };

  S["05_autobusy"] = () => {
    const vals = IDX.cities.map((c) => [c, c.modes.bus.network.order]).sort((a, b) => b[1] - a[1]);
    const [lead, second] = vals;
    const rest = vals.slice(1).map((x) => x[1]);
    const stands = lead[1] >= 1.5 * second[1]; // the leader clearly stands out
    const sub = stands ? tr(T.busS, { leader: name(lead[0]), phi: num(lead[1]), min: num(Math.min(...rest)), max: num(Math.max(...rest)) })
      : tr(T.busS0, { min: num(vals[vals.length - 1][1]), max: num(lead[1]) });
    const cells = vals.map(([c, v], i) => `<div class="cell"><div class="pl" data-text>${i + 1}.</div>${rose(busNet(c), IDX.scale.bus.network, 196, false)}<div class="n" data-text>${name(c)}</div><div class="v" data-text>${num(v)}</div></div>`).join("");
    return head(T.kickBus, stands ? T.busH : T.busH0, sub, "m") +
      `<div class="body"><div class="cells">${cells}<div class="note" data-text>${T.gridS}</div></div></div>` + foot;
  };

  S["06_metoda"] = () => head(T.kickTram, T.methodH, "", "m") +
    `<div class="body"><div class="text" data-text>${T.method.map((p) => `<p>${p}</p>`).join("")}<p><b>${T.methodUrl}</b></p></div></div>` + foot;

  S["lodz_linie"] = async () => {
    const f = await get("data/lodz-tram.json");
    const series = f.lines.map((l) => ({ km: f.km.lines[l.id], color: l.color_light, id: l.id }));
    const legend = f.lines.map((l) => {
      const c = l.color_light, n = parseInt(c.slice(1), 16), lum = 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255);
      return `<span style="background:${c};color:${lum > 150 ? INK : "#fff"}" data-text>${l.id}</span>`;
    }).join("");
    return head(T.kickTram, T.linesH.replace("26", f.lines.length), T.linesS, "m") +
      `<div class="body"><div class="center">${rose(series, Math.max(...LT.lines.share), 600)}</div>
       <div class="legend" style="margin:14px 0 12px">${legend}</div>
       <div class="cap" style="text-align:center" data-text>${tr(T.linesCap, { a: num(LT.lines.order), b: num(LT.network.order) })}</div></div>` + foot;
  };

  S["og"] = () => `<div class="og" style="display:grid;grid-template-columns:1fr 520px;height:100%;gap:24px">
      <div style="display:flex;flex-direction:column;justify-content:center">${head(T.kickTram, T.title, tr(T.cover, { date }))}</div>
      <div class="center" style="align-items:center">${rose(tramNet(lodz), Math.max(...LT.network.share), 520, false)}</div></div>`;

  // network map from the data: segments and boundary, no tiles
  function mapSVG(f, size) {
    const pts = f.boundary.flat();
    const lat0 = pts.reduce((a, p) => a + p[1], 0) / pts.length, kx = Math.cos(lat0 * Math.PI / 180);
    const xs = pts.map((p) => p[0] * kx), ys = pts.map((p) => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const s = (size - 8) / Math.max(x1 - x0, y1 - y0);
    const W = (x1 - x0) * s + 8, H = (y1 - y0) * s + 8;
    const P = (lon, lat) => `${((lon * kx - x0) * s + 4).toFixed(1)},${((y1 - lat) * s + 4).toFixed(1)}`;
    let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W.toFixed(0)}" height="${H.toFixed(0)}" viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}">`;
    for (const ring of f.boundary) svg += `<path d="M${ring.map((p) => P(p[0], p[1])).join("L")}Z" fill="#E5DCC7" stroke="${INK}" stroke-width="2"/>`;
    for (const sg of f.segments) {
      const ll = Rose.decode(sg[3]);
      const pts = ll.map(([la, lo]) => P(lo, la)).join(" "), n = sg[0].length;
      // shared segment: stripes in the colours of all its lines
      sg[0].forEach((j, i) => {
        const dash = i ? ` stroke-dasharray="0 ${i * 8} 8 ${(n - 1 - i) * 8}" stroke-linecap="butt"` : ' stroke-linecap="round"';
        svg += `<polyline points="${pts}" fill="none" stroke="${f.lines[j].color_light}" stroke-width="2.6"${dash}/>`;
      });
    }
    return svg + "</svg>";
  }

  const html = await S[slide]();
  board.innerHTML = slide === "og" ? `<div class="safe" style="top:${F.top}px;bottom:${F.bottom}px;left:56px;right:56px">${html}</div>`
    : `<div class="safe" style="top:${F.top}px;bottom:${F.bottom}px">${html}</div>`;
  document.documentElement.lang = L;
  await document.fonts.ready;
  window.__poster = { w: F.w, h: F.h, top: F.top, bottom: F.bottom };
  window.__posterReady = true;
})();
