"""OSM wokół punktu przez Overpass (małe zapytania, cache na dysku) -> roads / buildings / landuse jak w osm.py (EPSG:2180)."""
import hashlib
import json
import pathlib
import time

import geopandas as gpd
import requests
import shapely
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
_last = [0.0]


def _query(lon, lat, radius):
    a = f"(around:{radius},{lat:.6f},{lon:.6f})"
    return (f'[out:json][timeout:120];(way["highway"]{a};way["building"]{a};way["landuse"]{a};'
            f'relation["building"]{a};relation["landuse"]{a};);out geom;')


def fetch(lon, lat, radius=1100, cache_dir="data/raw/overpass_cache", min_interval=3.0, first_url=0):
    q = _query(lon, lat, radius)
    f = pathlib.Path(cache_dir) / (hashlib.md5(q.encode()).hexdigest() + ".json")
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    for a in range(8):
        time.sleep(max(0, min_interval - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            r = requests.post(URLS[(first_url + a) % len(URLS)], data={"data": q}, timeout=180, headers={"User-Agent": "lodz-no2-research/0.1"})
        except requests.RequestException:
            time.sleep(10 * (a + 1)); continue
        if r.status_code == 200 and r.text.lstrip().startswith("{"):
            j = r.json(); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(j), encoding="utf-8"); return j
        time.sleep(min(15 * (a + 1), 90))   # 429 / 504 / zajęty serwer
    raise RuntimeError(f"Overpass: brak odpowiedzi dla {lon},{lat}")


def _line(geom):
    return LineString([(p["lon"], p["lat"]) for p in geom]) if geom and len(geom) > 1 else None


def _polygon_from_way(geom):
    pts = [(p["lon"], p["lat"]) for p in geom or []]
    if len(pts) >= 4 and pts[0] == pts[-1]:
        return shapely.make_valid(shapely.Polygon(pts))
    return None


def _polygon_from_relation(members):
    outer = [l for m in members if m.get("role") == "outer" and (l := _line(m.get("geometry")))]
    inner = [l for m in members if m.get("role") == "inner" and (l := _line(m.get("geometry")))]
    if not outer:
        return None
    poly = unary_union(list(polygonize(unary_union(outer))))
    if inner:
        poly = poly.difference(unary_union(list(polygonize(unary_union(inner)))))
    return poly if not poly.is_empty else None


def to_layers(j, cfg, crs="EPSG:2180"):
    """JSON Overpass -> (roads, buildings, landuse) w tym samym schemacie co osm.load_*."""
    keys = {v: grp for grp, vals in cfg["landuse_groups"].items() for v in vals}
    roads, bld, lu = [], [], []
    for e in j.get("elements", []):
        t = e.get("tags", {})
        if e["type"] == "way":
            if "highway" in t and (g := _line(e.get("geometry"))):
                roads.append((t["highway"], g))
            poly = _polygon_from_way(e.get("geometry")) if ("building" in t or t.get("landuse") in keys) else None
        elif e["type"] == "relation" and t.get("type") == "multipolygon":
            poly = _polygon_from_relation(e.get("members", [])) if ("building" in t or t.get("landuse") in keys) else None
        else:
            continue
        if poly is None:
            continue
        if "building" in t:
            bld.append(poly)
        if t.get("landuse") in keys:
            lu.append((keys[t["landuse"]], poly))
    R = gpd.GeoDataFrame(roads, columns=["highway", "geometry"], geometry="geometry", crs=4326).to_crs(crs) if roads else gpd.GeoDataFrame({"highway": []}, geometry=[], crs=crs)
    B = gpd.GeoDataFrame(geometry=bld, crs=4326).to_crs(crs)
    L = gpd.GeoDataFrame(lu, columns=["group", "geometry"], geometry="geometry", crs=4326).to_crs(crs) if lu else gpd.GeoDataFrame({"group": []}, geometry=[], crs=crs)
    if len(L):
        L = L.dissolve(by="group").reset_index().explode(index_parts=False).reset_index(drop=True)
    return R, B, L
