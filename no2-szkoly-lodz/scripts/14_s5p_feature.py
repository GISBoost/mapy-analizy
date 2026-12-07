"""Annual mean Sentinel-5P tropospheric NO2 (2024 daily mosaics from 13_fetch_s5p_no2.py) sampled at stations and grid cells.
Feature `s5p_no2_umol` = annual mean of valid days (qa>=75) in umol/m2, bilinear sampling. Outputs: data/processed/s5p_stations.parquet, s5p_grid.parquet.
Run: py -X utf8 scripts/14_s5p_feature.py"""
import glob, numpy as np, pandas as pd, tifffile
from pyproj import Transformer
from scipy.ndimage import map_coordinates

BBOX, MIN_DAYS = (14.0, 48.9, 24.3, 54.95), 30
fs = sorted(glob.glob("data/raw/s5p_no2/no2_*.tif"))
s = n = 0
for f in fs:
    a = tifffile.imread(f); m = (a[..., 1] > 0) & np.isfinite(a[..., 0]); s = s + np.where(m, a[..., 0], 0); n = n + m
mean = np.where(n >= MIN_DAYS, s / np.maximum(n, 1), np.nan) * 1e6   # mol/m2 -> umol/m2
np.save("data/processed/s5p_mean_2024.npy", mean)   # annual mean grid (BBOX, north-up), used by 10_export_explainer.py
print(f"{len(fs)} days; valid days/pixel min {int(n.min())} median {int(np.median(n))}; pixels with < {MIN_DAYS} days: {int((n < MIN_DAYS).sum())}")


def sample(lon, lat):
    sx, sy = (BBOX[2] - BBOX[0]) / mean.shape[1], (BBOX[3] - BBOX[1]) / mean.shape[0]   # exact pixel size of the returned grid (~0.03 deg)
    col = (np.asarray(lon) - BBOX[0]) / sx - 0.5; row = (BBOX[3] - np.asarray(lat)) / sy - 0.5   # pixel centres
    return map_coordinates(np.nan_to_num(mean, nan=np.nanmean(mean)), [row, col], order=1, mode="nearest")


st = pd.read_parquet("data/processed/no2_stations_2024.parquet")
pd.DataFrame({"station_code": st.station_code, "s5p_no2_umol": sample(st.lon, st.lat)}).to_parquet("data/processed/s5p_stations.parquet", index=False)
G = pd.read_parquet("data/processed/predictors.parquet")[["cell_id", "x", "y"]]
lon, lat = Transformer.from_crs(2180, 4326, always_xy=True).transform(G.x.to_numpy(), G.y.to_numpy())
G["s5p_no2_umol"] = sample(lon, lat); G[["cell_id", "s5p_no2_umol"]].to_parquet("data/processed/s5p_grid.parquet", index=False)
print("stations: ", st.assign(v=sample(st.lon, st.lat)).v.describe().round(1).to_dict())
print("Lodz grid:", G.s5p_no2_umol.describe().round(1).to_dict(), "| distinct values:", G.s5p_no2_umol.round(3).nunique())
