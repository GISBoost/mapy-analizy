"""Granica Łodzi (OSM/Nominatim lub plik) -> siatka 100 m. Wynik: data/interim/grid.gpkg, boundary.gpkg"""
import sys, yaml, geopandas as gpd, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2.grid import make_grid

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
bpath = pathlib.Path("data/raw/lodz_boundary.gpkg")
if not bpath.exists():
    # Granica administracyjna z OSM (Nominatim, relacja miasta Łódź). PRG/GUGiK = alternatywa, patrz SOURCES.md
    import requests, shapely.geometry as sg
    r = requests.get("https://nominatim.openstreetmap.org/lookup",
                     params={"osm_ids": "R2413295", "format": "jsonv2", "polygon_geojson": 1},
                     headers={"User-Agent": "lodz-no2-research/0.1"}, timeout=60)
    r.raise_for_status()
    j = r.json()[0]
    b = gpd.GeoDataFrame({"name": ["Łódź"], "osm_id": [2413295]}, geometry=[sg.shape(j["geojson"])], crs=4326).to_crs(cfg["crs"])
    bpath.parent.mkdir(parents=True, exist_ok=True)
    b.to_file(bpath, driver="GPKG")
b = gpd.read_file(bpath).to_crs(cfg["crs"])
buf = b.copy(); buf["geometry"] = b.buffer(cfg["boundary_buffer_m"])
grid = make_grid(b, cfg["cell_size_m"], cfg["crs"])
pathlib.Path("data/interim").mkdir(parents=True, exist_ok=True)
b.to_file("data/interim/boundary.gpkg", driver="GPKG")
buf.to_file("data/interim/boundary_buffer.gpkg", driver="GPKG")
grid.to_file("data/interim/grid.gpkg", driver="GPKG")
print(f"komórek: {len(grid)} (w granicy: {int(grid.inside.sum())}); powierzchnia miasta km2: {b.area.sum()/1e6:.1f}")
