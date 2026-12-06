"""Siatka regularna 100 m w EPSG:2180, przycięta do granicy miasta."""
import numpy as np
import geopandas as gpd
from shapely import box


def make_grid(boundary: gpd.GeoDataFrame, cell: float = 100.0, crs: str = "EPSG:2180") -> gpd.GeoDataFrame:
    """Siatka komórek zakotwiczona na wielokrotnościach `cell` (stabilne ID między uruchomieniami).

    Zwraca kolumny: cell_id (ix_iy), x, y (centroid), inside (centroid w granicy), geometry.
    """
    b = boundary.to_crs(crs)
    minx, miny, maxx, maxy = b.total_bounds
    x0 = np.floor(minx / cell) * cell
    y0 = np.floor(miny / cell) * cell
    xs = np.arange(x0, maxx, cell)
    ys = np.arange(y0, maxy, cell)
    xx, yy = np.meshgrid(xs, ys)
    xx, yy = xx.ravel(), yy.ravel()
    geoms = box(xx, yy, xx + cell, yy + cell)
    g = gpd.GeoDataFrame(
        {
            "cell_id": [f"{int(x // cell)}_{int(y // cell)}" for x, y in zip(xx, yy)],
            "x": xx + cell / 2,
            "y": yy + cell / 2,
        },
        geometry=geoms,
        crs=crs,
    )
    union = b.union_all()
    cent = gpd.points_from_xy(g["x"], g["y"], crs=crs)
    g["inside"] = cent.within(union) if hasattr(cent, "within") else False
    ov = g.geometry.intersection(union).area
    g = g[ov > 0].reset_index(drop=True)
    return g
