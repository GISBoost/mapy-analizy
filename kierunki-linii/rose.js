// Orientation rose: the only source of rose geometry and orientation order in the browser.
// Used by the page, the PNG export and poster.html; loadable in Node for the G3 test.
(function (root) {
  "use strict";
  const LN4 = Math.log(4), LN36 = Math.log(36);
  // hour slider order: the service day starts at 4:00, the night (0-3) closes it
  const HOURS = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 0, 1, 2, 3];

  const sum = (a) => a.reduce((x, y) => x + y, 0);

  // 18 axial totals of all series
  function total18(series) {
    const t = new Array(18).fill(0);
    for (const s of series) for (let b = 0; b < 18; b++) t[b] += s.km[b];
    return t;
  }

  // 36 shares summing to 1; opposite bins equal (a track runs both ways)
  function share36(h18) {
    const t = 2 * sum(h18);
    return t > 0 ? h18.concat(h18).map((v) => v / t) : new Array(36).fill(0);
  }

  // Boeing (2019): 0 = no preferred direction, 1 = one perfect four-way grid
  function order(share) {
    let h = 0;
    for (const p of share) if (p > 0) h -= p * Math.log(p);
    return 1 - ((h - LN4) / (LN36 - LN4)) ** 2;
  }

  // "Network" weighting with a line filter: every segment that carries any selected line counts once,
  // its length split equally between the selected lines on it. Returns {lineIndex: km[18]}.
  function networkFiltered(segments, selected) {
    const out = {};
    for (const s of segments) {
      const hit = s[0].filter((i) => selected.has(i));
      if (!hit.length) continue;
      const v = s[2] / 1000 / hit.length;
      for (const i of hit) (out[i] || (out[i] = new Array(18).fill(0)))[s[1]] += v;
    }
    return out;
  }

  // Stacked sectors, area proportional to share: r = sqrt(cumulative share / max share), r in 0..1.
  // series: [{km:[18], ...}] in drawing order from the centre; max: share that reaches the outer ring.
  function sectors(series, max) {
    const T = 2 * sum(total18(series));
    const out = [];
    if (!T) return out;
    for (let b36 = 0; b36 < 36; b36++) {
      const b = b36 % 18;
      let cum = 0;
      series.forEach((s, i) => {
        const v = s.km[b] / T;
        if (v <= 0) return;
        const r0 = Math.sqrt(Math.min(cum, max) / max), r1 = Math.sqrt(Math.min(cum + v, max) / max);
        cum += v;
        out.push({ b36, bin: b, i, v, r0, r1, clipped: cum > max * 1.0000001 });
      });
    }
    return out;
  }

  // bearing clockwise from north
  const pt = (cx, cy, r, deg) => [cx + r * Math.sin(deg * Math.PI / 180), cy - r * Math.cos(deg * Math.PI / 180)];
  const f1 = (v) => Math.round(v * 10) / 10;

  // SVG path of one sector (bin b36 spans b36*10 +- 5 degrees, minus a small gap)
  function wedgePath(cx, cy, R, r0, r1, b36, gap = 0.6) {
    const a0 = b36 * 10 - 5 + gap, a1 = b36 * 10 + 5 - gap, R0 = r0 * R, R1 = r1 * R;
    const [x0, y0] = pt(cx, cy, R1, a0), [x1, y1] = pt(cx, cy, R1, a1);
    const [x2, y2] = pt(cx, cy, R0, a1), [x3, y3] = pt(cx, cy, R0, a0);
    return `M${f1(x0)},${f1(y0)}A${f1(R1)},${f1(R1)} 0 0 1 ${f1(x1)},${f1(y1)}L${f1(x2)},${f1(y2)}` +
      (R0 > 0.05 ? `A${f1(R0)},${f1(R0)} 0 0 0 ${f1(x3)},${f1(y3)}` : "") + "Z";
  }

  // grid rings at 25/50/75/100% of the scale (area-true radii) and 45-degree spokes
  function gridSVG(cx, cy, R, stroke) {
    let s = "";
    for (const f of [0.25, 0.5, 0.75, 1]) s += `<circle cx="${cx}" cy="${cy}" r="${f1(R * Math.sqrt(f))}" fill="none" stroke="${stroke}" stroke-opacity="${f === 1 ? 0.4 : 0.14}" stroke-width="1"/>`;
    for (let a = 0; a < 180; a += 45) {
      const [x0, y0] = pt(cx, cy, R, a), [x1, y1] = pt(cx, cy, R, a + 180);
      s += `<line x1="${f1(x0)}" y1="${f1(y0)}" x2="${f1(x1)}" y2="${f1(y1)}" stroke="${stroke}" stroke-opacity=".14"/>`;
    }
    return s;
  }

  // whole rose as an SVG string (posters, small multiples)
  function roseSVG(series, max, o = {}) {
    const size = o.size || 300, pad = o.labels ? (o.labelSize || 12) * 1.8 : 2;
    const R = size / 2 - pad, c = size / 2, sep = o.sep || "#FBF8F1";
    let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" role="img"${o.label ? ` aria-label="${o.label}"` : ""}>`;
    if (o.grid !== false) s += gridSVG(c, c, R, o.ink || "#1E1D26");
    for (const q of sectors(series, max)) {
      if ((q.r1 - q.r0) * R < 0.05) continue;
      s += `<path d="${wedgePath(c, c, R, q.r0, q.r1, q.b36)}" fill="${series[q.i].color}" stroke="${sep}" stroke-width="${series.length > 1 ? o.sepWidth ?? 0.5 : 0}"/>`;
    }
    if (o.labels) for (const [t, a] of [["N", 0], ["E", 90], ["S", 180], ["W", 270]]) {
      const [x, y] = pt(c, c, R + pad / 2, a);
      s += `<text x="${f1(x)}" y="${f1(y)}" font-family="Archivo Narrow,sans-serif" font-weight="700" font-size="${o.labelSize || 12}" fill="${o.ink || "#1E1D26"}" fill-opacity=".7" text-anchor="middle" dominant-baseline="central">${t}</text>`;
    }
    return s + "</svg>";
  }

  // same geometry on a canvas (PNG export)
  function drawCanvas(ctx, cx, cy, R, series, max, o = {}) {
    ctx.save();
    ctx.strokeStyle = o.ink || "#1E1D26";
    ctx.lineWidth = 1;
    for (const f of [0.25, 0.5, 0.75, 1]) {
      ctx.globalAlpha = f === 1 ? 0.4 : 0.14;
      ctx.beginPath(); ctx.arc(cx, cy, R * Math.sqrt(f), 0, 2 * Math.PI); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    const rad = (deg) => (deg - 90) * Math.PI / 180; // bearing -> canvas angle
    for (const q of sectors(series, max)) {
      const a0 = rad(q.b36 * 10 - 4.4), a1 = rad(q.b36 * 10 + 4.4);
      ctx.beginPath();
      ctx.arc(cx, cy, q.r1 * R, a0, a1);
      ctx.arc(cx, cy, q.r0 * R, a1, a0, true);
      ctx.closePath();
      ctx.fillStyle = series[q.i].color;
      ctx.fill();
      if (series.length > 1) { ctx.strokeStyle = o.sep || "#FBF8F1"; ctx.lineWidth = 0.6; ctx.stroke(); }
    }
    ctx.restore();
  }

  // delta-encoded segment coordinates (1e-5 degrees, [x0,y0,dx,dy,...]) -> [[lat, lon], ...]
  function decode(q) {
    const out = [];
    let x = 0, y = 0;
    for (let i = 0; i < q.length; i += 2) { x += q[i]; y += q[i + 1]; out.push([y / 1e5, x / 1e5]); }
    return out;
  }

  // natural order: 2, 8, 10, 10A, 11, N1
  const collator = typeof Intl !== "undefined" ? new Intl.Collator("pl", { numeric: true }) : null;
  const naturalCompare = (a, b) => collator ? collator.compare(String(a), String(b)) : String(a).localeCompare(String(b));

  // buses: 6 direction bands of 30 deg (bins 17,0,1 = N-S ... 14,15,16 = 150 deg), flat colour per band
  const DIR_LIGHT = ["#D2382F", "#E0A526", "#3E8E4F", "#1F5BB5", "#7B4FA6", "#D16BA5"];
  const DIR_DARK = ["#E5574C", "#EAB141", "#5BB06C", "#5B8FE8", "#A07CD0", "#E58BBE"];
  const dirBand = (b) => Math.floor(((b + 1) % 18) / 3);
  // split 18 axial values into one series per band
  const byDirection = (km18, colors) => colors.map((color, g) => ({ id: null, color, km: km18.map((v, b) => (dirBand(b) === g ? v : 0)) }));

  const Rose = { HOURS, DIR_LIGHT, DIR_DARK, dirBand, byDirection, sum, total18, share36, order, networkFiltered, sectors, wedgePath, gridSVG, roseSVG, drawCanvas, decode, naturalCompare };
  if (typeof module !== "undefined" && module.exports) module.exports = Rose;
  else root.Rose = Rose;
})(typeof self !== "undefined" ? self : this);
