import sys, pathlib, numpy as np, pandas as pd, geopandas as gpd, yaml
from shapely.geometry import LineString, box
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from lodzno2.grid import make_grid
from lodzno2.predictors import build_predictors
from lodzno2 import stations as S

CFG = yaml.safe_load(open(pathlib.Path(__file__).resolve().parents[1] / "config.yaml", encoding="utf-8"))
BOUND = gpd.GeoDataFrame(geometry=[box(500000, 500000, 501000, 501000)], crs="EPSG:2180")


def test_grid_counts_and_alignment():
    g = make_grid(BOUND, 100)
    assert len(g) == 100 and g.inside.all()
    assert np.allclose(g.area, 1e4) and (g.x % 100 == 50).all()


def test_road_length_exact():
    g = make_grid(BOUND, 100)
    road = gpd.GeoDataFrame({"highway": ["primary"]}, geometry=[LineString([(500000, 500550), (501000, 500550)])], crs="EPSG:2180")
    bl = gpd.GeoDataFrame(geometry=[box(500500, 500500, 500600, 500600)], crs="EPSG:2180")
    lu = gpd.GeoDataFrame({"group": ["green"]}, geometry=[box(500000, 500000, 501000, 501000)], crs="EPSG:2180")
    p = build_predictors(g, road, bl, lu, CFG, centre_xy=(500500, 500500)).set_index("cell_id")
    c = p.loc["5005_5005"]  # centroid (500550, 500550) leży na drodze
    assert abs(c["road_major_len_100"] - 200) < 10      # średnica koła r=100
    assert c["dist_road_major"] < 1e-6
    assert p.loc["5000_5000", "road_major_len_25"] == 0
    assert c["lu_green_300"] > 0.99 or c["lu_green_300"] > 0.9
    assert 0.2 < c["bldg_share_100"] <= 0.36              # budynek 100x100 m w kole r=100 (π·r²≈31416)


def test_annual_mean_coverage():
    t = pd.date_range("2024-01-01", "2024-12-31 23:00", freq="h")
    d = pd.concat([pd.DataFrame({"station": "A", "time": t, "no2": 20.0}),
                   pd.DataFrame({"station": "B", "time": t[:4000], "no2": 40.0})])
    r = S.annual_mean_from_hourly(d, year=2024).set_index("station")
    assert r.loc["A", "ok"] and abs(r.loc["A", "no2_mean"] - 20) < 1e-9 and not r.loc["B", "ok"]


def test_school_address_matching():
    from lodzno2.schools import street_key, house_variants, build_address_index, match_address
    assert street_key("ul. dr. Adama Próchnika") == street_key("Doktora Adama Próchnika") == "prochnika"
    assert street_key("Aleja Marszałka Józefa Piłsudskiego") == street_key("al. Piłsudskiego") == "pilsudskiego"
    assert house_variants("70/72") == ["70/72", "70", "72"] and house_variants("7A ") == ["7a"]
    addr = pd.DataFrame({"street": ["Piotrkowska", "Piotrkowska"], "housenumber": ["10", "10"], "postcode": ["90-001", "90-002"],
                         "kind": ["point", "poly"], "idx": [0, 1]})
    r, how = match_address(build_address_index(addr), "ul. Piotrkowska", "10/3", "90-002")
    assert r.idx == 1 and how.startswith("wariant_numeru")
    assert match_address(build_address_index(addr), "ul. Nieznana", "1")[0] is None
