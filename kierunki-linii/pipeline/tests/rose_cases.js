// node pipeline/tests/rose_cases.js DATA_DIR  ->  JSON with orientation order computed by rose.js
const fs = require("fs");
const path = require("path");
const Rose = require("../../rose.js");
const dir = process.argv[2];
const index = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
const key = { network: "network_split", lines: "lines", trips: "trips" };
const out = { plain: {}, filtered: [] };
const load = (id, mode) => JSON.parse(fs.readFileSync(path.join(dir, `${id}-${mode}.json`), "utf8"));

for (const c of index.cities) for (const mode of Object.keys(c.modes)) {
  const f = load(c.id, mode);
  for (const w of Object.keys(key)) {
    const series = f.lines.map((l) => ({ km: f.km[key[w]][l.id] }));
    out.plain[`${c.id}/${mode}/${w}`] = Rose.order(Rose.share36(Rose.total18(series)));
  }
}

// filtered views as the page builds them
const CASES = [["lodz", "tram", "lines", ["8", "10A"]], ["warszawa", "tram", "network", ["1", "4", "9"]], ["gzm", "bus", "trips", null]];
for (const [id, mode, w, ids] of CASES) {
  const f = load(id, mode);
  const sel = ids || f.lines.slice(0, 2).map((l) => l.id);
  const idx = new Set(sel.map((s) => f.lines.findIndex((l) => l.id === s)));
  let series;
  if (w === "network") series = Object.values(Rose.networkFiltered(f.segments, idx)).map((km) => ({ km }));
  else series = sel.map((s) => ({ km: f.km[key[w]][s] }));
  out.filtered.push({ id, mode, w, lines: sel, order: Rose.order(Rose.share36(Rose.total18(series))) });
}
process.stdout.write(JSON.stringify(out));
