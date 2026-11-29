"""G3: orientation order from rose.js matches Python.

python pipeline/tests/test_g3.py   (needs node on PATH)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import rose_core as rc  # noqa: E402

DATA = HERE.parents[1] / "data"
js = json.loads(subprocess.run(["node", str(HERE / "rose_cases.js"), str(DATA)], capture_output=True,
                               text=True, check=True).stdout)
index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
fails = []
for c in index["cities"]:
    for mode, r in c["modes"].items():
        for w in rc.WEIGHTINGS:
            d = abs(js["plain"][f"{c['id']}/{mode}/{w}"] - r[w]["order"])
            if d > 0.001:
                fails.append(f"{c['id']} {mode} {w}: Δ={d:.5f}")


def share(h18):
    h = np.asarray(h18, float)
    return np.r_[h, h] / (2 * h.sum())


# independent Python version of the filtered views
key = {"network": "network_split", "lines": "lines", "trips": "trips"}
for case in js["filtered"]:
    f = json.loads((DATA / f"{case['id']}-{case['mode']}.json").read_text(encoding="utf-8"))
    names = [l["id"] for l in f["lines"]]
    if case["w"] == "network":
        sel = {names.index(n) for n in case["lines"]}
        h = np.zeros(18)
        for s in f["segments"]:
            if sel & set(s[0]):
                h[s[1]] += s[2]  # each segment once, whole length; split between lines does not change the sum
    else:
        h = np.sum([f["km"][key[case["w"]]][n] for n in case["lines"]], axis=0)
    py = rc.orientation_order(share(h))
    d = abs(py - case["order"])
    print(f"{case['id']} {case['mode']} {case['w']} {case['lines']}: js={case['order']:.4f} py={py:.4f}")
    if d > 0.001:
        fails.append(f"filtered {case}: Δ={d:.5f}")

print("\n".join("FAIL " + f for f in fails) or "G3 PASS (42 plain + 3 filtered)")
sys.exit(1 if fails else 0)
