"""Geocodes SIO institutions that 04 could not match to OSM addresses, via Nominatim (1 request/s, cached).
1) structured search: street + cleaned house number + postcode, Łódź; 2) fallback: institution name, accepted only if
Nominatim returns the same house number. Results must lie inside the Łódź boundary.
Writes data/interim/nominatim_cache.json (raw answers) and data/processed/schools_nominatim.csv (RSPO, x, y, how), read by 04.
Run: py -X utf8 scripts/04b_geocode_nominatim.py  (after 04; then rerun 04 and 06-09)"""
import json, re, time, pathlib, urllib.parse, urllib.request
import pandas as pd, geopandas as gpd
from shapely.geometry import Point

CACHE = pathlib.Path("data/interim/nominatim_cache.json")
cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
UA = {"User-Agent": "lodzno2-research-prototype/0.1 (non-commercial, batch < 100 requests)"}


def query(params):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params | {"format": "jsonv2", "addressdetails": 1, "limit": 3, "countrycodes": "pl"})
    if url not in cache:
        time.sleep(1.1)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            cache[url] = json.load(r)
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    return cache[url]


def clean_nr(nr):
    """'106a bud.B' -> '106a', '4-8' / '32/34' -> '4' / '32', '10abc' / '25 ABC' -> '10' / '25'."""
    m = re.match(r"\s*(\d+)([a-zA-Z]*)", str(nr))
    if not m: return str(nr)
    return m.group(1) + (m.group(2).lower() if len(m.group(2)) == 1 else "")


assert [clean_nr(x) for x in ("106a bud.B", "4-8", "32/34", "10abc", "25 ABC", "54/56 C", "1A", "52G")] == ["106a", "4", "32", "10", "25", "54", "1a", "52g"]


def clean_street(s):
    return re.sub(r"^(ul\.|al\.|pl\.|os\.)\s*", "", str(s)).strip()


city = gpd.read_file("data/interim/boundary.gpkg").to_crs(4326).union_all()
d = pd.read_csv("data/processed/schools_lodz_osm_unmatched.csv" if pathlib.Path("data/processed/schools_lodz_osm_unmatched.csv").exists()
                else "data/processed/schools_lodz_not_geocoded.csv", dtype={"RSPO": str})
d = d.rename(columns={"Nazwa placówki": "name", "Numer domu": "nr", "Kod pocztowy": "kod"})
out = []
for r in d.itertuples():
    nr, hit, how = clean_nr(r.nr), None, None
    if pd.notna(r.Ulica):
        res = query({"street": f"{nr} {clean_street(r.Ulica)}", "city": "Łódź", "postalcode": r.kod})
        if not res:
            res = query({"street": f"{nr} {clean_street(r.Ulica)}", "city": "Łódź"})
        hit, how = (res[0], "nominatim_street") if res else (None, None)
    if hit is None:
        res = query({"q": f"{r.name}, Łódź"})
        res = [x for x in res if clean_nr(x.get("address", {}).get("house_number", "")) == nr]
        hit, how = (res[0], "nominatim_name") if res else (None, None)
    # accept only a house-number hit: our base number must be one of the found ones ('26' in '26/30', '4' in '1/4'); street-only hits are dropped
    found = re.findall(r"\d+", str(hit.get("address", {}).get("house_number", ""))) if hit is not None else []
    if hit is not None and re.match(r"\d+", nr) and re.match(r"\d+", nr).group() not in found:
        hit = None
    if hit is not None and city.contains(Point(float(hit["lon"]), float(hit["lat"]))):
        out.append({"RSPO": r.RSPO, "lon": float(hit["lon"]), "lat": float(hit["lat"]), "how": how, "osm": f"{hit['osm_type']}/{hit['osm_id']}",
                    "found_nr": hit.get("address", {}).get("house_number"), "found_street": hit.get("address", {}).get("road")})
o = pd.DataFrame(out)
g = gpd.GeoSeries(gpd.points_from_xy(o.lon, o.lat, crs=4326)).to_crs(2180)
o["x"], o["y"] = g.x.round(1), g.y.round(1)
o.to_csv("data/processed/schools_nominatim.csv", index=False, encoding="utf-8")
print(f"not geocoded by 04: {len(d)}; Nominatim hits inside Łódź: {len(o)}", o.how.value_counts().to_dict())
print(d.merge(o, on="RSPO", how="left")[["Ulica", "nr", "found_street", "found_nr", "how"]].to_string())
