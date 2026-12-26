"""Compact data for the web page: web/homes.json and web/weather.json."""
from pathlib import Path
import json, re
import geopandas as gpd, numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data/raw/phx"; W = ROOT / "web"; W.mkdir(exist_ok=True)
w = pd.read_pickle(RAW / "web.pkl")
ch = lambda v: "~" if np.isnan(v) else chr(33 + min(int(round(v)), 90))  # one character per minute count; ~ = no trip
def enc(a):  # (times, 4): clock, walk, first wait, later wait -> walk, first wait, later wait, ride
    out = []
    for c, wk, w1, w2 in a:
        out.append("~~~~" if np.isnan(c) or c > 200 else "".join(map(ch, (wk, w1, w2, max(c - wk - w1 - w2, 0)))))
    return "".join(out)
bg = w["bg"].copy(); bg["geometry"] = bg.geometry.simplify(60); ll = bg.to_crs(4326)
pt = gpd.GeoSeries(gpd.points_from_xy(*w["home_xy"].T), crs=32612).to_crs(4326); sx = w["stores"][["x", "y"]].values
X = lambda lon: round((lon + 112.5) * 10000); Y = lambda lat: round((33.8 - lat) * 10000)
rows = []
for i in range(len(bg)):
    p = pt.iloc[i]
    if not (-112.45 < p.x < -111.58 and 33.2 < p.y < 33.76): continue
    g = ll.geometry.iloc[i]; g = max(g.geoms, key=lambda q: q.area) if g.geom_type == "MultiPolygon" else g
    ring = [v for x, y in list(g.exterior.coords)[:-1] for v in (X(x), Y(y))]
    s = [[w["stores"].chain[k], round(float(np.hypot(*(sx[k] - w["home_xy"][i])))/1000, 1), *[enc(w["web"][d][i, j]) for d in ("weekday", "saturday", "sunday")]] for j, k in enumerate(w["top"][i])]
    s = [q for q in s if set("".join(q[2:])) != {"~"}]
    rows.append({"n": re.sub(r"\s+", " ", re.sub(r"\b(NB|SB|EB|WB|FS|NS|AT|MB)\b", "", str(w["label"][i]))).strip(), "c": int(w["carfree"][i]), "p": [X(p.x), Y(p.y)], "g": ring, "s": s})
with open(W / "homes.json", "w") as f: f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]")
h = pd.read_parquet(RAW / "hourly_2026.parquet"); q = h.temperature_Quality_Code
h = h[q.isna() | ~q.astype(str).str.strip().isin(["3", "7", "S", "I"])]
t = pd.to_datetime(h.DATE, utc=True).dt.tz_convert("America/Phoenix"); f = pd.to_numeric(h.temperature, errors="coerce")*9/5 + 32
g = f.groupby([t.dt.date, t.dt.hour]).mean().unstack().loc[lambda d: pd.to_datetime(d.index).year == 2026]; mo = pd.to_datetime(g.index).month; out = []
for m in range(1, 13):
    k = g[mo == m]; hot = k.loc[k.max(axis=1).idxmax()]
    out.append({"month": m, "days": len(k), "typical": [round(v) for v in k.median()], "hot_date": str(hot.name), "hot": [round(v) for v in hot.interpolate(limit_direction="both")]})
json.dump(out, open(W / "weather.json", "w"))
print(len(rows), "homes", sum(not r["s"] for r in rows), "without a trip", [(o["month"], o["days"], o["typical"][17], o["hot_date"], max(o["hot"])) for o in out]); print({k: v for k, v in rows[900].items()})
