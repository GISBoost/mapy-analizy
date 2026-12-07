"""Szkoły Łodzi: wykaz SIO 30.09.2024 (data.gov.pl) + geokodowanie adresów przez adresy OSM -> data/processed/schools_lodz.gpkg"""
import sys, pathlib, pandas as pd, geopandas as gpd, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2.schools import parse_tags, build_address_index, match_address

SIO = "data/raw/rspo/wykaz_sio_2024-09-30.xlsx"
d = pd.read_excel(SIO)
d = d[d.idTerytGmina.astype(str).str.startswith("1061011")].copy()   # m. Łódź

def category(r):
    t = str(r["Typ podmiotu"]).lower()
    if not r["Czy szkoła"] == 1: return "inna_placowka"
    if "przedszkol" in t: return "przedszkole"
    if "podstawowa" in t and "branż" not in t: return "podstawowa"
    if "specjaln" in t or "ośrodek" in t: return "specjalna"
    if any(k in t for k in ("liceum", "technikum", "branż", "policealna", "muzyczna", "plastycznych", "zespół", "centrum")): return "ponadpodstawowa_lub_zespol"
    return "inna_szkola"
d["category"] = d.apply(category, axis=1)

def addr_table(path, kind):
    g = gpd.read_file(path).to_crs(2180)
    t = g.other_tags.map(parse_tags)
    out = pd.DataFrame({"street": t.map(lambda x: x.get("addr:street")), "housenumber": t.map(lambda x: x.get("addr:housenumber")),
                        "postcode": t.map(lambda x: x.get("addr:postcode")), "kind": kind, "idx": np.arange(len(g))})
    out = out.dropna(subset=["street", "housenumber"])
    out["geometry"] = g.geometry.values[out.idx.values]
    return out
A = pd.concat([addr_table("data/interim/osm_addr_polys.gpkg", "poly"), addr_table("data/interim/osm_addr_points.gpkg", "point")], ignore_index=True)
city = gpd.read_file("data/interim/boundary.gpkg").union_all()   # adresy tylko w granicy: nazwy ulic powtarzają się w gminach ościennych
A = A[gpd.GeoSeries(A.geometry.values, crs=2180).representative_point().within(city).values]
ix = build_address_index(A)

rows = []
for ul, nr, kod in zip(d["Ulica"], d["Numer domu"], d["Kod pocztowy"]):
    m, how = match_address(ix, ul, nr, kod)
    rows.append((m.geometry if m is not None else None, m.kind if m is not None else None, how))
d["geom_src"] = [x[0] for x in rows]; d["match_kind"] = [x[1] for x in rows]; d["match_how"] = [x[2] for x in rows]
d["footprint"] = [g if k == "poly" else None for g, k in zip(d.geom_src, d.match_kind)]
d["geometry"] = [g.centroid if g is not None else None for g in d.geom_src]

keep = ["RSPO", "Nazwa placówki", "Typ podmiotu", "category", "Czy szkoła", "Publiczność", "ucz_ogolem", "Ulica", "Numer domu", "Kod pocztowy",
        "Miejscowość", "match_kind", "match_how"]
d[d.geometry.isna()][keep].to_csv("data/processed/schools_lodz_osm_unmatched.csv", index=False, encoding="utf-8")   # input of 04b
# fallback: Nominatim house-number hits from 04b (point only, no building footprint)
NOM = pathlib.Path("data/processed/schools_nominatim.csv")
if NOM.exists():
    from shapely.geometry import Point
    nom = pd.read_csv(NOM, dtype={"RSPO": str}).set_index("RSPO")
    for i in d.index[d.geometry.isna() & d.RSPO.astype(str).isin(nom.index)]:
        n = nom.loc[str(d.at[i, "RSPO"])]
        d.at[i, "geometry"] = Point(n.x, n.y); d.at[i, "match_kind"] = "nominatim"; d.at[i, "match_how"] = n.how
ok = gpd.GeoDataFrame(d[d.geometry.notna()][keep + ["geometry"]], geometry="geometry", crs=2180)
ok.to_file("data/processed/schools_lodz.gpkg", layer="schools", driver="GPKG")
fp = gpd.GeoDataFrame(d[d.footprint.notna()][["RSPO"]].assign(geometry=d.footprint[d.footprint.notna()]), geometry="geometry", crs=2180)
fp.to_file("data/processed/schools_lodz.gpkg", layer="footprints", driver="GPKG")
d[d.geometry.isna()][keep].to_csv("data/processed/schools_lodz_not_geocoded.csv", index=False, encoding="utf-8")
print(f"placówek SIO Łódź: {len(d)}; zgeokodowane: {len(ok)}; z obrysem budynku: {len(fp)}; bez współrzędnych: {int(d.geometry.isna().sum())}")
print(d.groupby("category").agg(n=("RSPO", "size"), geokod=("geometry", lambda s: int(s.notna().sum())), uczniowie=("ucz_ogolem", "sum")).to_string())
print(d.match_how.str.replace(r"_\d+kand", "_N", regex=True).value_counts().to_string())
