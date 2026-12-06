"""Sentinel-5P tropospheric NO2 (3.5 km) as daily mosaics over Poland via Sentinel Hub Process API (CDSE).
Why not STAC download: one OFFL orbit file is ~0.6 GB, 2024 over Lodz = 835 files = ~511 GB. The Process API returns only our bbox (a few kB per day).
Credentials: CDSE_CLIENT_ID / CDSE_CLIENT_SECRET from .env (gitignored) or the environment. Never printed.
Usage (py -X utf8 scripts/13_fetch_s5p_no2.py):  [no flag] dry run, no network | --test one day | --run whole year (resumable)
"""
import argparse, datetime as dt, io, json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request
import numpy as np, tifffile, yaml

TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
PROC_URL = "https://sh.dataspace.copernicus.eu/api/v1/process"
BBOX = [14.0, 48.9, 24.3, 54.95]   # Poland + margin, WGS84 (lon/lat)
STEP = 0.03                        # deg; native pixel ~3.5 x 5.5 km, so this oversamples a little (NEAREST)
W, H = round((BBOX[2] - BBOX[0]) / STEP), round((BBOX[3] - BBOX[1]) / STEP)
EVAL = "//VERSION=3\nfunction setup(){return{input:['NO2','dataMask'],output:{bands:2,sampleType:'FLOAT32'}}}\nfunction evaluatePixel(s){return[s.NO2,s.dataMask]}"
OUT = pathlib.Path("data/raw/s5p_no2")


def load_env(p=".env"):
    if pathlib.Path(p).exists():
        for ln in pathlib.Path(p).read_text(encoding="utf-8").splitlines():
            if "=" in ln and not ln.lstrip().startswith("#"):
                k, v = ln.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"\''))


def token():
    cid, sec = os.environ.get("CDSE_CLIENT_ID", ""), os.environ.get("CDSE_CLIENT_SECRET", "")
    if not cid or not sec: sys.exit("Missing CDSE_CLIENT_ID / CDSE_CLIENT_SECRET (fill in .env).")
    body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid, "client_secret": sec}).encode()
    try: return json.load(urllib.request.urlopen(urllib.request.Request(TOKEN_URL, body, {"Content-Type": "application/x-www-form-urlencoded"}), timeout=60))["access_token"]
    except urllib.error.HTTPError as e: sys.exit(f"Token request failed: HTTP {e.code} (check client id/secret; the secret is shown only once at creation)")


def fetch_day(tok, d):
    req = {"input": {"bounds": {"bbox": BBOX, "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"}},
                     "data": [{"type": "sentinel-5p-l2", "dataFilter": {"timeRange": {"from": f"{d}T00:00:00Z", "to": f"{d}T23:59:59Z"}}, "processing": {"minQa": 75}}]},
           "output": {"width": W, "height": H, "responses": [{"identifier": "default", "format": {"type": "image/tiff"}}]}, "evalscript": EVAL}
    r = urllib.request.Request(PROC_URL, json.dumps(req).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {tok}", "Accept": "image/tiff"})
    return urllib.request.urlopen(r, timeout=120).read()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--test", action="store_true"); ap.add_argument("--run", action="store_true"); a = ap.parse_args()
    year = yaml.safe_load(open("config.yaml", encoding="utf-8"))["year"]
    days = [dt.date(year, 1, 1) + dt.timedelta(i) for i in range(366) if (dt.date(year, 1, 1) + dt.timedelta(i)).year == year]
    px = W * H; pu = max(px / (512 * 512), 0.01) * 2 / 3   # SH PU: 512x512 px x 3 bands = 1 PU; 2 bands out; min 0.01 PU/request (estimate, check dashboard)
    print(f"grid {W}x{H} px, {len(days)} days, ~{pu:.2f} PU/request -> ~{pu * len(days):.0f} PU of 10 000/month free; ~{len(days)} requests (limit 10 000/month, 300/min)")
    if not (a.test or a.run): print("Dry run only. Fill .env, then --test (1 day) before --run."); sys.exit()
    load_env(); tok = token(); OUT.mkdir(parents=True, exist_ok=True); t0 = time.time(); ok = 0
    for d in ([dt.date(year, 7, 15)] if a.test else days):
        f = OUT / f"no2_{d}.tif"
        if f.exists(): continue
        for attempt in range(3):
            try: data = fetch_day(tok, d); break
            except urllib.error.HTTPError as e:
                if e.code == 401: tok = token(); continue
                if e.code == 429: time.sleep(10 * (attempt + 1)); continue
                sys.exit(f"{d}: HTTP {e.code} {e.read()[:300]}")
        else: sys.exit(f"{d}: failed after retries")
        f.write_bytes(data); ok += 1; time.sleep(0.5)
        if a.test:
            arr = tifffile.imread(io.BytesIO(data)); v = arr[..., 0][arr[..., 1] > 0]
            print(f"{d}: shape {arr.shape}, {len(data) / 1e3:.0f} kB, valid px {v.size}/{arr.shape[0] * arr.shape[1]}, NO2 mean {v.mean() if v.size else float('nan'):.2e} mol/m2")
    print(f"done: {ok} new files in {OUT}, {time.time() - t0:.0f} s")
