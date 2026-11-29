"use strict";

// M5: analysis drawer (summary with histogram and band comparison, ranking, table), stop search + stop detail, exports (CSV, PNG, link).
// Works on the PR API that app.js exposes: state, rows(), vis() (segments drawn for the current band and filters), select(), hooks.
(function () {
  const PR = window.PR;
  const { $, esc, num, signed, natural, isPhone, reducedMotion } = PR.util;
  const A = { open: false, tab: "summary", sortCol: null, sortDir: 1, page: 0, stopIdx: [], stopSel: null, listItems: [], listPos: -1 };
  const PAGE = 20;
  const loc = () => (getLang() === "en" ? "en-GB" : "pl-PL");
  const int = (v) => Number(v).toLocaleString(loc());
  const kind = () => (PR.state.metric === "real" || PR.state.metric === "sched" ? "speed" : PR.state.metric);
  const wmean = (rs, f) => { const len = rs.reduce((a, r) => a + r.p.metres, 0), tm = rs.reduce((a, r) => a + r.p.metres / f(r), 0); return tm ? len / tm : null; };
  const median = (a) => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const valText = (v) => (v == null ? "—" : PR.state.metric === "diff" ? signed(v) + " km/h" : PR.state.metric === "ratio" ? num(v, 2) + "×" : num(v) + " km/h");
  const scoped = () => PR.rows().filter((r) => (PR.state.mode === "all" || r.p.mode === PR.state.mode) && (!PR.state.line || r.p.route === PR.state.line));
  const toast = (msg) => { const el = $("toast"); el.textContent = msg; el.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => { el.hidden = true; }, 4500); };
  const chip = (r) => `<span class="chip ${r.p.mode}">${esc(r.p.route)}</span>`;

  // ---------- summary ----------
  const BINS = {
    speed: [0, 5, 10, 15, 20, 25, 30, 40, Infinity],
    diff: [-Infinity, -8, -4, -1.5, 0, 1.5, 4, 8, Infinity],
    ratio: [0, 0.5, 0.7, 0.9, 1, 1.1, 1.3, 1.5, Infinity],
  };
  const binLabel = (lo, hi, k) => {
    const f = (v) => (k === "ratio" ? num(v, 1) : num(v, Number.isInteger(v) ? 0 : 1)).replace("-", "−");
    if (lo === -Infinity) return "<" + f(hi);
    if (hi === Infinity) return f(lo) + "+";
    return f(lo) + (k === "diff" ? "…" : "–") + f(hi);
  };
  function histogram() {
    const k = kind(), bins = BINS[k], km = new Array(bins.length - 1).fill(0);
    let grey = 0;
    for (const r of PR.vis()) {
      const len = r.p.metres / 1000;
      if (r.val == null) { grey += len; continue; }
      for (let i = 0; i < km.length; i++) if (r.val >= bins[i] && r.val < bins[i + 1]) { km[i] += len; break; }
    }
    const cols = km.length + (PR.state.metric === "sched" ? 0 : 1), max = Math.max(1, ...km, grey), W = 340, bw = W / cols, sc = PR.SCALES[k];
    let g = "";
    const bar = (i, v, label, fill) => {
      const h = Math.round(70 * v / max), x = i * bw;
      g += `<rect x="${(x + 3).toFixed(1)}" y="${80 - h}" width="${(bw - 6).toFixed(1)}" height="${h}" rx="2" fill="${fill}"></rect>` +
           `<text class="val" x="${(x + bw / 2).toFixed(1)}" y="${76 - h}" text-anchor="middle">${v >= 10 ? Math.round(v) : v.toFixed(1)}</text>` +
           `<text x="${(x + bw / 2).toFixed(1)}" y="94" text-anchor="middle">${esc(label)}</text>`;
    };
    km.forEach((v, i) => {
      const lo = bins[i], hi = bins[i + 1], rep = lo === -Infinity ? hi - 1 : hi === Infinity ? lo + 1 : (lo + hi) / 2;
      bar(i, v, binLabel(lo, hi, k), sc.colors[sc.edges.filter((e) => rep >= e).length]);
    });
    if (PR.state.metric !== "sched") bar(km.length, grey, t("an.histGrey"), "#8e8e93");
    const title = t(k === "speed" ? "an.histSpeed" : k === "diff" ? "an.histDiff" : "an.histRatio");
    return `<h3>${esc(title)} (${esc(t("an.histKm"))})</h3><svg class="chart" viewBox="0 0 ${W} 100" role="img" aria-label="${esc(title)}">${g}</svg>`;
  }
  function bandsCompare() {
    const bands = ["morning", "day", "evening"], coh = scoped().filter((r) => bands.every((b) => r.p["q_" + b] === "ok" && r.p["sched_kmh_" + b] != null));
    let html = `<h3>${esc(t("an.bandsTitle"))}</h3>`;
    if (coh.length < 20) return html + `<p class="note">${esc(t("an.bandsEmpty"))}</p>`;
    const data = bands.map((b) => ({ b, s: wmean(coh, (r) => r.p["sched_kmh_" + b]), r: wmean(coh, (r) => r.p["real_kmh_p50_" + b]) }));
    const max = Math.ceil(Math.max(...data.flatMap((d) => [d.s, d.r])) / 5) * 5, W = 340, gw = W / 3;
    let g = "";
    data.forEach((d, i) => {
      [[d.s, "var(--ink-2)", 0], [d.r, "var(--accent)", 1]].forEach(([v, fill, j]) => {
        const h = Math.round(70 * v / max), x = i * gw + 14 + j * (gw - 28) / 2;
        g += `<rect x="${x.toFixed(1)}" y="${80 - h}" width="${((gw - 28) / 2 - 4).toFixed(1)}" height="${h}" rx="2" fill="${fill}" opacity="${j ? 1 : 0.55}"></rect>` +
             `<text class="val" x="${(x + ((gw - 28) / 2 - 4) / 2).toFixed(1)}" y="${76 - h}" text-anchor="middle">${num(v)}</text>`;
      });
      g += `<text x="${(i * gw + gw / 2).toFixed(1)}" y="94" text-anchor="middle">${esc(t("band." + d.b))}</text>`;
    });
    const km = coh.reduce((a, r) => a + r.p.metres, 0) / 1000;
    return html + `<svg class="chart" viewBox="0 0 ${W} 100" role="img" aria-label="${esc(t("an.bandsTitle"))}">${g}</svg>
      <p class="note"><span style="color:var(--ink-2)">▮</span> ${esc(t("an.schedLbl"))} &nbsp; <span style="color:var(--accent)">▮</span> ${esc(t("an.realLbl"))}</p>
      <p class="note">${esc(t("an.bandsNote", { n: int(coh.length), km: int(Math.round(km)) }))}</p>`;
  }
  function summary() {
    const st = PR.state, b = st.band, vis = PR.vis();
    const scope = t("an.scope", { mode: t("mode." + st.mode).toLowerCase(), line: st.line ? t("line").toLowerCase() + " " + st.line : t("lineAll").toLowerCase(), band: t("band." + b) });
    if (!vis.length) return `<p class="scope">${esc(scope)}</p><p class="note">${esc(t("an.noDataNone"))}</p>`;
    const km = vis.reduce((a, r) => a + r.p.metres, 0) / 1000, lines = new Set(vis.map((r) => r.p.route)).size;
    const S = vis.filter((r) => r.p["sched_kmh_" + b] != null), R = vis.filter((r) => r.p["q_" + b] === "ok");
    const line = (lbl, rs, f) => `<div class="kv"><span>${esc(lbl)}</span><b>${rs.length ? esc(t("an.meanMed", { a: num(wmean(rs, f)), b: num(median(rs.map(f))) })) : "—"}</b></div>`;
    const noData = vis.filter((r) => r.p["q_" + b] !== "ok").reduce((a, r) => a + r.p.metres, 0) / 1000;
    return `<p class="scope">${esc(scope)}</p>
      <h3>${esc(t("an.profile"))}</h3>
      <div class="kv"><span>${esc(t("an.stat", { n: int(vis.length), km: int(Math.round(km)), l: lines }))}</span></div>
      ${line(t("an.schedLbl"), S, (r) => r.p["sched_kmh_" + b])}${line(t("an.schedOkLbl"), R.filter((r) => r.p["sched_kmh_" + b] != null), (r) => r.p["sched_kmh_" + b])}${line(t("an.realLbl"), R, (r) => r.p["real_kmh_p50_" + b])}
      <p class="note">${esc(t("an.noData", { p: num(100 * noData / km, 0) }))}</p>
      ${histogram()}${bandsCompare()}`;
  }

  // ---------- ranking ----------
  function ranking() {
    const st = PR.state, b = st.band, m = st.metric;
    const ok = (r) => r.p.metres >= 150 && r.p.from_name !== r.p.to_name && (m === "real" ? r.p["q_" + b] === "ok" : m === "sched" ? r.p["sched_n_" + b] >= 2 && r.val != null : r.val != null);
    const best = new Map();
    for (const r of PR.vis()) if (ok(r) && (!best.has(r.p.route) || r.val < best.get(r.p.route).val)) best.set(r.p.route, r);
    const top = [...best.values()].sort((x, y) => x.val - y.val).slice(0, 5);
    const title = t(m === "real" ? "an.rankReal" : m === "sched" ? "an.rankSched" : m === "diff" ? "an.rankDiff" : "an.rankRatio");
    const li = top.map((r) => `<li><button type="button" class="rbtn" data-i="${r.i}">${chip(r)}<span class="nm">${esc(r.p.from_name)} → ${esc(r.p.to_name)}<br><small>${esc(num(r.p.metres, 0))} m</small></span><span class="vv">${esc(valText(r.val))}</span></button></li>`).join("");
    return `<h3>${esc(title)}</h3>${top.length ? `<ul class="rank">${li}</ul>` : `<p class="note">${esc(t("an.rankEmpty"))}</p>`}<p class="note">${esc(t("an.rankNote"))}</p>`;
  }

  // ---------- table ----------
  const COLS = {
    line: (r) => r.p.route, seg: (r) => r.p.from_name + " " + r.p.to_name, len: (r) => r.p.metres,
    sched: (r) => r.p["sched_kmh_" + PR.state.band] ?? null, real: (r) => (r.p["q_" + PR.state.band] === "ok" ? r.p["real_kmh_p50_" + PR.state.band] : null),
    diff: (r) => (r.p["qchain_" + PR.state.band] === "ok" ? r.p["diff_kmh_" + PR.state.band] : null), obs: (r) => r.p["real_n_" + PR.state.band],
  };
  const defaultCol = () => (PR.state.metric === "sched" ? "sched" : PR.state.metric === "real" ? "real" : "diff");
  function table() {
    const col = A.sortCol || defaultCol(), f = COLS[col], dir = A.sortDir;
    const data = PR.vis().slice().sort((x, y) => {
      const a = f(x), b = f(y);
      if (a == null && b == null) return 0;
      if (a == null) return 1;
      if (b == null) return -1;
      return (typeof a === "string" ? natural(a, b) : a - b) * dir;
    });
    const pages = Math.max(1, Math.ceil(data.length / PAGE));
    A.page = Math.min(A.page, pages - 1);
    const rows = data.slice(A.page * PAGE, A.page * PAGE + PAGE);
    const th = (c) => `<th scope="col" aria-sort="${c === col ? (dir > 0 ? "ascending" : "descending") : "none"}"><button type="button" data-col="${c}">${esc(t("an.th." + c))}</button></th>`;
    const tr = rows.map((r) => `<tr data-r="${r.i}"><td><button type="button" class="rowbtn" data-i="${r.i}" title="${esc(r.p.from_name + " → " + r.p.to_name)}">${chip(r)}</button></td><td class="nm" title="${esc(r.p.from_name + " → " + r.p.to_name)}">${esc(r.p.from_name)} → ${esc(r.p.to_name)}</td>
      <td>${int(r.p.metres)}</td><td>${num(COLS.sched(r))}</td><td>${num(COLS.real(r))}</td><td>${signed(COLS.diff(r))}</td><td>${int(COLS.obs(r))}</td></tr>`).join("");
    return `<p class="note">${esc(t("an.tableNote"))}</p>
      <table class="tbl"><colgroup><col style="width:44px"><col><col style="width:38px"><col style="width:42px"><col style="width:42px"><col style="width:42px"><col style="width:40px"></colgroup><thead><tr>${["line", "seg", "len", "sched", "real", "diff", "obs"].map(th).join("")}</tr></thead><tbody>${tr}</tbody></table>
      <div class="pager"><button type="button" data-pg="-1" ${A.page === 0 ? "disabled" : ""}>${esc(t("an.prev"))}</button>
        <span>${esc(t("an.page", { a: A.page + 1, b: pages }))} · ${esc(t("an.rows", { n: int(data.length) }))}</span>
        <button type="button" data-pg="1" ${A.page >= pages - 1 ? "disabled" : ""}>${esc(t("an.next"))}</button></div>`;
  }

  // ---------- drawer ----------
  const focusKey = () => {
    const e = document.activeElement;
    if (!e || !$("analysis").contains(e)) return null;
    return e.dataset.col ? "col:" + e.dataset.col : e.dataset.pg ? "pg:" + e.dataset.pg : e.dataset.i ? "i:" + e.dataset.i : e.dataset.tab ? "tab:" + e.dataset.tab : null;
  };
  const restoreFocus = (key) => {
    if (!key) return;
    const [kind, v] = key.split(":"), q = kind === "col" ? `[data-col="${v}"]` : kind === "pg" ? `[data-pg="${v}"]:not([disabled])` : kind === "i" ? `[data-i="${v}"]` : `[data-tab="${v}"]`;
    const el = $("analysis").querySelector(q) || (kind === "pg" ? $("analysis").querySelector("[data-pg]:not([disabled])") : null);
    if (el) el.focus({ preventScroll: true });
  };
  function render() {
    if (!A.open) return;
    const keep = focusKey();
    const seg = $("tabSeg"); seg.innerHTML = "";
    ["summary", "rank", "table"].forEach((k) => {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = t("tabs." + k); b.dataset.tab = k; b.setAttribute("aria-pressed", String(k === A.tab));
      b.onclick = () => { A.tab = k; A.page = 0; render(); };
      seg.appendChild(b);
    });
    const body = $("anBody"), top = body.scrollTop;
    body.innerHTML = A.tab === "summary" ? summary() : A.tab === "rank" ? ranking() : table();
    body.scrollTop = top;
    bindRows(body);
    body.querySelectorAll("tr[data-r]").forEach((tr) => tr.addEventListener("click", (e) => { if (!e.target.closest("button")) openRow(+tr.dataset.r); }));
    body.querySelectorAll("[data-col]").forEach((b) => b.addEventListener("click", () => {
      const c = b.dataset.col, cur = A.sortCol || defaultCol();
      A.sortDir = c === cur ? -A.sortDir : 1; A.sortCol = c; A.page = 0; render();
    }));
    body.querySelectorAll("[data-pg]").forEach((b) => b.addEventListener("click", () => { A.page += +b.dataset.pg; render(); $("anBody").scrollTop = 0; }));
    restoreFocus(keep);
  }
  // selecting a segment hides the drawer on narrow screens, so the focus moves to the detail panel's close button
  function openRow(i) { PR.select(PR.rows()[i]); $("detailClose").focus({ preventScroll: true }); }
  function bindRows(root) { root.querySelectorAll("button[data-i]").forEach((el) => el.addEventListener("click", () => openRow(+el.dataset.i))); }
  function setOpen(o) {
    A.open = o; $("analysis").hidden = !o; document.body.classList.toggle("analysis-open", o);
    $("btnAnalysis").setAttribute("aria-pressed", String(o));
    if (o) { render(); const f = $("tabSeg").querySelector("button"); if (f && !isPhone()) f.focus(); }
  }

  // ---------- stop search and stop detail ----------
  const norm = (s) => String(s).toLowerCase().replace(/ł/g, "l").normalize("NFD").replace(/[̀-ͯ]/g, "");
  function buildIndex(geo) {
    A.stopIdx = geo.features.map((f) => ({ id: f.properties.id, name: f.properties.name, n: norm(f.properties.name), lines: f.properties.lines, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
  }
  function suggest(q) {
    q = norm(q.trim());
    if (q.length < 2) return [];
    const toks = q.split(/\s+/);
    return A.stopIdx.filter((s) => (/^\d+$/.test(q) ? s.id.startsWith(q) : toks.every((x) => s.n.includes(x)))).sort((a, b) => (b.n.startsWith(q) - a.n.startsWith(q)) || natural(a.name, b.name) || natural(a.id, b.id)).slice(0, 8);
  }
  function renderList() {
    const ul = $("stopList"), inp = $("stopQ");
    if (!inp.value.trim() || A.stopIdx.length === 0) { ul.hidden = true; inp.setAttribute("aria-expanded", "false"); return; }
    A.listItems = suggest(inp.value); A.listPos = A.listItems.length ? 0 : -1;
    ul.innerHTML = A.listItems.length ? A.listItems.map((s, i) => `<li role="option" id="stopOpt${i}" data-id="${esc(s.id)}" aria-selected="${i === 0}">${esc(s.name)}<small>${esc(s.lines.slice(0, 8).join(", "))} · id ${esc(s.id)}</small></li>`).join("")
      : `<li class="none" role="option" aria-disabled="true">${esc(t("searchNone"))}</li>`;
    ul.hidden = false; inp.setAttribute("aria-expanded", "true");
    ul.querySelectorAll("li[data-id]").forEach((li) => li.addEventListener("mousedown", (e) => { e.preventDefault(); chooseStop(li.dataset.id, true); }));
  }
  function movePos(d) {
    const n = A.listItems.length; if (!n) return;
    A.listPos = (A.listPos + d + n) % n;
    $("stopList").querySelectorAll("li").forEach((li, i) => li.setAttribute("aria-selected", String(i === A.listPos)));
    $("stopQ").setAttribute("aria-activedescendant", "stopOpt" + A.listPos);
    const li = $("stopOpt" + A.listPos); if (li && li.scrollIntoView) li.scrollIntoView({ block: "nearest" });
  }
  function markStop(s) {
    const map = PR.map(), data = { type: "FeatureCollection", features: s ? [{ type: "Feature", geometry: { type: "Point", coordinates: [s.lon, s.lat] }, properties: {} }] : [] };
    if (!map.getSource("stopsel")) {
      map.addSource("stopsel", { type: "geojson", data });
      map.addLayer({ id: "stopsel", type: "circle", source: "stopsel", paint: { "circle-radius": 9, "circle-color": "#0a84ff", "circle-stroke-color": "#fff", "circle-stroke-width": 2.5, "circle-opacity": 0.95 } });
    } else map.getSource("stopsel").setData(data);
  }
  function chooseStop(id, fly) {
    const s = A.stopIdx.find((x) => x.id === id); if (!s) return;
    A.stopSel = s;
    $("stopList").hidden = true; $("stopQ").setAttribute("aria-expanded", "false"); $("stopQ").value = s.name;
    markStop(s);
    if (fly) PR.map().flyTo({ center: [s.lon, s.lat], zoom: Math.max(PR.map().getZoom(), 15.5), duration: reducedMotion() ? 0 : 700 });
    if (PR.state.sel != null) PR.state.sel = null;
    stopDetail(s);
    PR.refresh();
  }
  function stopDetail(s) {
    const vis = PR.vis();
    const list = (rs, arrow, other) => rs.length ? `<ul class="rank">${rs.sort((a, b) => natural(a.p.route, b.p.route)).slice(0, 14).map((r) => `<li><button type="button" class="rbtn" data-i="${r.i}">${chip(r)}<span class="nm">${arrow} ${esc(r.p[other])}</span><span class="vv">${esc(valText(r.val))}</span></button></li>`).join("")}</ul>` : `<p class="note">${esc(t("stopT.none"))}</p>`;
    $("detailBody").innerHTML = `<h2>${esc(s.name)}</h2><p class="sub">${esc(t("stopT.id"))}: ${esc(s.id)}</p>
      <p class="cap">${esc(t("stopT.lines"))}: ${esc(s.lines.join(", "))}</p>
      <h3 style="margin:10px 0 6px;font-size:.78rem;text-transform:uppercase;color:var(--ink-2)">${esc(t("stopT.out"))}</h3>${list(vis.filter((r) => r.p.from === s.id), "→", "to_name")}
      <h3 style="margin:10px 0 6px;font-size:.78rem;text-transform:uppercase;color:var(--ink-2)">${esc(t("stopT.inn"))}</h3>${list(vis.filter((r) => r.p.to === s.id), "←", "from_name")}`;
    $("detail").hidden = false; document.body.classList.add("detail-open");
    bindRows($("detailBody"));
  }

  // ---------- exports ----------
  function download(blob, name) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }
  function exportCsv() {
    const b = PR.state.band, pl = getLang() === "pl", sep = pl ? ";" : ",";
    const n = (v, d = 1) => (v == null ? "" : pl ? Number(v).toFixed(d).replace(".", ",") : Number(v).toFixed(d));
    const q = (v) => { v = v == null ? "" : String(v); return v.includes(sep) || /["\r\n]/.test(v) ? '"'+ v.replace(/"/g, '""') + '"' : v; };
    const lines = [t("csvHead").join(sep)];
    for (const r of PR.vis().slice().sort((x, y) => natural(x.p.route, y.p.route) || natural(x.p.dir, y.p.dir))) {
      const p = r.p, ok = p["q_" + b] === "ok", okc = p["qchain_" + b] === "ok";
      lines.push([p.route, t("mode." + p.mode), p.dir, p.from_name, p.to_name, p.from, p.to, p.metres, t("band." + b), n(p["sched_kmh_" + b]), p["sched_n_" + b],
        ok ? n(p["real_kmh_p50_" + b]) : "", ok ? n(p["real_kmh_p85_" + b]) : "", p["real_n_" + b], p["real_days_" + b], p["q_" + b],
        okc ? p["chain_n_" + b] : "", okc ? p["chain_days_" + b] : "", okc ? n(p["chain_sched_kmh_" + b]) : "", okc ? n(p["chain_real_kmh_" + b]) : "", p["qchain_" + b],
        okc ? n(p["diff_kmh_" + b]) : "", okc ? n(p["ratio_" + b], 3) : "", p.end || "", p.id].map(q).join(sep));
    }
    download(new Blob(["﻿" + lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }), `predkosc-mpk-lodz_${PR.state.mode}_${b}.csv`);
  }
  function wrapText(ctx, text, maxW) {
    const out = []; let cur = "";
    for (const w of text.split(" ")) {
      const test = cur ? cur + " " + w : w;
      if (ctx.measureText(test).width > maxW && cur) { out.push(cur); cur = w; } else cur = test;
    }
    if (cur) out.push(cur);
    return out;
  }
  async function exportPng() {
    toast(t("an.pngBusy"));
    try {
      const map = PR.map(), mc = map.getCanvas(), W = mc.width, H = mc.height, k = W / mc.clientWidth, dark = PR.util.isDark();
      const ink = dark ? "#f2f2f7" : "#1c1c1e", sub = dark ? "rgba(235,235,245,0.72)" : "rgba(60,60,67,0.78)", man = PR.manifest(), w = man.window;
      const kd = kind(), names = t(kd === "speed" ? "classSpeed" : kd === "diff" ? "classDiff" : "classRatio");
      const items = PR.SCALES[kd].colors.map((c, i) => ({ c, label: names[i] }));
      if (PR.state.metric !== "sched") items.push({ c: "#8e8e93", label: t("legendGrey") });
      const title = `${t("pngTitle")}: ${t("metricLong." + PR.state.metric)}, ${t("bandLong." + PR.state.band)}`;
      const small = [t("pngWindow", { n: w.day_count, a: w.start, b: w.end }), t("sourceShort") + " · © OpenStreetMap · gisboost.github.io/mapy-analizy/predkosc-rozklad-lodz/"];
      // the footer is laid out twice: once to measure (wrapping on narrow phone screens), once to paint
      const footer = (ctx, y0, paint) => {
        const pad = 14 * k, maxW = W - 2 * pad; let y = y0 + 10 * k;
        ctx.textBaseline = "top"; ctx.textAlign = "left";
        ctx.font = `700 ${15 * k}px system-ui, sans-serif`;
        for (const l of wrapText(ctx, title, maxW)) { if (paint) { ctx.fillStyle = ink; ctx.fillText(l, pad, y); } y += 19 * k; }
        y += 4 * k; ctx.font = `${11 * k}px system-ui, sans-serif`;
        let x = pad;
        for (const it of items) {
          const iw = 22 * k + ctx.measureText(it.label).width + 14 * k;
          if (x + iw > W - pad && x > pad) { x = pad; y += 16 * k; }
          if (paint) { ctx.fillStyle = it.c; ctx.fillRect(x, y + 1 * k, 18 * k, 10 * k); ctx.fillStyle = sub; ctx.fillText(it.label, x + 22 * k, y); }
          x += iw;
        }
        y += 22 * k; ctx.font = `${10.5 * k}px system-ui, sans-serif`;
        for (const para of small) for (const l of wrapText(ctx, para, maxW)) { if (paint) { ctx.fillStyle = sub; ctx.fillText(l, pad, y); } y += 14 * k; }
        return y + 8 * k - y0;
      };
      const barH = Math.ceil(footer(document.createElement("canvas").getContext("2d"), 0, false));
      const out = document.createElement("canvas"); out.width = W; out.height = H + barH;
      const ctx = out.getContext("2d");
      await new Promise((res, rej) => {
        map.once("render", () => {
          try {
            ctx.drawImage(mc, 0, 0);
            if (PR.state.three) {
              const d = PR.overlay()._deck;   // not public API: the only way to read the arc canvas back without changing the WebGL settings
              if (!d || !d.canvas) throw new Error("the arc canvas is not available");
              d.redraw("export"); ctx.drawImage(d.canvas, 0, 0, W, H);
            }
            res();
          } catch (e) { rej(e); }
        });
        map.triggerRepaint();
      });
      ctx.fillStyle = dark ? "#1c1c1e" : "#f2f2f7"; ctx.fillRect(0, H, W, barH);
      footer(ctx, H, true);
      // north arrow, rotated with the map bearing
      ctx.save(); ctx.translate(W - 30 * k, 34 * k); ctx.rotate(-map.getBearing() * Math.PI / 180);
      ctx.fillStyle = "rgba(0,0,0,0.55)"; ctx.beginPath(); ctx.arc(0, 0, 18 * k, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.moveTo(0, -13 * k); ctx.lineTo(6 * k, 6 * k); ctx.lineTo(0, 2 * k); ctx.lineTo(-6 * k, 6 * k); ctx.closePath(); ctx.fill();
      ctx.font = `700 ${9 * k}px system-ui, sans-serif`; ctx.textAlign = "center"; ctx.fillText(t("pngNorth"), 0, -26 * k); ctx.restore();
      out.toBlob((blob) => { if (!blob) return toast(t("an.pngFail")); download(blob, `predkosc-mpk-lodz_${PR.state.metric}_${PR.state.band}.png`); $("toast").hidden = true; }, "image/png");
    } catch (e) { console.error(e); toast(t("an.pngFail")); }
  }
  async function copyLink() {
    PR.writeHash();
    try { await navigator.clipboard.writeText(location.href); toast(t("an.copied")); } catch (e) { toast(t("an.copyFail")); }
  }

  // ---------- wiring ----------
  $("btnAnalysis").addEventListener("click", () => setOpen(!A.open));
  $("analysisClose").addEventListener("click", () => setOpen(false));
  $("expCsv").addEventListener("click", exportCsv); $("expPng").addEventListener("click", exportPng); $("expLink").addEventListener("click", copyLink);
  $("stopQ").addEventListener("input", renderList);
  $("stopQ").addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); if ($("stopList").hidden) renderList(); else movePos(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); movePos(-1); }
    else if (e.key === "Enter") { const s = A.listItems[A.listPos]; if (s && !$("stopList").hidden) { e.preventDefault(); chooseStop(s.id, true); } }
    else if (e.key === "Escape" && !$("stopList").hidden) { $("stopList").hidden = true; $("stopQ").setAttribute("aria-expanded", "false"); }
  });
  $("stopQ").addEventListener("blur", () => setTimeout(() => { $("stopList").hidden = true; $("stopQ").setAttribute("aria-expanded", "false"); }, 120));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && A.open && $("detail").hidden && $("stopList").hidden) setOpen(false); });
  PR.hooks.stops.push(buildIndex);
  PR.hooks.stopClick.push((id) => chooseStop(id, false));
  PR.hooks.select.push(() => { if (A.stopSel && PR.map().getSource("stopsel")) markStop(null); A.stopSel = null; });
  PR.hooks.detailClose.push(() => { if (A.stopSel && PR.map().getSource("stopsel")) markStop(null); A.stopSel = null; });
  let timer = 0;
  PR.hooks.refresh.push(() => { clearTimeout(timer); timer = setTimeout(() => { render(); if (A.stopSel && PR.state.sel == null && !$("detail").hidden) stopDetail(A.stopSel); }, 60); });
})();
