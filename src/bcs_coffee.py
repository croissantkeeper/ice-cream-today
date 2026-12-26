"""Adds coffee shops to bcs/town.json. Run after build_bcs.py; same places file, same coordinates."""
from pathlib import Path
import json, re
import numpy as np, pandas as pd, shapely
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]; T = ROOT / "bcs/town.json"
LON, LAT = -96.50, 30.48; KX, KY = 111320*np.cos(np.radians(30.63)), 110860
# Listed as coffee shops, but the name says otherwise or we could not tell what they are
SKIP = r"hash house|fluff tea|el toro|carport|terrazzo|wine bar"
town = json.loads(T.read_text()); tree = cKDTree(np.array(town["nodes"]).reshape(-1, 2))
d = pd.read_parquet(ROOT / "data/raw/bcs/place.parquet"); d["n"] = d.names.map(lambda x: x["primary"] if x else "")
d = d[(d.basic_category == "coffee_shop") & (d.confidence > .9) & ~d.operating_status.isin(["permanently_closed", "temporarily_closed"]) & ~d.n.str.contains(SKIP, case=False)]
out = []
for p in d.sort_values("confidence", ascending=False).itertuples():
    g = shapely.from_wkb(p.geometry); x, y = round((g.x-LON)*KX), round((g.y-LAT)*KY)
    n = re.sub(r"^starbucks.*", "Starbucks", p.n, flags=re.I); n = n.title() if n.isupper() and len(n) > 4 else n
    n = {"Harvest Coffee": "Harvest Coffee Bar", "Dutch Bros Coffee": "Dutch Bros", "What's the Buzz Coffee Co.": "What's the Buzz", "What's the Buzz Coffee Co": "What's the Buzz"}.get(n, n)
    a = (p.addresses[0]["freeform"] or "") if p.addresses is not None and len(p.addresses) else ""; a = a.title() if a.isupper() else a
    if n == "Starbucks" and a == "709 University Dr E" and x > 17000: continue  # second record at another shop's address
    if any(z["c"] == n and np.hypot(x-z["x"], y-z["y"]) < 250 for z in out): continue
    dist, k = tree.query([x, y])
    if dist > 200: print("far from streets:", n, round(dist)); continue
    out.append({"c": n, "a": a, "x": x, "y": y, "k": int(k), "d": int(dist)})
town["coffee"] = sorted(out, key=lambda z: (z["c"], z["a"]))
T.write_text(json.dumps(town, separators=(",", ":"), ensure_ascii=False)); print(len(out)); print("\n".join(f'{z["c"]} | {z["a"]} | {z["x"]},{z["y"]}' for z in town["coffee"]))
