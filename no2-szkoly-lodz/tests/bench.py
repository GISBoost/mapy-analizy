import sys,time,numpy as np,geopandas as gpd,yaml
sys.path.insert(0,"src")
from shapely import box, linestrings
from lodzno2.grid import make_grid
from lodzno2.predictors import build_predictors
cfg=yaml.safe_load(open("config.yaml", encoding="utf-8"))
b=gpd.GeoDataFrame(geometry=[box(0,0,17000,17000)],crs="EPSG:2180")
g=make_grid(b,100); print("cells",len(g))
rng=np.random.default_rng(0); n=50000
x=rng.uniform(0,17000,n); y=rng.uniform(0,17000,n); a=rng.uniform(0,6.28,n); L=rng.uniform(30,200,n)
lines=linestrings(np.stack([np.column_stack([x,y]),np.column_stack([x+L*np.cos(a),y+L*np.sin(a)])],axis=1))
roads=gpd.GeoDataFrame({"highway":rng.choice(["primary","residential","tertiary"],n)},geometry=lines,crs=g.crs)
bx=rng.uniform(0,16900,20000);by=rng.uniform(0,16900,20000)
bl=gpd.GeoDataFrame(geometry=box(bx,by,bx+15,by+12),crs=g.crs)
u=rng.uniform(0,16000,100)
lu=gpd.GeoDataFrame({"group":rng.choice(["residential","green","industrial"],100)},geometry=box(u,u[::-1],u+800,u[::-1]+800),crs=g.crs)
t=time.time(); p=build_predictors(g,roads,bl,lu,cfg,(8500,8500)); print("cols",p.shape[1],"sec",round(time.time()-t,1),"NaN",int(p.isna().sum().sum()))
