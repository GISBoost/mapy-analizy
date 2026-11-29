"""Gates on kierunki-linii/data/: G1 golden values, G2 invariants, G6 data budget.

    python pipeline/verify.py            # G1 + G2 + G6
    python pipeline/verify.py --no-golden
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

import rose_core as rc

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
MAX_FILE = 4 * 1024 * 1024


def check(fails, ok, msg):
    if not ok:
        fails.append(msg)


def g1(index, fails):
    exp = json.loads((HERE / "expected_results.json").read_text(encoding="utf-8"))
    for c in index["cities"]:
        for mode, r in c["modes"].items():
            e = exp[c["id"]][mode]
            for k in ("lines_count", "trips_count", "trips_without_shape"):
                check(fails, r[k] == e[k], f"G1 {c['id']} {mode} {k} {r[k]} != {e[k]}")
            for w in rc.WEIGHTINGS:
                d = abs(r[w]["order"] - e[w]["order"])
                check(fails, d <= 0.002, f"G1 {c['id']} {mode} {w} order Δ={d:.4f}")
                check(fails, abs(r[w]["km"] / e[w]["km"] - 1) <= 0.01, f"G1 {c['id']} {mode} {w} km {r[w]['km']}")
    check(fails, index["ranking"]["tram"] == exp["_ranking"], f"G1 ranking {index['ranking']['tram']}")


def g2(index, fails):
    for c in index["cities"]:
        for mode, r in c["modes"].items():
            tag = f"G2 {c['id']} {mode}"
            for w in rc.WEIGHTINGS:
                s = np.array(r[w]["share"])
                check(fails, len(s) == 36 and abs(s.sum() - 1) <= 1e-4, f"{tag} {w} shares sum {s.sum()}")
                check(fails, np.allclose(s[:18], s[18:]), f"{tag} {w} not symmetric")
                check(fails, np.isfinite(s).all() and np.isfinite(r[w]["order"]), f"{tag} {w} NaN")
            f = json.loads((DATA / f"{c['id']}-{mode}.json").read_text(encoding="utf-8"))
            names = [l["id"] for l in f["lines"]]
            check(fails, len(names) == r["lines_count"] > 0, f"{tag} lines {len(names)} vs {r['lines_count']}")
            for w, key in (("network", "network_split"), ("lines", "lines"), ("trips", "trips")):
                h = np.array([f["km"][key][n] for n in names]).sum(0)
                share = np.r_[h, h] / (2 * h.sum())
                check(fails, np.abs(share - r[w]["share"]).max() <= 1e-4, f"{tag} {key}: lines do not sum to histogram")
                check(fails, abs(h.sum() / r[w]["km"] - 1) <= 0.001, f"{tag} {key}: km {h.sum():.1f} vs {r[w]['km']}")
            hk = sum(np.array(list(v["km"].values())).sum(0) for v in f["hours"].values())
            check(fails, abs(hk.sum() / r["trips"]["km"] - 1) <= 0.001, f"{tag} hours km {hk.sum():.1f}")
            ht = sum(sum(v["trips_by_line"].values()) for v in f["hours"].values())
            check(fails, ht == r["trips_count"], f"{tag} hours trips {ht} vs {r['trips_count']}")
            seg = sum(s[2] for s in f["segments"]) / 1000
            check(fails, abs(seg / r["network"]["km"] - 1) <= 0.001, f"{tag} segments km {seg:.1f}")
            check(fails, all(0 <= s[1] < 18 and s[0] for s in f["segments"]), f"{tag} segment bin/lines")
            # delta-encoded coords decode into the city's bbox
            x0, y0, x1, y1 = c["bbox"]
            ok = True
            for s in f["segments"]:
                q = np.cumsum(np.array(s[3]).reshape(-1, 2), axis=0) / 1e5
                ok &= len(q) >= 2 and (q[:, 0] >= x0 - .01).all() and (q[:, 0] <= x1 + .01).all() \
                    and (q[:, 1] >= y0 - .01).all() and (q[:, 1] <= y1 + .01).all()
            check(fails, ok, f"{tag} segment coordinates outside bbox")


def g6(fails):
    for p in DATA.glob("*.json"):
        check(fails, p.stat().st_size <= MAX_FILE, f"G6 {p.name} {p.stat().st_size / 2**20:.1f} MB > 4 MB")


def run(golden=True):
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    fails = []
    if golden:
        g1(index, fails)
    g2(index, fails)
    g6(fails)
    for f in fails:
        print("FAIL", f)
    sizes = sorted((p.stat().st_size, p.name) for p in DATA.glob("*.json"))
    print("largest:", ", ".join(f"{n} {s / 2**20:.2f} MB" for s, n in sizes[-4:]))
    print("gates:", "G1 " if golden else "", "G2 G6", "PASS" if not fails else f"FAIL ({len(fails)})")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if run("--no-golden" not in sys.argv) else 1)
