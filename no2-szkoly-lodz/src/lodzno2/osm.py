"""Wczytanie drogi/budynki/landuse/szkoły z OSM (PBF z Geofabrik lub Overpass) do EPSG:2180."""
import geopandas as gpd


def read_pbf(path, layer, bbox_gdf, crs="EPSG:2180", where=None):
    """Czyta warstwę z PBF przez pyogrio. layer: lines | multipolygons. bbox_gdf: granica (dowolny CRS)."""
    bb = tuple(bbox_gdf.to_crs(4326).total_bounds)
    g = gpd.read_file(path, layer=layer, bbox=bb, engine="pyogrio", where=where)
    return g.to_crs(crs)


def load_roads(pbf, boundary_buf, crs="EPSG:2180"):
    g = read_pbf(pbf, "lines", boundary_buf, crs, where="highway IS NOT NULL")
    return g[["highway", "geometry"]].clip(boundary_buf.to_crs(crs))


def load_buildings(pbf, boundary_buf, crs="EPSG:2180"):
    g = read_pbf(pbf, "multipolygons", boundary_buf, crs, where="building IS NOT NULL")
    g = g[g.geometry.notna()].copy()
    g["geometry"] = g.geometry.make_valid()
    return g[["geometry"]]


def load_landuse(pbf, boundary_buf, cfg, crs="EPSG:2180"):
    g = read_pbf(pbf, "multipolygons", boundary_buf, crs)
    keys = {v: grp for grp, vals in cfg["landuse_groups"].items() for v in vals}
    lu = g["landuse"] if "landuse" in g else None
    nat = g["natural"] if "natural" in g else None
    leis = g["leisure"] if "leisure" in g else None
    val = None
    for col in (lu, leis, nat):
        if col is None:
            continue
        m = col.map(keys)
        val = m if val is None else val.fillna(m)
    g["group"] = val
    g = g[g["group"].notna()].copy()
    g["geometry"] = g.geometry.make_valid()
    # OSM landuse nakłada się: dissolve per grupa, potem rozbicie na części (szybsze próbkowanie)
    g = g[["group", "geometry"]].dissolve(by="group").reset_index()
    return g.explode(index_parts=False).reset_index(drop=True)


def load_schools(pbf, boundary, crs="EPSG:2180"):
    """Szkoły z OSM (amenity=school) jako punkty (centroidy). Docelowo zastąp/uzupełnij RSPO."""
    g = read_pbf(pbf, "multipolygons", boundary, crs, where="amenity = 'school'")
    g["geometry"] = g.geometry.centroid
    return g[[c for c in ("name", "geometry") if c in g]]


def load_layers_around(pbf, lon, lat, cfg, radius=1100, crs="EPSG:2180"):
    """Drogi, budynki, landuse w kole `radius` m wokół punktu (WGS84) z lokalnego PBF - to samo co dla siatki, tylko lokalnie.
    Jeden odczyt warstwy multipolygons dla budynków i landuse."""
    import pyproj
    from shapely.geometry import Point
    x, y = pyproj.Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat)
    disc = gpd.GeoDataFrame(geometry=[Point(x, y).buffer(radius + 50)], crs=crs)
    roads = read_pbf(pbf, "lines", disc, crs, where="highway IS NOT NULL")[["highway", "geometry"]]
    mp = read_pbf(pbf, "multipolygons", disc, crs)
    mp = mp[mp.geometry.notna()].copy(); mp["geometry"] = mp.geometry.make_valid()
    bld = mp[mp["building"].notna()][["geometry"]]
    keys = {v: grp for grp, vals in cfg["landuse_groups"].items() for v in vals}
    val = None
    for col in ("landuse", "leisure", "natural"):
        if col in mp:
            m = mp[col].map(keys); val = m if val is None else val.fillna(m)
    lu = mp.assign(group=val)[val.notna()][["group", "geometry"]]
    if len(lu):
        lu = lu.dissolve(by="group").reset_index().explode(index_parts=False).reset_index(drop=True)
    return roads, bld, lu
