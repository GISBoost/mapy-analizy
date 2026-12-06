"""Predyktory LUR dla centroidów komórek: długość dróg, powierzchnia zabudowy, landuse w buforach."""
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from shapely import STRtree
from scipy.spatial import cKDTree


def _centroids(grid) -> np.ndarray:
    """Dowolna tabela z kolumnami x, y (EPSG:2180): komórki siatki albo stacje."""
    return shapely.points(grid["x"].to_numpy(), grid["y"].to_numpy())


STEP = 10.0  # m, odstęp próbkowania; błąd długości/powierzchni <~1% dla buforów >=25 m


def _line_samples(lines: gpd.GeoSeries, step=STEP) -> np.ndarray:
    """Punkty co `step` m wzdłuż linii (środki odcinków), każdy reprezentuje `step` m drogi."""
    seg = shapely.segmentize(lines.to_numpy(), step)
    out = []
    for g in seg:
        for part in getattr(g, "geoms", [g]):
            c = np.asarray(part.coords)
            if len(c) > 1:
                out.append((c[:-1] + c[1:]) / 2)
    return np.vstack(out) if out else np.empty((0, 2))


def _poly_samples(polys: gpd.GeoSeries, step=STEP) -> np.ndarray:
    """Punkty rastra `step` x `step` leżące wewnątrz poligonów (każdy = step^2 m2)."""
    pts = []
    for g in polys.to_numpy():
        if g is None or g.is_empty:
            continue
        shapely.prepare(g)
        minx, miny, maxx, maxy = g.bounds
        xs = np.arange(np.floor(minx / step) * step + step / 2, maxx, step)
        ys = np.arange(np.floor(miny / step) * step + step / 2, maxy, step)
        if len(xs) == 0 or len(ys) == 0:
            continue
        xx, yy = np.meshgrid(xs, ys)
        p = shapely.points(xx.ravel(), yy.ravel())
        m = shapely.contains(g, p)
        if m.any():
            pts.append(np.column_stack([xx.ravel()[m], yy.ravel()[m]]))
    return np.vstack(pts) if pts else np.empty((0, 2))


def _counts(points: np.ndarray, samples: np.ndarray, radii) -> dict:
    xy = shapely.get_coordinates(points)
    if len(samples) == 0:
        return {r: np.zeros(len(xy)) for r in radii}
    tree = cKDTree(samples)
    return {r: tree.query_ball_point(xy, r, return_length=True).astype(float) for r in radii}


def length_in_buffers(points: np.ndarray, lines: gpd.GeoSeries, radii) -> dict:
    """Długość linii [m] w kole o promieniu r wokół punktu (próbkowanie co STEP m)."""
    c = _counts(points, _line_samples(lines), radii)
    return {r: v * STEP for r, v in c.items()}


def area_share_in_buffers(points: np.ndarray, polys: gpd.GeoSeries, radii) -> dict:
    """Udział powierzchni poligonów w kole o promieniu r (poligony powinny być rozłączne lub zdissolvowane)."""
    c = _counts(points, _poly_samples(polys), radii)
    return {r: np.clip(v * STEP * STEP / (np.pi * r * r), 0, 1) for r, v in c.items()}


def min_distance(points: np.ndarray, geoms: gpd.GeoSeries) -> np.ndarray:
    tree = STRtree(geoms.to_numpy())
    idx = tree.nearest(points)
    return shapely.distance(points, geoms.to_numpy()[idx])


def build_predictors(points, roads, buildings, landuse, cfg, centre_xy=None, id_col="cell_id") -> pd.DataFrame:
    """points: tabela z kolumnami id_col, x, y (EPSG:2180) - komórki siatki lub stacje.
    roads: kolumna `highway`; buildings: poligony; landuse: kolumna `group` (residential/industrial/green)."""
    grid = points
    pts = _centroids(grid)
    radii = cfg["buffers_m"]
    df = pd.DataFrame({id_col: grid[id_col].values, "x": grid["x"].values, "y": grid["y"].values})

    for name, classes in cfg["road_classes"].items():
        sub = roads[roads["highway"].isin(classes)]
        if len(sub):
            res = length_in_buffers(pts, sub.geometry, radii)
            dist = min_distance(pts, sub.geometry)
        else:
            res = {r: np.zeros(len(pts)) for r in radii}
            dist = np.full(len(pts), np.nan)
        for r in radii:
            df[f"road_{name}_len_{r}"] = res[r]
        df[f"dist_road_{name}"] = dist

    if len(buildings):
        res = area_share_in_buffers(pts, buildings.geometry, [r for r in radii if r >= 50])
        for r, v in res.items():
            df[f"bldg_share_{r}"] = v

    for grp in cfg["landuse_groups"]:
        sub = landuse[landuse["group"] == grp] if len(landuse) else landuse
        rs = [r for r in radii if r >= 300]
        res = area_share_in_buffers(pts, sub.geometry, rs) if len(sub) else {r: np.zeros(len(pts)) for r in rs}
        for r in rs:
            df[f"lu_{grp}_{r}"] = res[r]

    if centre_xy is not None:
        df["dist_centre"] = np.hypot(df["x"] - centre_xy[0], df["y"] - centre_xy[1])
    return df
