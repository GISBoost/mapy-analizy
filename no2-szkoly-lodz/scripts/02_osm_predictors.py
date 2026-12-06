"""OSM (PBF) -> predyktory na siatce + szkoły. Wejście: data/raw/lodzkie-latest.osm.pbf"""
import sys, yaml, geopandas as gpd, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2 import osm
from lodzno2.predictors import build_predictors

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
pbf = "data/raw/lodzkie-latest.osm.pbf"
bb = gpd.read_file("data/interim/boundary_buffer.gpkg")
b = gpd.read_file("data/interim/boundary.gpkg")
grid = gpd.read_file("data/interim/grid.gpkg")
roads = osm.load_roads(pbf, bb); bl = osm.load_buildings(pbf, bb); lu = osm.load_landuse(pbf, bb, cfg)
schools = osm.load_schools(pbf, b)
# Centrum: skrzyżowanie Piotrkowskiej/Mickiewicza ~ Plac Wolności; dostrój lub zastąp centroidem Śródmieścia
from shapely.geometry import Point
import pyproj
cx, cy = pyproj.Transformer.from_crs(4326, cfg["crs"], always_xy=True).transform(19.4553, 51.7592)
pred = build_predictors(grid, roads, bl, lu, cfg, centre_xy=(cx, cy))
pred.to_parquet("data/processed/predictors.parquet")
schools.to_file("data/interim/schools_osm.gpkg", driver="GPKG")
print(pred.shape, "szkół OSM:", len(schools))
