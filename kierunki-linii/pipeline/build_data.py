"""Build kierunki-linii/data/ from pinned GTFS snapshots.

    python pipeline/build_data.py --date 2026-11-25
    python pipeline/build_data.py --date YYYY-MM-DD --update-sources
"""
import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import shapely

import colors
import rose_core as rc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
CACHE = HERE / "cache"
DATA = ROOT / "data"
MANIFEST = "https://raw.githubusercontent.com/GISBoost/gtfs-dashboard/main/manifest.json"
CITIES = {"lodz": ("Łódź", "Łódź"), "warszawa": ("Warszawa", "Warsaw"), "krakow": ("Kraków", "Kraków"),
          "poznan": ("Poznań", "Poznań"), "gdansk": ("Gdańsk", "Gdańsk"), "szczecin": ("Szczecin", "Szczecin"),
          "gzm": ("GZM", "GZM")}
GOLDEN_DATE = "2026-11-25"


def fetch(url, dest):
    """curl instead of urllib: some Windows Pythons do not trust the GitHub certificate chain."""
    part = dest.with_suffix(".part")
    subprocess.run(["curl", "-sSfL", "-o", str(part), url], check=True)
    part.replace(dest)


def sha(path, normalise=False):
    b = Path(path).read_bytes()
    return hashlib.sha256(b.replace(b"\r\n", b"\n") if normalise else b).hexdigest()


def update_sources(date):
    CACHE.mkdir(parents=True, exist_ok=True)
    fetch(MANIFEST, CACHE / "manifest.json")
    man = json.loads((CACHE / "manifest.json").read_text(encoding="utf-8"))
    src, missing = {}, []
    for city in CITIES:
        url = find_static(man, city, date)
        if not url:
            missing.append(city)
            continue
        zp = CACHE / f"{city}-{date}.zip"
        if not zp.exists():
            fetch(url, zp)
        src[city] = {"url": url, "sha256": sha(zp), "date": date,
                     "boundary_sha256": sha(HERE / "boundaries" / city / "boundary.geojson", True)}
    if missing:
        sys.exit(f"no static GTFS for {date}: {', '.join(missing)}; nothing published")
    return src


def find_static(man, city, date):
    for day in man["cities"].get(city, {}).get("days", []):
        if day["date"] == date and day["assets"].get("static_gtfs"):
            return day["assets"]["static_gtfs"]
    return None


def r6(a):
    return np.round(np.asarray(a, float), 6).tolist()


def km3(a):
    return np.round(np.asarray(a, float) / 1000, 4).tolist()


def build(date, sources):
    DATA.mkdir(parents=True, exist_ok=True)
    stats, files = {}, {}
    for city, s in sources.items():
        zp = CACHE / (f"{city}.zip" if date == GOLDEN_DATE else f"{city}-{date}.zip")
        if not zp.exists():
            print(f"{city}: downloading", flush=True)
            fetch(s["url"], zp)
        bnd = HERE / "boundaries" / city / "boundary.geojson"
        if sha(zp) != s["sha256"]:
            sys.exit(f"{city}: zip SHA-256 differs from sources.json")
        if sha(bnd, True) != s["boundary_sha256"]:
            sys.exit(f"{city}: boundary SHA-256 differs from sources.json")
        res = rc.analyse_city(zp, bnd, date.replace("-", ""))
        poly = rc.load_boundary(bnd)
        stats[city] = {m: {k: v for k, v in r.items() if k != "detail"} for m, r in res.items()}
        for mode, r in res.items():
            files[(city, mode)] = city_file(city, mode, r["detail"], poly)
        print(city, {m: r["network"]["order"] for m, r in stats[city].items()}, flush=True)

    index = {"date": date, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "ranking": {m: rc.ranking(stats, m) for m in rc.MODES},
             "scale": {m: {w: max(max(stats[c][m][w]["share"]) for c in stats) for w in rc.WEIGHTINGS}
                       for m in rc.MODES},
             "cities": []}
    # small multiples on the page: tram network split per line (buses are drawn in one colour from `share`)
    for (city, mode), f in files.items():
        if mode == "tram":
            stats[city][mode]["network"]["by_line"] = {
                "colors": [l["color_light"] for l in f["lines"]],
                "km": [[round(v, 2) for v in f["km"]["network_split"][l["id"]]] for l in f["lines"]]}
    for city in sources:
        poly = rc.load_boundary(HERE / "boundaries" / city / "boundary.geojson")
        index["cities"].append({"id": city, "name_pl": CITIES[city][0], "name_en": CITIES[city][1],
                                "bbox": [round(v, 5) for v in poly.bounds], "modes": stats[city]})
    (DATA / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for (city, mode), f in files.items():
        (DATA / f"{city}-{mode}.json").write_text(json.dumps(f, ensure_ascii=False, separators=(",", ":")),
                                                  encoding="utf-8")
    return stats


SIMPLIFY_DEG = 3 / 111_320  # ~3 m


def encode_segments(segs):
    """Simplify each polyline (~3 m) and store it as integer deltas in 1e-5 degrees:
    [x0, y0, dx1, dy1, ...]. Length and bin come from the unsimplified pieces."""
    geoms = shapely.simplify([shapely.LineString(s[3]) for s in segs], SIMPLIFY_DEG)
    out = []
    for s, g in zip(segs, geoms):
        q = np.round(shapely.get_coordinates(g) * 1e5).astype(np.int64)
        q[1:] = np.diff(q, axis=0)
        out.append([s[0], s[1], s[2], q.ravel().tolist()])
    return out


def city_file(city, mode, d, poly):
    names = d["names"]
    lines = colors.line_colors(city, mode, names, d["lines"].sum(1), d["neighbours"], REPO)
    outline = poly.simplify(0.0005)
    geoms = getattr(outline, "geoms", [outline])
    return {
        "lines": lines,
        "km": {"network_split": dict(zip(names, km3(d["network_split"]))),
               "lines": dict(zip(names, km3(d["lines"]))),
               "trips": dict(zip(names, km3(d["trips"])))},
        "hours": {str(h): {"trips_by_line": v["trips_by_line"],
                           "km": {names[i]: row for i, row in enumerate(km3(v["km"])) if any(row)}}
                  for h, v in sorted(d["hours"].items())},
        "segments": encode_segments(d["segments"]),
        "boundary": [[[round(x, 4), round(y, 4)] for x, y in g.exterior.coords] for g in geoms],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=GOLDEN_DATE)
    ap.add_argument("--update-sources", action="store_true")
    a = ap.parse_args()
    if a.update_sources:
        sources = update_sources(a.date)
    else:
        sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
        bad = [c for c, s in sources.items() if s["date"] != a.date]
        if bad:
            sys.exit(f"sources.json is pinned to another date for {bad}; use --update-sources")
    build(a.date, sources)
    if a.update_sources:
        (HERE / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8")
    import verify
    ok = verify.run(golden=a.date == GOLDEN_DATE and not a.update_sources)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
