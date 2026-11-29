"use strict";

// MPK Lodz: scheduled and realised speed per segment (line x direction x pair of stops), arcs over MapLibre (deck.gl ArcLayer in 3D, a MapLibre
// line layer with a per-direction offset in 2D). Data: data/segments.geojson.gz, data/stops.geojson.gz, data/manifest.json
// (pipeline: easy-R5/tools/predkosc_rozklad_lodz). Decisions: ArcLayer + flat 2D fallback (B7), arc height from min/km (B8), grey = too little data (K15/K17).
(function () {
  const BANDS = ["morning", "day", "evening", "all"];
  const METRICS = ["real", "sched", "diff", "ratio"];
  const CENTER = [19.456, 51.759];
  const GREY = [142, 142, 147];
  // class edges and colours; lightness rises with speed so the map still reads in greyscale
  const SCALES = {
    speed: { edges: [10, 15, 25], colors: ["#7b1346", "#d64550", "#f2b84b", "#8be28b"] },
    diff: { edges: [-4, -1.5, 1.5, 4], colors: ["#8e1b3a", "#e0614a", "#e8e1c4", "#6fb0d8", "#1f5fa6"] },
    ratio: { edges: [0.7, 0.9, 1.1, 1.3], colors: ["#8e1b3a", "#e0614a", "#e8e1c4", "#6fb0d8", "#1f5fa6"] },
  };
  const params = new URLSearchParams(location.search);
  const $ = (id) => document.getElementById(id);
  const isPhone = () => matchMedia("(max-width: 700px)").matches;
  const canHover = () => matchMedia("(hover: hover)").matches;
  const isDark = () => document.documentElement.getAttribute("data-theme") !== "light";
  const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hex2rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const natural = (a, b) => String(a).localeCompare(String(b), "en", { numeric: true });
  const num = (v, d = 1) => (v == null ? "—" : Number(v).toLocaleString(getLang() === "en" ? "en-GB" : "pl-PL", { minimumFractionDigits: d, maximumFractionDigits: d }));
  const int = (v) => Number(v).toLocaleString(getLang() === "en" ? "en-GB" : "pl-PL");
  const signed = (v, d = 1) => (v == null ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), d));

  let manifest, rows = [], vis = [], map, overlay, loaded = false, tick = 0;
  const state = { metric: "real", band: "morning", mode: "all", line: "", three: true, sel: null };
  // small API for analysis.js (panels, search, exports); hooks are arrays of callbacks
  const PR = window.PR = { state, SCALES, BANDS, METRICS, hooks: { refresh: [], stops: [], select: [], detailClose: [], stopClick: [] },
    util: { $, esc, num, signed, natural, isPhone, canHover, reducedMotion, isDark }, stops: null };

  // ---------- data ----------
  async function loadGz(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(url + ": HTTP " + res.status);
    const u8 = new Uint8Array(await res.arrayBuffer());
    if (u8[0] === 0x1f && u8[1] === 0x8b && typeof DecompressionStream === "undefined") throw new Error("no-decompression");
    // a server may already have undone the gzip: only decompress when the magic bytes are there
    const text = u8[0] === 0x1f && u8[1] === 0x8b ? await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream("gzip"))).text() : new TextDecoder().decode(u8);
    return JSON.parse(text);
  }
  function prepare(features) {
    return features.map((f, i) => {
      const c = f.geometry.coordinates, p = f.properties;
      const lons = c.map((x) => x[0]), lats = c.map((x) => x[1]);
      let h = 0;
      for (let k = 0; k < p.route.length; k++) h = (h * 31 + p.route.charCodeAt(k)) % 7;
      const lat = c[0][1] * Math.PI / 180, chord = Math.hypot((c[c.length - 1][0] - c[0][0]) * Math.cos(lat) * 111320, (c[c.length - 1][1] - c[0][1]) * 110574);
      return { i, p, geom: f.geometry, src: c[0], tgt: c[c.length - 1], id: p.id, chord,
        bounds: [[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]],
        tilt: (p.dir === "1" ? -1 : 1) * (10 + h * 3),      // ArcLayer: opposite directions and different lines do not overlap exactly
        vis: false, val: null, grey: false, h: 0.08, col: [0, 0, 0, 0], hex: "#888" };
    });
  }

  // ---------- value, colour, height of one row for the current state ----------
  function evalRow(r) {
    const p = r.p, b = state.band, m = state.metric;
    r.vis = false; r.val = null; r.grey = false;
    if (state.mode !== "all" && p.mode !== state.mode) return;
    if (state.line && p.route !== state.line) return;
    const q = p["q_" + b], qc = p["qchain_" + b];
    if (q === "none") return;                          // no scheduled trip in this band: nothing runs here, nothing is drawn (K17)
    r.vis = true;
    if (m === "sched") { r.val = p["sched_kmh_" + b] ?? null; r.grey = r.val == null; }
    else if (m === "real") { if (q === "ok") r.val = p["real_kmh_p50_" + b]; else r.grey = true; }
    else if (qc === "ok") r.val = m === "diff" ? p["diff_kmh_" + b] : p["ratio_" + b];
    else r.grey = true;
    const vh = m === "sched" ? p["sched_kmh_" + b] : (q === "ok" ? p["real_kmh_p50_" + b] : null);   // B8: height from minutes per km
    r.h = arcRatio(vh, r.chord);
  }
  // B8: the arc peak (m) follows minutes per kilometre (capped at 12), whatever the segment length. ArcLayer's getHeight is a multiplier of the
  // chord length (peak ~ 0.5 * chord * getHeight), so the ratio is peak / (0.5 * chord), clamped so very long or very short chords stay readable.
  const PEAK_M_PER_MIN_KM = 14;
  function arcRatio(kmh, chord) {
    if (!(kmh > 0) || chord < 5) return 0.08;
    return Math.min(1.4, Math.max(0.08, PEAK_M_PER_MIN_KM * Math.min(12, 60 / kmh) / (0.5 * chord)));
  }
  function classOf(r) {
    if (r.grey || r.val == null) return -1;
    const s = SCALES[state.metric === "real" || state.metric === "sched" ? "speed" : state.metric];
    return s.edges.filter((e) => r.val >= e).length;
  }
  let dimOn = false;
  function colorRow(r) {
    const k = classOf(r), s = SCALES[state.metric === "real" || state.metric === "sched" ? "speed" : state.metric];
    r.hex = k < 0 ? "#8e8e93" : s.colors[k];
    const rgb = k < 0 ? GREY : hex2rgb(s.colors[k]);
    const dim = dimOn && state.sel !== r.i;
    r.col = [rgb[0], rgb[1], rgb[2], k < 0 ? (dim ? 30 : 95) : (dim ? 55 : 235)];
  }

  // ---------- refresh everything that depends on the state ----------
  function refresh() {
    if (!loaded) return;
    tick++;
    if (state.sel != null) { evalRow(rows[state.sel]); dimOn = rows[state.sel].vis; } else dimOn = false;
    for (const r of rows) { evalRow(r); if (r.vis) colorRow(r); }
    vis = rows.filter((r) => r.vis).sort((a, b) => (b.grey - a.grey) || (a.h - b.h));   // grey first, so colour is drawn on top
    if (state.three) overlay.setProps({ layers: deckLayers() });
    else set2d();
    renderLegend(); renderPill();
    if (state.sel != null) renderDetail(rows[state.sel]);
    PR.hooks.refresh.forEach((f) => f());
    writeHash();
  }
  function deckLayers() {
    return [new deck.ArcLayer({
      id: "arcs", data: vis, pickable: true, getSourcePosition: (r) => r.src, getTargetPosition: (r) => r.tgt,
      getSourceColor: (r) => r.col, getTargetColor: (r) => r.col, getHeight: (r) => r.h, getTilt: (r) => r.tilt,
      getWidth: (r) => (r.i === state.sel ? 5 : 2.5), widthUnits: "pixels", widthMinPixels: 1.5, numSegments: 24, greatCircle: false,
      updateTriggers: { getSourceColor: tick, getTargetColor: tick, getHeight: tick, getWidth: [state.sel] },
    })];
  }
  function set2d() {
    const features = vis.map((r) => ({ type: "Feature", geometry: r.geom,
      properties: { i: r.i, c: r.hex, z: r.grey ? 0 : 1, a: r.col[3] / 255 * (r.grey ? 2.2 : 1), w: r.i === state.sel ? 2.2 : 1, s: r.p.dir === "1" ? -1 : 1 } }));
    map.getSource("seg2d").setData({ type: "FeatureCollection", features });
  }

  // ---------- legend, pill, line list ----------
  function renderLegend() {
    const kind = state.metric === "real" || state.metric === "sched" ? "speed" : state.metric;
    const names = t(kind === "speed" ? "classSpeed" : kind === "diff" ? "classDiff" : "classRatio");
    $("legendTitle").textContent = t(kind === "speed" ? "legendSpeed" : kind === "diff" ? "legendDiff" : "legendRatio");
    const rowsHtml = SCALES[kind].colors.map((c, i) => `<div class="legend-row"><i style="background:${c}"></i>${esc(names[i])}</div>`);
    if (state.metric !== "sched") rowsHtml.push(`<div class="legend-row grey"><i></i>${esc(t("legendGrey"))}</div>`);
    $("legend").innerHTML = rowsHtml.join("");
    $("legendNote").textContent = t(kind === "speed" ? "noteSpeed" : "noteDiff");
    const sw = SCALES[kind].colors.map((c) => `<i style="background:${c}"></i>`).join("");
    const mini = kind === "speed"
      ? SCALES.speed.colors.map((c, i) => `<span><i style="background:${c}"></i>${esc(t("miniShort")[i])}</span>`).join("")
      : `<span>${esc(t("miniDiff")[0])}</span><span class="grad">${sw}</span><span>${esc(t("miniDiff")[1])}</span>`;
    $("miniLegend").innerHTML = mini + (state.metric !== "sched" ? `<span class="g"><i></i>${esc(t("miniGrey"))}</span>` : "");
  }
  function stat() {
    const v = vis.filter((r) => r.val != null);
    if (!v.length) return { text: t("pillNoData") };
    if (state.metric === "real" || state.metric === "sched") {
      const len = v.reduce((a, r) => a + r.p.metres, 0), time = v.reduce((a, r) => a + r.p.metres / r.val, 0);
      return { text: t("pillStatSpeed", { v: num(len / time), n: v.length.toLocaleString(getLang() === "en" ? "en-GB" : "pl-PL") }) };
    }
    const s = v.map((r) => r.val).sort((a, b) => a - b), mid = s.length >> 1, med = s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
    return { text: t("pillStatRatio", { v: state.metric === "diff" ? signed(med) + " km/h" : num(med, 2), n: v.length }) };
  }
  function renderPill() {
    $("pillMetric").textContent = t("metric." + state.metric);
    $("pillBand").textContent = t("band." + state.band);
    $("pillStat").textContent = stat().text;
  }
  function fillLines() {
    const lines = [...new Set(rows.filter((r) => state.mode === "all" || r.p.mode === state.mode).map((r) => r.p.route))].sort(natural);
    const sel = $("lineSel"), keep = lines.includes(state.line) ? state.line : "";
    state.line = keep;
    sel.innerHTML = `<option value="">${esc(t("lineAll"))}</option>` + lines.map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
    sel.value = keep;
  }

  // ---------- segmented controls ----------
  function renderSegs() {
    const seg = (id, items, cur, label, fn) => {
      const el = $(id); el.innerHTML = "";
      items.forEach((k) => { const b = document.createElement("button"); b.type = "button"; b.textContent = label(k); b.setAttribute("aria-pressed", String(k === cur)); b.onclick = () => fn(k); el.appendChild(b); });
    };
    seg("metricSeg", METRICS, state.metric, (k) => t("metric." + k), (k) => { state.metric = k; renderSegs(); refresh(); });
    seg("bandSeg", BANDS, state.band, (k) => t("band." + k), (k) => { state.band = k; renderSegs(); refresh(); renderMethod(); });
    seg("modeSeg", ["all", "tram", "bus"], state.mode, (k) => t("mode." + k), (k) => { state.mode = k; fillLines(); renderSegs(); refresh(); });
  }

  // ---------- detail of one segment ----------
  function metricText(r) {
    const b = state.band, p = r.p;
    if (r.val == null) return null;
    if (state.metric === "diff") return `${signed(r.val)}<small>km/h</small>`;
    if (state.metric === "ratio") return `${num(r.val, 2)}<small>×</small>`;
    return `${num(r.val)}<small>km/h</small>`;
  }
  function renderDetail(r) {
    if (!r) return;
    const p = r.p, b = state.band, d = (k, v) => t("detail." + k, v);
    const q = p["q_" + b], qc = p["qchain_" + b];
    evalRow(r);
    let bigHtml = metricText(r), why = "";
    if (bigHtml == null) {
      bigHtml = "—";
      if (state.metric === "sched") why = d("noSched");
      else if (state.metric === "real") why = q === "none" ? d("noRealNone") : q === "sched_only" ? d("noObs") : d("noReal");
      else why = chainWhy(p, b);
    }
    let pct = "";
    if ((state.metric === "real" || state.metric === "sched") && r.val != null) {
      const all = vis.filter((x) => x.val != null).map((x) => x.val);
      if (all.length > 20) pct = d("pct", { p: Math.round(100 * all.filter((v) => v > r.val).length / all.length) });
    }
    const rowsHtml = BANDS.map((k) => {
      const qq = p["q_" + k];
      return `<tr class="${k === b ? "cur" : ""}"><td>${esc(t("band." + k))}</td><td>${p["sched_n_" + k] ? num(p["sched_kmh_" + k]) : '<span class="grey">—</span>'}</td>
        <td>${qq === "ok" ? num(p["real_kmh_p50_" + k]) : '<span class="grey">—</span>'}</td><td>${p["real_n_" + k]} (${p["real_days_" + k]})</td></tr>`;
    }).join("");
    const chain = qc === "ok"
      ? `<p class="note"><b>${esc(d("chainTitle"))}:</b> ${esc(d("chainSched"))} ${num(p["chain_sched_kmh_" + b])}, ${esc(d("chainReal"))} ${num(p["chain_real_kmh_" + b])} km/h, ${esc(d("chainRatio"))} ${num(p["ratio_" + b], 2)} (${p["chain_n_" + b]} obs.)</p>`
      : `<p class="note"><b>${esc(d("chainTitle"))}:</b> ${esc(chainWhy(p, b))}</p>`;
    const hidden = r.vis ? "" : `<p class="note"><b>${esc(d(q === "none" ? "hiddenNone" : "hiddenFilter"))}</b></p>`;
    const p85 = q === "ok" ? `<p class="note">${esc(d("p85", { v: num(p["real_kmh_p85_" + b]) }))}</p>` : "";
    $("detailBody").innerHTML = `
      <p><span class="chip ${p.mode}">${esc(p.route)}</span><span class="chip">${esc(t("mode." + p.mode))}</span></p>
      <h2>${esc(p.from_name)} → ${esc(p.to_name)}</h2>
      <p class="sub">${esc(d("length", { m: p.metres }))} · ${esc(d("dir", { d: p.dir }))}</p>
      ${hidden}
      <div class="big">${bigHtml}</div>
      <p class="cap">${esc(d("cur", { m: t("metricLong." + state.metric), b: t("bandLong." + b) }))}${why ? "<br>" + esc(why) : ""}${pct ? "<br>" + esc(pct) : ""}</p>
      <table><thead><tr><th></th><th>${esc(d("sched"))}</th><th>${esc(d("real"))}</th><th>${esc(d("obs"))}</th></tr></thead><tbody>${rowsHtml}</tbody></table>
      ${chain}${p85}
      <ul>${t("detail.notes").map((n) => `<li>${esc(n)}</li>`).join("")}</ul>
      <details><summary>${esc(d("ids"))}</summary><p class="note">${esc(d("from"))}: ${esc(p.from)}<br>${esc(d("to"))}: ${esc(p.to)}<br>id: ${esc(p.id)}${p.variant ? "<br>variant: " + p.variant : ""}</p></details>`;
  }
  function chainWhy(p, b) {
    const q = p["q_" + b];
    if (p.end === "first") return t("detail.chainNone.first");
    if (p.end === "last") return t("detail.chainNone.last");
    if (q === "none") return t("detail.chainNone.nosched");
    return t(p["qchain_" + b] === "insufficient" ? "detail.chainNone.insufficient" : "detail.chainNone.none");
  }
  function select(r, noFit) {
    state.sel = r.i;
    PR.hooks.select.forEach((f) => f());
    $("detail").hidden = false; document.body.classList.add("detail-open");
    refresh();
    if (noFit) return;
    const pad = isPhone() ? { top: 90, left: 30, right: 30, bottom: Math.round(innerHeight * 0.55) } : { top: 80, left: document.body.classList.contains("panel-closed") ? 60 : 350, right: 370, bottom: 80 };
    map.fitBounds(r.bounds, { padding: pad, maxZoom: 16.2, duration: reducedMotion() ? 0 : 600 });
  }
  // closes the segment detail or the stop detail (analysis.js fills #detail for a stop)
  function closeDetail() {
    const had = state.sel != null || !$("detail").hidden;
    if (!had) return;
    state.sel = null; $("detail").hidden = true; document.body.classList.remove("detail-open");
    PR.hooks.detailClose.forEach((f) => f());
    refresh();
  }

  // ---------- tooltip ----------
  function showTip(r, x, y) {
    if (!r || !canHover()) return hideTip();
    const tip = $("tip");
    tip.innerHTML = `<b>${esc(r.p.route)}</b> ${esc(t("tipSeg", { a: r.p.from_name, b: r.p.to_name }))}<br>${esc(t("metric." + state.metric))}: <b>${r.val == null ? esc(t("tipNoData")) : state.metric === "diff" ? signed(r.val) + " km/h" : state.metric === "ratio" ? num(r.val, 2) + "×" : num(r.val) + " km/h"}</b>`;
    tip.style.left = x + "px"; tip.style.top = y + "px"; tip.hidden = false;
  }
  function hideTip() { $("tip").hidden = true; }

  // ---------- map ----------
  function basemapTheme() {
    if (!map || !map.getLayer("osm")) return;
    const dark = isDark(), set = (k, v) => map.setPaintProperty("osm", k, v);
    set("raster-brightness-min", dark ? 0.86 : 0); set("raster-brightness-max", dark ? 0.04 : 1);
    set("raster-hue-rotate", dark ? 180 : 0); set("raster-saturation", dark ? -0.7 : 0); set("raster-contrast", dark ? -0.1 : 0);
    if (map.getLayer("stops")) { map.setPaintProperty("stops", "circle-color", dark ? "#e5e5ea" : "#3a3a3c"); map.setPaintProperty("stops", "circle-stroke-color", dark ? "#1c1c1e" : "#fff"); }
  }
  function setThree(on, quiet) {
    state.three = on;
    const btn = $("btn3d"); btn.setAttribute("aria-pressed", String(on)); btn.textContent = on ? "3D" : "2D";
    if (map.getLayer("seg2d")) map.setLayoutProperty("seg2d", "visibility", on ? "none" : "visible");
    if (!on) overlay.setProps({ layers: [] });
    map.easeTo({ pitch: on ? 55 : 0, bearing: on ? -20 : 0, duration: quiet || reducedMotion() ? 0 : 700 });
    refresh();
  }
  function toast(msg) { const el = $("toast"); el.textContent = msg; el.hidden = false; setTimeout(() => { el.hidden = true; }, 7000); }

  // 3D is the start view; if frames are slow during the intro move, fall back to 2D (K5). A hidden tab gives no verdict.
  async function introAndMeasure() {
    if (params.get("two") === "1" || reducedMotion()) return setThree(false, true);
    if (!state.three) return;
    const dts = []; let prev = performance.now(), run = true;
    const loop = (n) => { if (!run) return; dts.push(n - prev); prev = n; requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
    map.easeTo({ pitch: 55, bearing: -20, duration: 1600 });
    await new Promise((res) => map.once("moveend", res));
    run = false;
    if (params.get("three") === "1" || document.hidden) return;
    const d = dts.slice(3).sort((a, b) => a - b);
    if (d.length > 5 && (d[d.length >> 1] > 40 || d[Math.floor(d.length * 0.9)] > 90)) { setThree(false); toast(t("toastFallback")); }
  }

  function initMap() {
    map = new maplibregl.Map({
      container: "map", center: CENTER, zoom: 11.3, pitch: 40, bearing: 0, maxPitch: 70, minZoom: 9, attributionControl: false, canvasContextAttributes: { antialias: false },
      style: { version: 8, sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, maxzoom: 19 } }, layers: [{ id: "osm", type: "raster", source: "osm" }] },
    });
    overlay = new deck.MapboxOverlay({
      interleaved: false, layers: [], pickingRadius: 8,
      onClick: (info) => { if (info.object) select(info.object); },
      onHover: (info) => (info.object ? showTip(info.object, info.x, info.y) : hideTip()),
    });
    map.addControl(overlay);
    $("zoomIn").onclick = () => map.zoomIn(); $("zoomOut").onclick = () => map.zoomOut();
    $("btn3d").onclick = () => setThree(!state.three);
    return new Promise((res) => map.once("load", res));
  }
  function add2dLayers() {
    map.addSource("seg2d", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
    const zoomed = (a, b) => ["interpolate", ["linear"], ["zoom"], 11, a, 16, b];
    map.addLayer({ id: "seg2d", type: "line", source: "seg2d", layout: { visibility: "none", "line-cap": "round", "line-join": "round", "line-sort-key": ["get", "z"] },
      paint: { "line-color": ["get", "c"], "line-opacity": ["min", 1, ["get", "a"]],
        "line-width": ["interpolate", ["linear"], ["zoom"], 11, ["*", ["get", "w"], 1.3], 16, ["*", ["get", "w"], 4.5]],
        "line-offset": ["interpolate", ["linear"], ["zoom"], 11, ["*", ["get", "s"], 0.9], 16, ["*", ["get", "s"], 3.2]] } });
    map.on("click", (e) => {
      if (state.three) return;
      const f = map.queryRenderedFeatures([[e.point.x - 8, e.point.y - 8], [e.point.x + 8, e.point.y + 8]], { layers: ["seg2d"] })[0];
      if (f) select(rows[f.properties.i]);
    });
    map.on("mousemove", (e) => {
      if (state.three) return;
      const f = map.queryRenderedFeatures([[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]], { layers: ["seg2d"] })[0];
      map.getCanvas().style.cursor = f ? "pointer" : "";
      f ? showTip(rows[f.properties.i], e.point.x, e.point.y) : hideTip();
    });
    map.getCanvas().addEventListener("mouseleave", hideTip);
  }
  function addStops(geo) {
    PR.stops = geo; map.addSource("stops", { type: "geojson", data: geo });
    map.addLayer({ id: "stops", type: "circle", source: "stops", minzoom: 14, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 14, 2, 17, 4.5], "circle-color": "#e5e5ea", "circle-stroke-width": 1, "circle-stroke-color": "#1c1c1e", "circle-opacity": 0.9 } });
    basemapTheme();
    map.on("click", "stops", (e) => { if (e.features[0]) PR.hooks.stopClick.forEach((f) => f(e.features[0].properties.id)); });
    map.on("mouseenter", "stops", () => { map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", "stops", () => { map.getCanvas().style.cursor = ""; });
    PR.hooks.stops.forEach((f) => f(geo));
  }

  // ---------- view state in the URL hash (validated before use) ----------
  let hashTimer = 0;
  function writeHash() {
    if (!loaded) return;
    const c = map.getCenter();
    const q = new URLSearchParams({ m: state.metric, b: state.band, k: state.mode, t: state.three ? "3d" : "2d",
      c: [c.lng.toFixed(4), c.lat.toFixed(4), map.getZoom().toFixed(2), map.getBearing().toFixed(0), map.getPitch().toFixed(0)].join(",") });
    if (state.line) q.set("l", state.line);
    if (state.sel != null) q.set("s", rows[state.sel].id);
    try { history.replaceState(null, "", "#" + q.toString()); } catch (e) { /* sandboxed */ }
  }
  const writeHashSoon = () => { clearTimeout(hashTimer); hashTimer = setTimeout(writeHash, 350); };
  function readHash() {
    const q = new URLSearchParams(location.hash.slice(1)), out = {};
    if (METRICS.includes(q.get("m"))) out.m = q.get("m");
    if (BANDS.includes(q.get("b"))) out.b = q.get("b");
    if (["all", "tram", "bus"].includes(q.get("k"))) out.k = q.get("k");
    if (["3d", "2d"].includes(q.get("t"))) out.t = q.get("t");
    if (q.get("l") && q.get("l").length <= 6) out.l = q.get("l");
    if (/^[0-9a-f]{16}$/.test(q.get("s") || "")) out.s = q.get("s");
    const c = (q.get("c") || "").split(",").map(Number);
    if (c.length === 5 && c.every(Number.isFinite) && c[0] > 18.5 && c[0] < 20.5 && c[1] > 51 && c[1] < 52.6 && c[2] >= 8 && c[2] <= 19 && Math.abs(c[3]) <= 180 && c[4] >= 0 && c[4] <= 70) out.c = c;
    return out;
  }

  // ---------- method block ----------
  function renderMethod() {
    if (!manifest) return;
    const m = manifest, w = m.window, fmt = (s) => new Date(s + "T12:00:00").toLocaleDateString(getLang() === "en" ? "en-GB" : "pl-PL", { day: "numeric", month: "short", year: "numeric" });
    const cov = m.coverage[state.band];
    const skipped = (m.window.excluded_dates || []).map((s) => fmt(s).replace(/ \d{4}$/, "")).join(", ");
    const x = (k, v) => t("method." + k, v);
    $("methodBody").innerHTML = [
      x("source"), x("window", { n: w.day_count, a: fmt(w.start), b: fmt(w.end), x: skipped, ref: fmt(m.reference.date), built: fmt(m.built_at.slice(0, 10)) }), x("method"),
      x("cleaning", { ref: fmt(m.reference.date), n: int(m.exclusions.static_reference_day.non_public_trip), p: num(100 * m.exclusions.static_reference_day.non_public_trip / m.exclusions.static_reference_day.active_trips, 1) }),
      x("coverage", { v: num(cov.km_q_ok_of_served * 100, 0), b: t("band." + state.band), c: num(cov.km_qchain_ok_of_served * 100, 0) }), x("limits"), x("avg"), x("files", { mv: m.method_version }),
    ].map((h) => `<p>${h}</p>`).join("");
  }

  // ---------- UI plumbing ----------
  function bindUi() {
    $("lineSel").onchange = (e) => { state.line = e.target.value; refresh(); };
    $("detailClose").onclick = closeDetail;
    PR.select = select; PR.closeDetail = closeDetail; PR.refresh = refresh; PR.writeHash = writeHash;
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !(e.target.id === "stopQ" && !$("stopList").hidden)) closeDetail(); });
    $("themeToggleBtn").addEventListener("click", () => {
      const next = isDark() ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("mapyAnalizyTheme", next); } catch (e) { /* private mode */ }
      basemapTheme();
    });
    const setPanel = (closed) => { document.body.classList.toggle("panel-closed", closed); $("panelToggle").setAttribute("aria-expanded", String(!closed)); };
    $("panelHide").onclick = () => setPanel(true); $("panelToggle").onclick = () => setPanel(false);
    const setSheet = (o) => { document.body.classList.toggle("sheet-open", o); $("grab").setAttribute("aria-expanded", String(o)); };
    let gy = null; const grab = $("grab");
    grab.addEventListener("pointerdown", (e) => { gy = e.clientY; try { grab.setPointerCapture(e.pointerId); } catch (err) { /* synthetic */ } });
    grab.addEventListener("pointerup", (e) => {
      const dy = gy == null ? 0 : e.clientY - gy; gy = null;
      setSheet(Math.abs(dy) < 8 ? !document.body.classList.contains("sheet-open") : dy < 0);
    });
    grab.addEventListener("pointercancel", () => { gy = null; });
    setLangChangeHandler(() => { renderSegs(); fillLines(); refresh(); renderMethod(); });
  }
  function progress(p, msgIndex) {
    $("loadBar").style.width = p + "%"; $("loadPct").textContent = p + "%";
    if (msgIndex != null) $("loadMsg").textContent = t("loadMsgs")[msgIndex];
  }

  async function main() {
    bindUi(); renderSegs(); progress(5, 0);
    try {
      await initMap(); add2dLayers(); basemapTheme(); progress(25, 1);
      const [seg, man] = await Promise.all([loadGz("data/segments.geojson.gz"), fetch("data/manifest.json").then((r) => r.json())]);
      progress(70, 2);
      manifest = man; rows = prepare(seg.features); loaded = true;
      Object.assign(PR, { rows: () => rows, vis: () => vis, manifest: () => manifest, map: () => map, overlay: () => overlay });
      const init = readHash();
      if (init.m) state.metric = init.m;
      if (init.b) state.band = init.b;
      if (init.k) state.mode = init.k;
      fillLines();
      if (init.l && rows.some((r) => r.p.route === init.l && (state.mode === "all" || r.p.mode === state.mode))) { state.line = init.l; $("lineSel").value = init.l; }
      if (init.t === "2d") { state.three = false; $("btn3d").setAttribute("aria-pressed", "false"); $("btn3d").textContent = "2D"; map.setLayoutProperty("seg2d", "visibility", "visible"); }
      if (init.c) map.jumpTo({ center: [init.c[0], init.c[1]], zoom: init.c[2], bearing: init.c[3], pitch: init.c[4] });
      renderSegs(); renderMethod(); progress(90, 3);
      refresh();
      const fromLink = Boolean(init.c);
      const linked = init.s && rows.find((r) => r.id === init.s);
      if (linked) select(linked, fromLink);
      map.on("moveend", writeHashSoon);
      await new Promise((res) => (map.loaded() ? requestAnimationFrame(res) : map.once("idle", res)));
      progress(100); $("mapLoading").classList.add("hidden");
      if (!fromLink) introAndMeasure();
      loadGz("data/stops.geojson.gz").then(addStops).catch(() => { /* the map works without stops */ });
    } catch (e) {
      console.error(e);
      $("loadMsg").textContent = t(e && e.message === "no-decompression" ? "loadErrorOld" : "loadError");
    }
  }
  document.addEventListener("DOMContentLoaded", main);
})();
