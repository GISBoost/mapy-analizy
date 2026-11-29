"""Line colours: Łódź from schemat-linii-lodz, others from a 24-colour palette.

The palette is the eight --line-* tokens of the transit-index design system, each in a
darker, base and lighter OKLCH step. The design system reserves these colours for
decoration; here they encode lines on purpose (author's decision, see README).
"""
import json
from pathlib import Path

import numpy as np

BASE = ["#E4412F", "#F28A1E", "#F5C62B", "#3DAA4C", "#35AEE0", "#1F5BB5", "#9A45B8", "#1E1D26"]
DARK_BG = "#121827"


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _gam(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def rgb_hex(rgb):
    return "#" + "".join(f"{int(round(v * 255)):02X}" for v in np.clip(rgb, 0, 1))


def to_oklab(h):
    r, g, b = _lin(hex_rgb(h))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return np.array([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s])


def from_oklab(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]
    return rgb_hex(_gam(np.array(rgb)))


def shift_l(h, dl):
    lab = to_oklab(h)
    lab[0] = min(max(lab[0] + dl, 0.05), 0.95)
    return from_oklab(lab)


def luminance(h):
    r, g, b = _lin(hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def for_dark(h, target=3.0):
    """Lighten in OKLCH until the colour stands out on the dark map."""
    c = h
    while contrast(c, DARK_BG) < target and to_oklab(c)[0] < 0.95:
        c = shift_l(c, 0.03)
    return c


# base, darker, lighter for each family; families interleaved so neighbours in the list differ.
# Darker black merges with the ink of shared segments and lighter yellow vanishes on paper:
# both replaced by poster petrol and mustard (author's decision U12).
PALETTE = [shift_l(b, d) for d in (0.0, -0.12, 0.14) for b in BASE]
PALETTE[15], PALETTE[18] = "#2E5E6F", "#EAB141"


def assign(names, km, neighbours):
    """Greedy: biggest lines first; each takes the colour least used among its already coloured neighbours."""
    used = {}
    total = np.zeros(len(PALETTE))
    for i in sorted(range(len(names)), key=lambda i: (-km[i], i)):
        near = np.zeros(len(PALETTE))
        for j in neighbours.get(i, ()):
            if j in used:
                near[used[j]] += 1
        c = min(range(len(PALETTE)), key=lambda c: (near[c], total[c], c))
        used[i] = c
        total[c] += 1
    return [PALETTE[used[i]] for i in range(len(names))]


def lodz_colors(repo, mode):
    d = {}
    files = ["tram"] if mode == "tram" else ["bus", "night"]
    for f in files:
        p = Path(repo) / "schemat-linii-lodz" / "pipeline" / "colors" / f"{f}.json"
        d.update({k: "#" + v.lstrip("#").upper() for k, v in json.loads(p.read_text(encoding="utf-8")).items()})
    return d


def line_colors(city, mode, names, km, neighbours, repo):
    auto = assign(names, km, neighbours)
    fixed = lodz_colors(repo, mode) if city == "lodz" else {}
    light = [fixed.get(n, auto[i]) for i, n in enumerate(names)]
    return [{"id": n, "name": n, "color_light": c, "color_dark": for_dark(c)} for n, c in zip(names, light)]


if __name__ == "__main__":
    assert len(set(PALETTE)) == 24, PALETTE
    assert all(contrast(for_dark(c), DARK_BG) >= 3 for c in PALETTE + ["#1D1D1B"])
    # neighbours never share a colour while the palette has room
    cols = assign(["a", "b", "c"], [3, 2, 1], {0: {1, 2}, 1: {0, 2}, 2: {0, 1}})
    assert len(set(cols)) == 3
    print("ok", PALETTE)
