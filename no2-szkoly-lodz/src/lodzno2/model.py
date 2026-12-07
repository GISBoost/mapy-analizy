"""Model LUR / Random Forest: cechy, blokowa walidacja przestrzenna, przedział niepewności (z reszt CV), narażenie szkół."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

DIST_CAP = 1000.0   # m; zapytania Overpass sięgają 1,1 km, więc odległości > 1 km są cenzurowane tak samo dla stacji i siatki
DROP = ("cell_id", "station_code", "x", "y", "dist_centre")   # dist_centre jest liczone do centrum Łodzi: bez sensu dla stacji w PL


def features(P: pd.DataFrame) -> pd.DataFrame:
    X = P.drop(columns=[c for c in DROP if c in P]).copy()
    for c in [c for c in X if c.startswith("dist_road_")]:
        X[c] = X[c].fillna(DIST_CAP).clip(upper=DIST_CAP)
    # w OSM łódzkie arterie to często `secondary`, nie `primary`: klasa pochodna major+secondary
    for c in [c for c in X if c.startswith("road_major_len_")]:
        r = c.rsplit("_", 1)[1]
        X[f"road_arterial_len_{r}"] = X[c] + X[f"road_secondary_len_{r}"]
    X["dist_road_arterial"] = X[["dist_road_major", "dist_road_secondary"]].min(axis=1)
    return X


def new_rf(seed=0, n=400):
    return RandomForestRegressor(n_estimators=n, min_samples_leaf=2, max_features=0.5, n_jobs=-1, random_state=seed)


def block_folds(x, y, k=5, block_m=60_000, seed=0):
    """Przydział do foldów po blokach przestrzennych block_m x block_m (stacje z jednego bloku zawsze razem)."""
    b = pd.Series(list(zip(np.floor(np.asarray(x) / block_m).astype(int), np.floor(np.asarray(y) / block_m).astype(int))))
    ub = b.unique(); rng = np.random.default_rng(seed); perm = rng.permutation(len(ub))
    fold_of = {u: perm[i] % k for i, u in enumerate(ub)}
    return b.map(fold_of).to_numpy()


def metrics(obs, pred):
    obs, pred = np.asarray(obs, float), np.asarray(pred, float)
    res = pred - obs; rmse = float(np.sqrt(np.mean(res ** 2)))
    ss = np.sum((obs - obs.mean()) ** 2)
    return {"n": len(obs), "RMSE": rmse, "MAE": float(np.mean(np.abs(res))), "R2": float(1 - np.sum(res ** 2) / ss) if ss > 0 else np.nan,
            "%RMSE": 100 * rmse / float(obs.mean()), "bias": float(res.mean())}


def cv_predict(X, y, folds, seed=0):
    """Predykcje out-of-fold dla zadanego przydziału foldów."""
    oof = np.full(len(y), np.nan)
    for f in np.unique(folds):
        tr, te = folds != f, folds == f
        oof[te] = new_rf(seed).fit(X[tr], y[tr]).predict(X[te])
    return oof


def residual_correction(xy_t, xy_s, res_s, h=60_000.0, shrink=0.5):
    """Method v3: Gaussian-kernel mean of source-station residuals (pred - obs) at target points; subtract it from the RF prediction.
    `shrink` (pseudo-weight of a zero residual) pulls the correction towards 0 where source stations are few or far."""
    xy_t, xy_s = np.asarray(xy_t, float), np.asarray(xy_s, float)
    w = np.exp(-((xy_t[:, None, 0] - xy_s[None, :, 0]) ** 2 + (xy_t[:, None, 1] - xy_s[None, :, 1]) ** 2) / h ** 2)
    return (w * np.asarray(res_s, float)).sum(1) / (w.sum(1) + shrink)


def cv_correct(oof, y, xy, folds, src_mask, **kw):
    """Honest CV of the correction: stations of fold k are corrected only with residuals of source stations from other folds."""
    out = np.asarray(oof, float).copy(); res = out - y
    for f in np.unique(folds):
        te = folds == f; s = src_mask & ~te
        out[te] -= residual_correction(xy[te], xy[s], res[s], **kw)
    return out


def interval_halfwidth(abs_res, level=0.8):
    return float(np.quantile(abs_res, level))


def school_exposure(cells: pd.DataFrame, schools_geom, radius: float, cols=("no2", "lo", "hi")):
    """Średnia i maks. predykcji w komórkach, których centroid leży w buforze `radius` od geometrii szkoły.
    cells: x, y + kolumny `cols`; schools_geom: GeoSeries (obrys lub punkt). Zwraca DataFrame indeksowany jak schools_geom."""
    import geopandas as gpd
    pts = gpd.GeoDataFrame(cells[list(cols)], geometry=gpd.points_from_xy(cells.x, cells.y), crs=schools_geom.crs)
    buf = gpd.GeoDataFrame(geometry=schools_geom.buffer(radius).values, index=schools_geom.index, crs=schools_geom.crs)
    j = gpd.sjoin(pts, buf, predicate="within")
    g = j.groupby("index_right")[list(cols)]
    out = g.mean().add_suffix(f"_mean_{int(radius)}").join(g.max().add_suffix(f"_max_{int(radius)}"))
    return out.reindex(schools_geom.index)
