"use strict";
// Orientation roses page: state <-> URL, rose (rose.js), map (Leaflet), line filter, hours, PNG export.
(() => {
  const MODES = ["tram", "bus"], WS = ["lines", "network", "trips"];
  const KEY = { lines: "lines", network: "network_split", trips: "trips" };
  const SMALL = 20;             // fewer trips in an hour = small sample
  const PLAY_MS = 700;
  const ZERO = () => new Array(18).fill(0);
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  let IDX = null;
  const files = {};
  const S = { city: "lodz", mode: "tram", w: "lines", lines: new Set(), h: null, pin: -1, hover: -1 };
  let map = null, segLayers = [], grid = null, playTimer = null, lastSeries = null, lastView = null;

  const isDark = () => (document.documentElement.getAttribute("data-theme") ||
    (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const lineColor = (l, dark = isDark()) => (dark ? l.color_dark : l.color_light);
  const textOn = (hex) => {
    const n = parseInt(hex.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150 ? "#1E1D26" : "#FFFFFF";
  };
  const cityName = (c) => (lang() === "en" ? c.name_en : c.name_pl);
  const fmtDate = (d) => (lang() === "en"
    ? new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })
    : d.split("-").reverse().join("."));

  // ---------- URL ----------
  function readURL() {
    const q = new URLSearchParams(location.search);
    const ids = IDX.cities.map((c) => c.id);
    S.city = ids.includes(q.get("city")) ? q.get("city") : "lodz";
    S.mode = MODES.includes(q.get("mode")) ? q.get("mode") : "tram";
    S.w = WS.includes(q.get("w")) ? q.get("w") : "lines";
    const h = q.get("h");
    S.h = h !== null && /^\d{1,2}$/.test(h) && +h < 24 ? +h : null;
    if (S.h !== null) S.w = "trips";
    S.lines = new Set((q.get("lines") || "").split(",").filter(Boolean));
  }
  function writeURL() {
    const q = new URLSearchParams();
    q.set("city", S.city); q.set("mode", S.mode); q.set("w", S.w);
    if (S.lines.size) q.set("lines", [...S.lines].join(","));
    if (S.h !== null) q.set("h", S.h);
    q.set("lang", lang());
    history.replaceState(null, "", "?" + q.toString().replace(/%2C/g, ","));
  }

  // ---------- data ----------
  async function getJSON(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.json();
  }
  async function loadCity(id, mode) {
    const k = `${id}-${mode}`;
    if (!files[k]) {
      const d = await getJSON(`data/${k}.json`);
      d.index = Object.fromEntries(d.lines.map((l, i) => [l.id, i]));
      // hour scale: fixed for the city and mode, from hours that are not small samples
      let mx = 0;
      for (const v of Object.values(d.hours)) {
        if (Rose.sum(Object.values(v.trips_by_line)) < SMALL) continue;
        mx = Math.max(mx, ...Rose.share36(Rose.total18(Object.values(v.km).map((km) => ({ km })))));
      }
      d.hourScale = mx;
      files[k] = d;
    }
    return files[k];
  }
  const cur = () => files[`${S.city}-${S.mode}`];

  // ---------- view model ----------
  function view() {
    const d = cur(), dark = isDark(), ink = css("--ink");
    const sel = d.lines.filter((l) => S.lines.has(l.id));
    const filtered = sel.length > 0;
    let src = d.km[KEY[S.w]], hour = null;
    if (S.h !== null) { hour = d.hours[String(S.h)] || null; src = hour ? hour.km : {}; }
    const kmOf = (id) => src[id] || ZERO();
    let series;
    if (filtered && S.w === "network" && S.h === null) {
      const by = Rose.networkFiltered(d.segments, new Set(sel.map((l) => d.index[l.id])));
      series = sel.map((l) => ({ id: l.id, color: lineColor(l, dark), km: by[d.index[l.id]] || ZERO() }));
    } else if (filtered) {
      series = sel.map((l) => ({ id: l.id, color: lineColor(l, dark), km: kmOf(l.id) }));
    } else if (S.mode === "bus") {
      series = Rose.byDirection(Rose.total18(d.lines.map((l) => ({ km: kmOf(l.id) }))), dark ? Rose.DIR_DARK : Rose.DIR_LIGHT);
    } else {
      series = d.lines.map((l) => ({ id: l.id, color: lineColor(l, dark), km: kmOf(l.id) }));
    }
    const tot = Rose.total18(series), share = Rose.share36(tot);
    let max, scaleNote;
    if (filtered) { max = Math.max(...share); scaleNote = "scaleFitted"; }
    else if (S.h !== null) { max = d.hourScale; scaleNote = "scaleHours"; }
    else { max = IDX.scale[S.mode][S.w]; scaleNote = "scaleCommon"; }
    const trips = hour ? Rose.sum(Object.entries(hour.trips_by_line).filter(([id]) => !filtered || S.lines.has(id)).map(([, n]) => n)) : null;
    const empty = Rose.sum(tot) === 0;
    return { d, series, share, max: max || 1, scaleNote, filtered, sel, trips, km: Rose.sum(tot), empty,
      phi: empty ? null : Rose.order(share) };
  }

  // ---------- rose ----------
  const SIZE = 620, PAD = 22, R = SIZE / 2 - PAD, C = SIZE / 2;
  function drawRose(v) {
    const box = $("rosebox"), ink = css("--ink"), sep = css("--white");
    const pct = (x) => num(x * 100, 1);
    let s = `<svg viewBox="0 0 ${SIZE} ${SIZE}" xmlns="http://www.w3.org/2000/svg" aria-hidden="false">` + Rose.gridSVG(C, C, R, ink);
    const secs = Rose.sectors(v.series, v.max);
    for (let b = 0; b < 18; b++) {
      const a = b * 10, label = t("binAria", { a, b: a + 180, v: pct(v.share[b] * 2) });
      s += `<g class="bin" data-bin="${b}" tabindex="0" role="button" aria-label="${esc(label)}">`;
      for (const b36 of [b, b + 18]) s += `<path class="hit" d="${Rose.wedgePath(C, C, R, 0, 1, b36, 0)}"/>`;
      for (const q of secs) if (q.bin === b && (q.r1 - q.r0) * R > 0.05)
        s += `<path d="${Rose.wedgePath(C, C, R, q.r0, q.r1, q.b36)}" fill="${v.series[q.i].color}" stroke="${sep}" stroke-width="${v.series.length > 1 ? 0.5 : 0}" data-i="${q.i}" data-v="${q.v}"/>`;
      s += "</g>";
    }
    for (const [txt, a] of [["N", 0], ["E", 90], ["S", 180], ["W", 270]]) {
      const x = C + (R + 12) * Math.sin(a * Math.PI / 180), y = C - (R + 12) * Math.cos(a * Math.PI / 180);
      s += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-family="Archivo Narrow,sans-serif" font-weight="700" font-size="13" fill="${ink}" fill-opacity=".7" text-anchor="middle" dominant-baseline="central" aria-hidden="true">${txt}</text>`;
    }
    box.innerHTML = s + "</svg>" + (v.empty ? `<div class="empty">${esc(t("hourEmpty"))}</div>` : "");
    applyHighlight();
  }

  function active() { return S.pin >= 0 ? S.pin : S.hover; }
  function applyHighlight() {
    const a = active(), box = $("rosebox");
    box.classList.toggle("hl", a >= 0);
    box.querySelectorAll(".bin").forEach((g) => g.classList.toggle("on", +g.dataset.bin === a));
    $("pin").innerHTML = S.pin >= 0 ? t("pinned", { a: S.pin * 10, b: S.pin * 10 + 180 }) : esc(t("hint"));
    styleMap();
  }
  function setHover(b) { if (b !== S.hover) { S.hover = b; applyHighlight(); } }
  function togglePin(b) { S.pin = S.pin === b ? -1 : b; applyHighlight(); }

  function bindRose() {
    const box = $("rosebox");
    box.addEventListener("pointerover", (e) => { const g = e.target.closest(".bin"); if (g && e.pointerType === "mouse") setHover(+g.dataset.bin); });
    box.addEventListener("pointerleave", () => { setHover(-1); hideTip(); });
    box.addEventListener("click", (e) => { const g = e.target.closest(".bin"); if (g) togglePin(+g.dataset.bin); });
    box.addEventListener("keydown", (e) => {
      const g = e.target.closest(".bin");
      if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); togglePin(+g.dataset.bin); }
    });
    box.addEventListener("focusin", (e) => { const g = e.target.closest(".bin"); if (g) setHover(+g.dataset.bin); });
    box.addEventListener("focusout", () => setHover(-1));
    // a click anywhere outside the rose bins and the map clears the pinned direction
    document.addEventListener("click", (e) => {
      if ((S.pin < 0 && S.hover < 0) || e.target.closest(".bin, #map")) return;
      if (document.activeElement && document.activeElement.closest(".bin")) document.activeElement.blur();
      S.pin = -1; S.hover = -1; applyHighlight();
    });
    box.addEventListener("pointermove", (e) => {
      const p = e.target.closest("path[data-i]");
      if (!p || !lastView) return hideTip();
      const s = lastView.series[+p.dataset.i], b = +p.closest(".bin").dataset.bin;
      const name = s.id === null ? t("modeBus") : s.id;
      showTip(e.clientX, e.clientY, `<b>${esc(name)}</b><br>${t("tipShare", { v: num(+p.dataset.v * 200, 1) })}<br>${t("tipDir", { a: b * 10, b: b * 10 + 180 })}`);
    });
  }

  function showTip(x, y, html) {
    const tip = $("tip");
    tip.innerHTML = html; tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.min(x + 14, innerWidth - w - 8) + "px";
    tip.style.top = Math.min(y + 14, innerHeight - h - 8) + "px";
  }
  function hideTip() { $("tip").hidden = true; }

  // ---------- map ----------
  function initMap() {
    map = L.map("map", { preferCanvas: true, zoomSnap: 0.25 });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, className: "tiles",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    map.on("mousemove", (e) => onMapPoint(e, false));
    map.on("mouseout", () => { setHover(-1); hideTip(); });
    map.on("click", (e) => onMapPoint(e, true));
  }

  function dropSegments() {
    segLayers.forEach((l) => { l.remove(); (l._over || []).forEach((o) => o.remove()); });
    segLayers = []; grid = null;
  }
  function buildSegments() {
    const d = cur();
    dropSegments();
    const renderer = L.canvas({ padding: 0.3 });
    const bounds = L.latLngBounds([]);
    grid = new Map();
    const CELL = 0.004;
    segLayers = d.segments.map((s, n) => {
      const ll = Rose.decode(s[3]);
      for (let i = 0; i < ll.length; i++) {
        bounds.extend(ll[i]);
        const [a, b] = ll[i], [c2, d2] = ll[i + 1] || ll[i];
        const steps = Math.max(1, Math.ceil(Math.max(Math.abs(c2 - a), Math.abs(d2 - b)) / CELL));
        for (let k = 0; k <= steps; k++) {
          const key = `${Math.floor((a + (c2 - a) * k / steps) / CELL)},${Math.floor((b + (d2 - b) * k / steps) / CELL)}`;
          const arr = grid.get(key); if (!arr) grid.set(key, [n]); else if (arr[arr.length - 1] !== n) arr.push(n);
        }
      }
      const pl = L.polyline(ll, { renderer, interactive: false, weight: 2.5, lineCap: "butt" });
      pl._seg = s; pl._ll = ll; pl._over = [];
      return pl.addTo(map);
    });
    grid.CELL = CELL;
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [12, 12] });
    styleMap();
  }

  // colours of the lines drawn on a segment; [] = outside the filter
  function segColors(s, d, dark) {
    if (S.lines.size) return s[0].filter((j) => S.lines.has(d.lines[j].id)).map((j) => lineColor(d.lines[j], dark));
    if (S.mode === "bus") return [(dark ? Rose.DIR_DARK : Rose.DIR_LIGHT)[Rose.dirBand(s[1])]];
    return s[0].map((j) => lineColor(d.lines[j], dark));
  }
  const DASH = 7;  // px per line stripe on shared segments
  function styleMap() {
    if (!map || !cur()) return;
    const d = cur(), dim = css("--ink-4"), dark = isDark(), a = active();
    for (const pl of segLayers) {
      const s = pl._seg, cols = segColors(s, d, dark), n = cols.length;
      const inFilter = n > 0, onBin = a < 0 || s[1] === a;
      const opacity = !inFilter ? 0.25 : onBin ? 1 : 0.3, weight = a >= 0 && onBin && inFilter ? 4 : 2.5;
      pl.setStyle({ color: cols[0] || dim, opacity, weight });
      // shared segment: line i>0 draws its stripe in slot i of a repeating pattern over the base colour
      for (let i = 1; i < n; i++) {
        if (!pl._over[i - 1]) pl._over[i - 1] = L.polyline(pl._ll, { renderer: pl.options.renderer, interactive: false, lineCap: "butt" }).addTo(map);
        pl._over[i - 1].setStyle({ color: cols[i], opacity, weight, dashArray: `0 ${i * DASH} ${DASH} ${(n - 1 - i) * DASH}` });
      }
      for (let i = Math.max(0, n - 1); i < pl._over.length; i++) pl._over[i].setStyle({ opacity: 0 });
    }
  }

  function nearestSegment(latlng) {
    if (!grid) return null;
    const p = map.latLngToContainerPoint(latlng), CELL = grid.CELL;
    const ci = Math.floor(latlng.lat / CELL), cj = Math.floor(latlng.lng / CELL);
    let best = null, bestD = 9;
    for (let i = ci - 1; i <= ci + 1; i++) for (let j = cj - 1; j <= cj + 1; j++) {
      for (const n of grid.get(`${i},${j}`) || []) {
        const ll = segLayers[n]._ll;
        for (let k = 0; k + 1 < ll.length; k++) {
          const a = map.latLngToContainerPoint(ll[k]), b = map.latLngToContainerPoint(ll[k + 1]);
          const dd = L.LineUtil.pointToSegmentDistance(p, a, b);
          if (dd < bestD) { bestD = dd; best = n; }
        }
      }
    }
    return best;
  }
  let raf = 0;
  function onMapPoint(e, click) {
    if (raf && !click) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      const n = nearestSegment(e.latlng);
      if (n === null) { if (click) { S.pin = -1; applyHighlight(); } setHover(-1); hideTip(); return; }
      const s = segLayers[n]._seg, d = cur();
      if (click) togglePin(s[1]); else setHover(s[1]);
      const names = s[0].map((j) => d.lines[j].id);
      const shown = names.slice(0, 14).join(", ") + (names.length > 14 ? " …" : "");
      const ev = e.originalEvent;
      showTip(ev.clientX, ev.clientY, `${t("tipDir", { a: s[1] * 10, b: s[1] * 10 + 180 })}<br>${esc(t("tipLines", { lines: shown }))}`);
    });
  }

  // ---------- controls ----------
  function seg(el, items, current, onPick) {
    el.innerHTML = items.map(([k, label]) => `<button type="button" role="radio" aria-checked="${k === current}" data-k="${k}">${esc(label)}</button>`).join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (b) onPick(b.dataset.k); };
  }

  function drawStrip() {
    const order = IDX.ranking[S.mode].flatMap((x) => x.cities), ink = css("--ink"), sep = css("--white");
    $("strip").innerHTML = order.map((id) => {
      const c = IDX.cities.find((x) => x.id === id), m = c.modes[S.mode].network;
      const series = m.by_line ? m.by_line.km.map((km, i) => ({ km, color: m.by_line.colors[i] }))
        : Rose.byDirection(m.share.slice(0, 18), isDark() ? Rose.DIR_DARK : Rose.DIR_LIGHT);
      const svg = Rose.roseSVG(series, IDX.scale[S.mode].network, { size: 140, grid: false, sep, sepWidth: 0.3 });
      return `<button type="button" class="mini" data-city="${id}" aria-pressed="${id === S.city}" aria-label="${esc(t("cityOrderAria", { city: cityName(c), v: num(m.order) }))}">${svg}<b>${esc(cityName(c))}</b><span>${num(m.order)}</span></button>`;
    }).join("");
  }

  function drawLegend(v) {
    const d = cur(), q = $("lineSearch").value.trim().toLowerCase(), dark = isDark();
    const pct = {};
    const tot = Rose.sum(Rose.total18(v.series));
    v.series.forEach((s) => { if (s.id !== null) pct[s.id] = tot ? Rose.sum(s.km) / tot : 0; });
    let list = d.lines;
    if (q) list = list.filter((l) => l.id.toLowerCase().startsWith(q) || l.id.toLowerCase().includes(q));
    let more = 0;
    if (S.mode === "bus") {
      const chosen = d.lines.filter((l) => S.lines.has(l.id));
      const rest = list.filter((l) => !S.lines.has(l.id));
      more = Math.max(0, rest.length - 40);
      list = chosen.concat(q ? rest.slice(0, 40) : []);
      if (!q) more = rest.length;
    }
    $("legend").classList.toggle("filtering", S.lines.size > 0);
    $("legend").innerHTML = list.map((l) => {
      const c = lineColor(l, dark), share = pct[l.id] !== undefined ? ` · ${num(pct[l.id] * 100, 1)}%` : "";
      return `<button type="button" class="chip" data-line="${esc(l.id)}" aria-pressed="${S.lines.has(l.id)}" title="${esc(l.id + share)}" style="background:${c};color:${textOn(c)}">${esc(l.id)}</button>`;
    }).join("") + (more ? `<span class="muted small" style="align-self:center">${esc(t("moreLines", { n: more }))}</span>` : "");
    $("linesInfo").textContent = S.mode === "bus" ? t("busLinesNote", { n: d.lines.length }) : (S.lines.size ? t("linesSelected", { n: S.lines.size }) : "");
  }

  function drawRanking() {
    const rank = IDX.ranking[S.mode], mx = Math.max(...IDX.cities.map((c) => c.modes[S.mode].network.order));
    $("ranking").innerHTML = rank.map((tier) => tier.cities.map((id) => {
      const c = IDX.cities.find((x) => x.id === id), v = c.modes[S.mode].network.order;
      const pl = tier.places[0] === tier.places[1] ? tier.places[0] : `${tier.places[0]}–${tier.places[1]}`;
      return `<div class="row${id === S.city ? " on" : ""}"><span class="pl">${pl}</span><span>${esc(cityName(c))}</span><span class="bar" style="width:${(v / mx * 100).toFixed(1)}%"></span><span>${num(v)}</span></div>`;
    }).join("")).join("");
  }

  const placeOf = (id) => {
    const tier = IDX.ranking[S.mode].find((x) => x.cities.includes(id));
    return tier.places[0] === tier.places[1] ? `${tier.places[0]}` : `${tier.places[0]}–${tier.places[1]}`;
  };

  function drawPhi(v) {
    const m = IDX.cities.find((c) => c.id === S.city).modes[S.mode];
    const viewKey = v.filtered ? "viewFiltered" : { lines: "viewLines", network: "viewNetwork", trips: "viewTrips" }[S.w];
    $("phiLabel").textContent = t("phiLabel", { view: t(viewKey) });
    $("phi").textContent = v.phi === null ? "–" : num(v.phi);
    const isRankView = S.w === "network" && !v.filtered && S.h === null;
    $("phiSub").innerHTML = t(isRankView ? "phiPlace" : "phiRank", { v: num(m.network.order), place: placeOf(S.city) });
    $("scaleNote").textContent = t(v.scaleNote);
  }

  function drawHour(v) {
    const pos = S.h === null ? 24 : Rose.HOURS.indexOf(S.h);
    $("hour").value = pos;
    $("hourName").textContent = S.h === null ? t("allDay") : `${S.h}:00`;
    $("tickAll").textContent = t("allDay");
    if (S.h === null) { $("hourInfo").textContent = t("hourHint"); return; }
    if (v.empty) { $("hourInfo").textContent = t("hourEmpty"); return; }
    $("hourInfo").innerHTML = esc(t("hourStats", { h: S.h, trips: v.trips.toLocaleString(lang() === "en" ? "en-GB" : "pl-PL"), km: num(v.km, 0) })) +
      (v.trips < SMALL ? `<span class="tag">${esc(t("smallSample"))}</span>` : "");
  }

  function drawTable(v) {
    const pct = (x) => num(x * 100, 1) + "%";
    $("shareTable").innerHTML = `<caption>${esc(t("tableCaption"))}</caption><tr><th>${esc(t("tableDir"))}</th><th>${esc(t("tableShare"))}</th></tr>` +
      Array.from({ length: 18 }, (_, b) => `<tr><td>${b * 10}°–${b * 10 + 180}°</td><td>${pct(v.share[b] * 2)}</td></tr>`).join("");
  }

  function drawStatic() {
    const mode = S.mode === "tram" ? t("modeTramLower") : t("modeBusLower");
    $("kicker").textContent = t("kicker", { mode });
    $("lead").textContent = t("lead", { date: fmtDate(IDX.date) });
    seg($("modeSeg"), [["tram", t("modeTram")], ["bus", t("modeBus")]], S.mode, (k) => setMode(k));
    seg($("wSeg"), [["lines", t("wLines")], ["network", t("wNetwork")], ["trips", t("wTrips")]], S.w, (k) => setWeighting(k));
    $("wDesc").textContent = t({ lines: "wLinesDesc", network: "wNetworkDesc", trips: "wTripsDesc" }[S.w]);
    $("lineSearch").placeholder = t("linesSearch");
    $("lineSearch").setAttribute("aria-label", t("linesSearch"));
    $("playBtn").setAttribute("aria-label", playTimer ? t("pause") : t("play"));
    const noShape = IDX.cities.flatMap((c) => Object.entries(c.modes).filter(([, m]) => m.trips_without_shape)
      .map(([mm, m]) => `${cityName(c)} (${mm === "tram" ? t("modeTramLower") : t("modeBusLower")}): ${m.trips_without_shape}`));
    $("method").innerHTML = t("methodHtml", { date: fmtDate(IDX.date), noShape: noShape.length ? esc(noShape.join(", ")) : t("noShapeNone") });
    $("sources").innerHTML = SOURCES[lang()];
    $("footerData").textContent = t("footerData", { date: fmtDate(IDX.date) });
    drawDownloads();
  }

  function drawDownloads() {
    const L_ = lang(), files4 = ["4x5_01_okladka", "4x5_02_siatka", "4x5_03_ranking", "4x5_04_lodz", "4x5_05_autobusy", "4x5_06_metoda", "4x5_lodz_linie"];
    $("downloads").innerHTML = files4.map((f) => `<a href="grafiki/${L_}/${f}.png" download><img src="grafiki/${L_}/${f}.png" alt="${f}" loading="lazy" width="150" height="188">${f}.png</a>`).join("") +
      `<a href="grafiki/${L_}/karuzela_${L_}.pdf" download>karuzela_${L_}.pdf</a>`;
  }

  // ---------- render ----------
  function render() {
    if (!cur()) return;
    const v = view();
    lastView = v; lastSeries = v.series;
    drawStatic();
    drawStrip();
    drawRose(v);
    drawPhi(v);
    drawHour(v);
    drawLegend(v);
    drawRanking();
    drawTable(v);
    writeURL();
  }

  async function show(rebuildMap) {
    stopPlay();
    $("status").textContent = t("loading");
    try {
      await loadCity(S.city, S.mode);
    } catch (e) {
      $("status").innerHTML = `${esc(t("errorLoad"))} <button type="button" class="btn" id="retryBtn">${esc(t("retry"))}</button>`;
      $("retryBtn").onclick = () => show(true);
      return;
    }
    $("status").textContent = "";
    const d = cur();
    S.lines = new Set([...S.lines].filter((id) => id in d.index));
    // old segments index the previous file's lines; drop them before render() styles the map
    if (rebuildMap) dropSegments();
    render();
    if (rebuildMap) buildSegments();
  }

  function setCity(id) { if (id === S.city) return; S.city = id; S.lines.clear(); S.pin = -1; show(true); }
  function setMode(m) { if (m === S.mode) return; S.mode = m; S.lines.clear(); S.pin = -1; S.h = null; $("msg").hidden = true; show(true); }
  function setWeighting(w) {
    S.w = w;
    if (w !== "trips") { S.h = null; stopPlay(); }
    $("msg").hidden = true;
    render();
  }
  function setHour(h) {
    S.h = h;
    if (h !== null && S.w !== "trips") { S.w = "trips"; $("msg").textContent = t("hourSwitched"); $("msg").hidden = false; }
    render();
  }

  function toggleLine(id) { if (S.lines.has(id)) S.lines.delete(id); else S.lines.add(id); render(); styleMap(); }

  function stopPlay() {
    if (playTimer) { clearInterval(playTimer); playTimer = null; }
    $("playBtn").textContent = "▶";
    $("playBtn").setAttribute("aria-label", t("play"));
  }
  function startPlay() {
    let pos = S.h === null ? 0 : (Rose.HOURS.indexOf(S.h) + 1) % 24;
    setHour(Rose.HOURS[pos]);
    playTimer = setInterval(() => { pos = (pos + 1) % 24; setHour(Rose.HOURS[pos]); }, PLAY_MS);
    $("playBtn").textContent = "❚❚";
    $("playBtn").setAttribute("aria-label", t("pause"));
  }

  // ---------- PNG export (1080x1350, light theme, current language) ----------
  async function exportPNG() {
    await document.fonts.load('700 40px "Hanken Grotesk"');
    await document.fonts.load('400 20px "Hanken Grotesk"');
    await document.fonts.load('700 20px "Archivo Narrow"');
    await document.fonts.ready;
    const d = cur(), v = view();
    const series = v.series.map((s, i) => {
      if (s.id === null) return { ...s, color: Rose.DIR_LIGHT[i] };
      return { ...s, color: d.lines[d.index[s.id]].color_light };
    });
    const W = 1080, H = 1350, cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    const g = cv.getContext("2d");
    g.fillStyle = "#EFE8D8"; g.fillRect(0, 0, W, H);
    g.fillStyle = "#1E1D26"; g.fillRect(64, 64, W - 128, 8);
    const city = IDX.cities.find((c) => c.id === S.city);
    g.fillStyle = "#D2382F"; g.font = '700 26px "Archivo Narrow"';
    g.fillText(t("kicker", { mode: S.mode === "tram" ? t("modeTramLower") : t("modeBusLower") }).toUpperCase(), 64, 116);
    g.fillStyle = "#1E1D26"; g.font = '700 64px "Hanken Grotesk"';
    g.fillText(t("pngTitle"), 64, 190);
    const wName = { lines: t("wLines"), network: t("wNetwork"), trips: t("wTrips") }[S.w];
    const parts = [cityName(city), S.mode === "tram" ? t("modeTram") : t("modeBus"), wName];
    if (S.h !== null) parts.push(t("hourShort", { h: S.h }));
    if (v.filtered) parts.push(v.sel.map((l) => l.id).slice(0, 8).join(", ") + (v.sel.length > 8 ? " …" : ""));
    g.font = '400 30px "Hanken Grotesk"'; g.fillStyle = "#34333F";
    g.fillText(parts.join(" · "), 64, 240);
    Rose.drawCanvas(g, W / 2, 600, 310, series, v.max, { ink: "#1E1D26", sep: "#EFE8D8" });
    g.fillStyle = "#1E1D26"; g.font = '700 22px "Archivo Narrow"';
    for (const [txt, a] of [["N", 0], ["E", 90], ["S", 180], ["W", 270]])
      g.fillText(txt, W / 2 + 330 * Math.sin(a * Math.PI / 180) - 6, 600 - 330 * Math.cos(a * Math.PI / 180) + 8);
    g.font = '700 26px "Archivo Narrow"'; g.fillStyle = "#5F5C68";
    g.fillText(t("phiLabel", { view: t(v.filtered ? "viewFiltered" : { lines: "viewLines", network: "viewNetwork", trips: "viewTrips" }[S.w]) }).toUpperCase(), 64, 975);
    g.font = '700 120px "Hanken Grotesk"'; g.fillStyle = "#D2382F";
    g.fillText(v.phi === null ? "–" : num(v.phi), 58, 1100);
    // legend: up to 30 lines, otherwise the count
    const named = series.filter((s) => s.id !== null);
    let x = 380, y = 1000;
    g.font = '700 22px "Hanken Grotesk"';
    if (named.length && named.length <= 30) {
      for (const s of named) {
        const w = Math.max(44, g.measureText(s.id).width + 16);
        if (x + w > W - 64) { x = 380; y += 48; }
        g.fillStyle = s.color; g.fillRect(x, y, w, 40);
        g.fillStyle = textOn(s.color); g.fillText(s.id, x + (w - g.measureText(s.id).width) / 2, y + 28);
        x += w + 6;
      }
    } else {
      g.fillStyle = "#1E1D26";
      g.fillText(t("busLinesNote", { n: named.length || d.lines.length }).split(".")[0] + ".", 380, 1030);
    }
    g.fillStyle = "#1E1D26"; g.fillRect(64, H - 112, W - 128, 2);
    g.font = '400 22px "Hanken Grotesk"'; g.fillStyle = "#5F5C68";
    g.fillText(t("pngFooter", { date: fmtDate(IDX.date) }), 64, H - 70);
    const name = `kierunki_${S.city}_${S.mode}_${S.w}${S.h !== null ? "_h" + String(S.h).padStart(2, "0") : ""}` +
      `${v.filtered ? "_" + v.sel.map((l) => l.id).join("-") : ""}_${lang()}.png`;
    const a = document.createElement("a");
    a.download = name.replace(/[^\w.-]/g, "");
    a.href = cv.toDataURL("image/png");
    document.body.appendChild(a); a.click(); a.remove();
    return { name: a.download, width: cv.width, height: cv.height };
  }
  // handles for the G4 browser test
  window.__exportPNG = exportPNG;
  window.__kl = { S, segs: () => segLayers, map: () => map };

  // ---------- sources (publishers from feed_info / attributions.txt; licence terms in README) ----------
  const FEEDS = "ZDiT Łódź · ZTM Warszawa (GTFS: Mikołaj Kuranowski, mkuran.pl) · ZTP Kraków · ZTM Poznań · ZTM w Gdańsku · ZDiTM Szczecin · ZTM GZM";
  const SOURCES = {
    pl: `<p>Rozkłady: statyczne GTFS operatorów, zarchiwizowane bez zmian w <a href="https://github.com/GISBoost/easy-GTFS-RT">easy-GTFS-RT</a>. Wydawcy: ${FEEDS}. Warunki korzystania należą do operatorów; szczegóły w <a href="https://github.com/GISBoost/mapy-analizy/tree/main/kierunki-linii#dane-i-licencje">README</a>.</p>` +
      `<p>Granice: obrys siatki heksagonów z analizy izochron, przybliżenie granic miast. Podkład mapy: © OpenStreetMap contributors. Fonty Hanken Grotesk i Archivo Narrow: SIL OFL 1.1.</p>`,
    en: `<p>Timetables: the operators’ static GTFS, archived unchanged in <a href="https://github.com/GISBoost/easy-GTFS-RT">easy-GTFS-RT</a>. Publishers: ${FEEDS}. Terms of use belong to the operators; details in the <a href="https://github.com/GISBoost/mapy-analizy/tree/main/kierunki-linii#dane-i-licencje">README</a>.</p>` +
      `<p>Boundaries: outline of the hexagon grid from the isochrone analysis, an approximation of city borders. Basemap: © OpenStreetMap contributors. Fonts Hanken Grotesk and Archivo Narrow: SIL OFL 1.1.</p>`,
  };

  // ---------- boot ----------
  async function boot() {
    applyStaticI18n();
    try { IDX = await getJSON("data/index.json"); }
    catch (e) {
      $("status").innerHTML = `${esc(t("errorLoad"))} <button type="button" class="btn" id="retryBtn">${esc(t("retry"))}</button>`;
      $("retryBtn").onclick = () => location.reload();
      return;
    }
    readURL();
    initMap();
    bindRose();
    $("strip").addEventListener("click", (e) => { const b = e.target.closest(".mini"); if (b) setCity(b.dataset.city); });
    $("legend").addEventListener("click", (e) => { const b = e.target.closest(".chip"); if (b) toggleLine(b.dataset.line); });
    $("lineSearch").addEventListener("input", () => lastView && drawLegend(lastView));
    $("clearLines").addEventListener("click", () => { S.lines.clear(); $("lineSearch").value = ""; render(); styleMap(); });
    $("hour").addEventListener("input", (e) => { const p = +e.target.value; setHour(p === 24 ? null : Rose.HOURS[p]); });
    $("hour").addEventListener("pointerdown", stopPlay);
    $("hour").addEventListener("keydown", stopPlay);
    $("playBtn").addEventListener("click", () => (playTimer ? stopPlay() : startPlay()));
    $("pngBtn").addEventListener("click", exportPNG);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && S.pin >= 0) { S.pin = -1; applyHighlight(); } });
    $("themeToggleBtn").addEventListener("click", () => {
      const next = isDark() ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("mapyAnalizyTheme", next); } catch (e) { /* private mode */ }
      render(); styleMap();
    });
    $("langToggleBtn").addEventListener("click", () => setLang(lang() === "pl" ? "en" : "pl"));
    setLangChangeHandler(() => render());
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { render(); styleMap(); });
    await show(true);
  }
  boot();
})();
