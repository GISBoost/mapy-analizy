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
