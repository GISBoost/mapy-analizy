"""Orientation roses of tram and bus networks, extended from rose_reference.py.

The reference functions (cut, dedupe, histogram, orientation order, ranking) keep their
numbers; on top of them this module tracks which lines cover each kept piece of network,
per-line histograms for the three weightings and per-hour trip histograms.
"""
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union

STEP_M = 10.0
BUFFER_M = 25.0
HEADING_TOL = 20.0
N_BINS = 36
SHIFT_DEG = 5.0
TEST_SHIFTS = (0.0, 2.5, 5.0, 7.5)
MODES = {"tram": {"0", "900"}, "bus": {"3", "700"}}
WEIGHTINGS = ("network", "lines", "trips")
KY = 111_320.0


def read(z, name, cols=None, **kw):
    df = pd.read_csv(z.open(name), dtype=str, skipinitialspace=True, encoding="utf-8-sig",
                     usecols=(lambda c: c.strip() in cols) if cols else None, **kw)
    if isinstance(df, pd.DataFrame):
        df.columns = df.columns.str.strip()
    return df


def active_services(z, date):
    """service_id set running on date (YYYYMMDD); works with either calendar file missing."""
    names, out = set(z.namelist()), set()
    if "calendar.txt" in names:
        c = read(z, "calendar.txt")
        day = pd.Timestamp(date).day_name().lower()
        out |= set(c[(c[day] == "1") & (c.start_date <= date) & (c.end_date >= date)].service_id)
    if "calendar_dates.txt" in names:
        c = read(z, "calendar_dates.txt")
        c = c[c.date == date]
        out |= set(c[c.exception_type == "1"].service_id)
        out -= set(c[c.exception_type == "2"].service_id)
    return out


def cut_shape(lon, lat, lon0, lat0, poly):
    """Pieces of one shape inside poly.

    Columns 0-3 are exactly the reference: x, y (metres), axial bearing [0,180), length.
    Columns 4-7: start x, y and end x, y of the piece; column 8: piece number in the shape
    (consecutive numbers are contiguous pieces).
    """
    kx = KY * np.cos(np.radians(lat0))
    xy = np.c_[(lon - lon0) * kx, (lat - lat0) * KY]
    d = np.diff(xy, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])
    ok = ln > 0.01
    a, d, ln = xy[:-1][ok], d[ok], ln[ok]
    if not len(ln):
        return np.empty((0, 9))
    n = np.maximum(1, np.ceil(ln / STEP_M).astype(int))
    i = np.repeat(np.arange(len(n)), n)
    start = np.repeat(np.cumsum(n) - n, n)
    j = np.arange(n.sum()) - start
    f = (j + 0.5) / n[i]
    mid = a[i] + d[i] * f[:, None]
    p0 = a[i] + d[i] * (j / n[i])[:, None]
    p1 = a[i] + d[i] * ((j + 1) / n[i])[:, None]
    # a zero-length point dropped by `ok` breaks contiguity only in name: p1 of one equals p0 of next
    brg = np.degrees(np.arctan2(d[i, 0], d[i, 1])) % 180
    inside = shapely.contains_xy(poly, mid[:, 0] / kx + lon0, mid[:, 1] / KY + lat0)
    return np.c_[mid, brg, ln[i] / n[i], p0, p1, np.arange(len(i))][inside]


def dedupe_cover(p):
    """Reference greedy dedupe; also returns, for every piece, the kept piece that covers it.

    keep: indices of kept rows; cover[n]: row index of the kept piece that made n redundant
    (n itself when kept).
    """
    cover = np.arange(len(p))
    if not len(p):
        return [], cover
    cell = max(BUFFER_M, STEP_M)
    ux, uy = np.sin(np.radians(p[:, 2])), np.cos(np.radians(p[:, 2]))
    rows, ux, uy = p[:, :4].tolist(), ux.tolist(), uy.tolist()
    grid, keep = {}, []
    for n, (x, y, b, length) in enumerate(rows):
        i, j = int(x // cell), int(y // cell)
        hit = -1
        for a in (i - 1, i, i + 1):
            for c in (j - 1, j, j + 1):
                for m in grid.get((a, c), ()):
                    xm, ym, bm, lm = rows[m]
                    dx, dy = x - xm, y - ym
                    if (abs(dx * ux[n] + dy * uy[n]) < 0.475 * (length + lm)
                            and abs(dx * uy[n] - dy * ux[n]) < BUFFER_M
                            and abs((b - bm + 90) % 180 - 90) <= HEADING_TOL):
                        hit = m
                        break
                if hit >= 0:
                    break
            if hit >= 0:
                break
        if hit < 0:
            keep.append(n)
            grid.setdefault((i, j), []).append(n)
        else:
            cover[n] = hit
    return keep, cover


def dedupe(p):
    return p[dedupe_cover(p)[0]]


def bin18(bearing, shift=SHIFT_DEG):
    return np.floor(((bearing + shift) % 180) / 10).astype(int)


def histogram(p, weight, shift=SHIFT_DEG):
    """36 shares summing to 1; opposite bins are equal (a track runs both ways)."""
    h = np.bincount(bin18(p[:, 2], shift), weights=weight, minlength=N_BINS // 2)
    return np.r_[h, h] / (2 * h.sum())


def orientation_order(share):
    """Boeing (2019): 0 = no preferred direction, 1 = one perfect four-way grid."""
    share = np.asarray(share, float)
    nz = share[share > 0]
    entropy = -(nz * np.log(nz)).sum()
    return float(1 - ((entropy - np.log(4)) / (np.log(N_BINS) - np.log(4))) ** 2)


def summary(p, w):
    share = histogram(p, w)
    top = np.argsort(share[:18], kind="stable")[::-1][:2]
    return {"order": round(orientation_order(share), 4), "km": round(float(w.sum()) / 1000, 1),
            "top_axes_deg": [int(t * 10) for t in top], "share": [round(float(v), 6) for v in share]}


def ranking(result, mode="tram"):
    """Cities by network order; a tier ends only where the split holds for every tested bin offset."""
    value = {c: r[mode]["network"] for c, r in result.items()}
    ids = sorted(value, key=lambda c: -value[c]["order"])
    tiers, start = [], 0
    for end in range(1, len(ids) + 1):
        firm = end == len(ids) or all(
            min(value[c]["order_by_shift"][s] for c in ids[:end]) > max(value[c]["order_by_shift"][s] for c in ids[end:])
            for s in value[ids[0]]["order_by_shift"])
        if firm:
            tiers.append({"places": [start + 1, end], "cities": ids[start:end]})
            start = end
    return tiers


def load_boundary(path):
    bj = json.loads(Path(path).read_text(encoding="utf-8"))
    feats = bj["features"] if bj["type"] == "FeatureCollection" else [bj]
    poly = unary_union([shape(f.get("geometry", f)) for f in feats])
    shapely.prepare(poly)
    return poly


def first_departure_hours(z, trip_ids):
    """Hour (0-23) of the departure from the first stop of each trip; GTFS 24:10 -> 0."""
    best = {}
    for ch in read(z, "stop_times.txt", {"trip_id", "departure_time", "arrival_time", "stop_sequence"},
                   chunksize=2_000_000):
        ch = ch[ch.trip_id.isin(trip_ids)]
        if not len(ch):
            continue
        ch = ch.assign(seq=ch.stop_sequence.astype(int),
                       t=ch.departure_time.where(ch.departure_time.notna() & (ch.departure_time.str.strip() != ""),
                                                 ch.arrival_time))
        ch = ch.sort_values("seq").drop_duplicates("trip_id")
        for tid, seq, t in zip(ch.trip_id, ch.seq, ch.t):
            if tid not in best or seq < best[tid][0]:
                best[tid] = (seq, t)
    return pd.Series({tid: int(str(t).strip().split(":")[0]) % 24 for tid, (seq, t) in best.items()}, dtype=int)


def analyse_city(zip_path, boundary_path, date):
    """Reference stats plus per-line detail for every mode present in the feed."""
    poly = load_boundary(boundary_path)
    lon0, lat0 = poly.centroid.x, poly.centroid.y
    kx = KY * np.cos(np.radians(lat0))
    with zipfile.ZipFile(zip_path) as z:
        routes = read(z, "routes.txt", {"route_id", "route_short_name", "route_type"})
        trips = read(z, "trips.txt", {"route_id", "service_id", "trip_id", "shape_id", "direction_id"})
        trips = trips[trips.service_id.isin(active_services(z, date))].merge(routes, on="route_id")
        if "direction_id" not in trips:
            trips["direction_id"] = "0"
        trips["direction_id"] = trips.direction_id.fillna("0")
        trips = trips[trips.route_type.isin(set().union(*MODES.values()))]
        if "frequencies.txt" in z.namelist():
            fq = read(z, "frequencies.txt", {"trip_id"})
            bad = set(fq.trip_id) & set(trips.trip_id)
            if bad:
                raise SystemExit(f"{zip_path}: frequencies.txt covers {len(bad)} tram/bus trips; "
                                 "expand them into departures before computing roses")
        shapes = read(z, "shapes.txt", {"shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"})
        hours = first_departure_hours(z, set(trips.trip_id))
    shapes = shapes[shapes.shape_id.isin(set(trips.shape_id.dropna()))].copy()
    shapes["seq"] = shapes.shape_pt_sequence.astype(int)
    shapes = shapes.sort_values(["shape_id", "seq"])
    cache = {sid: cut_shape(g.shape_pt_lon.to_numpy(float), g.shape_pt_lat.to_numpy(float), lon0, lat0, poly)
             for sid, g in shapes.groupby("shape_id", sort=False)}
    trips["hour"] = trips.trip_id.map(hours)
    out = {}
    for mode, types in MODES.items():
        m = trips[trips.route_type.isin(types)]
        total = len(m)
        m = m[m.shape_id.isin(cache)]
        if not len(m):
            continue
        m = m.assign(line=m.route_short_name.fillna(m.route_id))
        counts = m.shape_id.value_counts().sort_index()
        main = (m.groupby(["route_id", "direction_id", "shape_id"]).size().reset_index(name="n")
                .sort_values(["route_id", "direction_id", "n", "shape_id"], ascending=[True, True, False, True])
                .drop_duplicates(["route_id", "direction_id"]))
        order = sorted(counts.index, key=lambda s: (-counts[s], s))
        allp = np.vstack([cache[s] for s in order])
        keep, cover = dedupe_cover(allp[:, :4])
        net = allp[keep]
        lines = np.vstack([cache[s][:, :4] for s in main.shape_id])
        weights = np.concatenate([cache[s][:, 3] * counts[s] for s in order])
        res = {"lines_count": int(m.route_id.nunique()), "trips_count": int(len(m)),
               "trips_without_shape": int(total - len(m))}
        for name, p, w in (("network", net, net[:, 3]), ("lines", lines, lines[:, 3]), ("trips", allp, weights)):
            res[name] = summary(p, w)
        res["network"]["order_by_shift"] = {str(d): round(orientation_order(histogram(net, net[:, 3], d)), 4)
                                            for d in TEST_SHIFTS}
        res["detail"] = line_detail(m, main, order, cache, allp, keep, cover, lon0, lat0, kx)
        out[mode] = res
    return out


def shape_hist(piece):
    return np.bincount(bin18(piece[:, 2]), weights=piece[:, 3], minlength=18)


def line_detail(m, main, order, cache, allp, keep, cover, lon0, lat0, kx):
    route_line = dict(zip(m.route_id, m.line))
    names = sorted(set(m.line), key=natural_key)
    idx = {n: i for i, n in enumerate(names)}
    hist = {s: shape_hist(cache[s]) for s in order}
    L = len(names)

    lines_km = np.zeros((L, 18))
    for r, s in zip(main.route_id, main.shape_id):
        lines_km[idx[route_line[r]]] += hist[s]

    rs = m.groupby(["line", "shape_id"]).size()
    trips_km = np.zeros((L, 18))
    for (ln, s), n in rs.items():
        trips_km[idx[ln]] += hist[s] * n

    hours = {}
    for h, g in m.groupby("hour"):
        km = np.zeros((L, 18))
        for (ln, s), n in g.groupby(["line", "shape_id"]).size().items():
            km[idx[ln]] += hist[s] * n
        tb = g.line.value_counts()
        hours[int(h)] = {"trips_by_line": {k: int(v) for k, v in tb.items()}, "km": km}

    # lines of every shape, split into those for which the shape is a main variant and the rest
    main_of = {}
    for r, s in zip(main.route_id, main.shape_id):
        main_of.setdefault(s, set()).add(idx[route_line[r]])
    shape_lines = {s: {idx[x] for x in g} for s, g in m.groupby("shape_id").line}
    sizes = np.array([len(cache[s]) for s in order])
    row_shape = np.repeat(np.arange(len(order)), sizes)
    pairs = np.unique(cover.astype(np.int64) * len(order) + row_shape)
    main_set, all_set = {}, {}
    for v in pairs.tolist():
        k, si = divmod(v, len(order))
        s = order[si]
        all_set.setdefault(k, set()).update(shape_lines[s])
        main_set.setdefault(k, set()).update(main_of.get(s, ()))
    lineset = {k: tuple(sorted(main_set[k] or all_set[k])) for k in keep}

    split = np.zeros((L, 18))
    kb = bin18(allp[keep, 2])
    for k, b in zip(keep, kb):
        ls = lineset[k]
        split[list(ls), b] += allp[k, 3] / len(ls)

    # merged segments for the map
    segs = []
    to_ll = lambda x, y: [round(x / kx + lon0, 5), round(y / KY + lat0, 5)]
    prev = None
    for k, b in zip(keep, kb):
        row = allp[k]
        key = (row_shape[k], int(b), lineset[k])
        if prev is not None and key == prev[0] and row[8] == prev[1] + 1:
            seg = segs[-1]
            seg[2] += row[3]
            seg[3].append(to_ll(row[6], row[7]))
        else:
            segs.append([list(lineset[k]), int(b), row[3], [to_ll(row[4], row[5]), to_ll(row[6], row[7])]])
        prev = (key, row[8])
    for s in segs:
        s[2] = round(s[2], 1)

    neighbours = {}
    for ls in set(lineset.values()):
        for a in ls:
            neighbours.setdefault(a, set()).update(x for x in ls if x != a)
    return {"names": names, "network_split": split, "lines": lines_km, "trips": trips_km,
            "hours": hours, "segments": segs, "neighbours": neighbours}


def natural_key(s):
    import re
    return [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.findall(r"\d+|\D+", str(s))]
