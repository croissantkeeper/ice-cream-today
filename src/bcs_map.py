"""Map backdrop for the Bryan-College Station page: bcs/map.json with campus, parks, water, road names and landmarks. Run after bcs_base.py."""
from pathlib import Path
import json, re
import geopandas as gpd, numpy as np, pandas as pd, shapely
from shapely.ops import linemerge
ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT/"data/raw/bcs"; LON, LAT = -96.50, 30.48; KX, KY = 111320*np.cos(np.radians(30.63)), 110860
loc = lambda g: shapely.transform(g, lambda p: np.c_[(p[:, 0]-LON)*KX, (p[:, 1]-LAT)*KY]); box = shapely.box(0, 0, 32000, 30000)
nm = lambda d: d.names.map(lambda x: x["primary"] if x else "")
areas = []
def add(kind, d, least, tol):
    for g, n in zip(loc(shapely.from_wkb(d.geometry)), nm(d)):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon": continue
            p = shapely.make_valid(p).intersection(box).simplify(tol)
            for q in getattr(p, "geoms", [p]):
                if q.geom_type == "Polygon" and q.area > least: areas.append([kind, n if q.area > 150000 else "", np.round(np.array(q.exterior.coords)).astype(int).ravel().tolist(), round(q.area)])
u = pd.read_parquet(RAW/"land_use.parquet"); w = pd.read_parquet(RAW/"water.parquet")
add(0, u[u["class"] == "university"], 20000, 8); add(1, u[u["class"].isin(["park", "golf_course"])], 8000, 8); add(2, w[w["class"].isin(["lake", "pond", "reservoir", "water", "river"])], 2500, 5)
areas.sort(key=lambda a: (a[0], -a[3])); areas = [a[:3] for a in areas]

def short(n):
    if re.search("Frontage|Feeder|Ramp|Private", n): return ""
    n = re.sub(r"^(North|South) Earl Rudder Freeway.*|^(North|South) (State )?Highway 6.*", "Hwy 6", n); n = re.sub(r"Farm[- ]to[- ]Market Road", "FM", n); n = re.sub(r"(East |West )?State Highway", "Hwy", n)
    for a, b in (("Parkway", "Pkwy"), ("Road", "Rd"), ("Street", "St"), ("Avenue", "Ave"), ("Drive", "Dr"), ("Boulevard", "Blvd"), ("Lane", "Ln"), ("Court", "Ct"), ("Circle", "Cir")): n = re.sub(rf"\b{a}\b", b, n)
    return re.sub(r"^(North|South|East|West) (?=\w+ \w)", lambda m: m[1][0]+" ", n)
C = {"motorway": 0, "trunk": 1, "primary": 2, "secondary": 3, "tertiary": 4, "residential": 5, "unclassified": 5, "living_street": 5}
s = pd.read_parquet(RAW/"segment.parquet"); s["n"] = nm(s).map(short); s = s[s["class"].isin(C) & (s.n != "")]; s["g"] = loc(shapely.from_wkb(s.geometry)); s["c"] = s["class"].map(C); names = []
for n, d in s.groupby("n"):
    c = int(d.c.mode()[0]); m = linemerge([g for g in d.g if g.geom_type == "LineString"]) if len(d) > 1 else d.g.iloc[0]; done = []
    for l in sorted(getattr(m, "geoms", [m]), key=lambda l: -l.length):
        gap = 500 if c > 4 else 700; k = max(1, int(l.length//gap))
        if l.length < 60: continue
        for i in range(k):
            t = (i+.5)*l.length/k; p, a, b = l.interpolate(t), l.interpolate(max(t-40, 0)), l.interpolate(min(t+40, l.length))
            if not box.contains(p) or any((p.x-x)**2+(p.y-y)**2 < (gap*.8)**2 for x, y in done): continue
            done.append((p.x, p.y)); r = np.degrees(np.arctan2(b.y-a.y, b.x-a.x)); r = r-180 if r > 90 else r+180 if r < -90 else r; names.append([n, round(p.x), round(p.y), round(r), c])
names.sort(key=lambda v: v[4])
p = pd.read_parquet(RAW/"place.parquet"); p["n"] = nm(p); marks = []
for label, rx in (("Kyle Field", r"^kyle field$"), ("MSC", r"^memorial student center"), ("Reed Arena", r"^reed arena$"), ("Easterwood Airport", r"^easterwood (airport|field)|^college station.*airport"), ("Blinn College", r"^blinn college"), ("Bush Library", r"^george.*bush.*(library|museum)"), ("Century Square", r"^century square$"), ("Central Park", r"^(stephen c\.? beachy )?central park$")):
    d = p[p.n.str.contains(rx, case=False, regex=True)].sort_values("confidence", ascending=False)
    if len(d): g = loc(shapely.from_wkb(d.geometry.iloc[0])); marks.append([label, round(g.x), round(g.y)]); print(label, "|", d.n.iloc[0], "|", d.confidence.iloc[0], marks[-1])
    else: print("not found:", label)
ad = p.addresses.map(lambda a: (a[0]["freeform"] or "") if a is not None and len(a) else "")
for label, a in (("Post Oak Mall", "1500 Harvey Rd"), ("Downtown Bryan", "101 N Main St")):  # placed by street address
    g = loc(shapely.from_wkb(p[ad == a].geometry)); x, y = np.median(shapely.get_x(g)), np.median(shapely.get_y(g)); marks.append([label, round(x), round(y)]); print(label, len(g), marks[-1])
f = ROOT/"bcs/map.json"; f.write_text(json.dumps({"areas": areas, "names": names, "marks": marks}, separators=(",", ":"), ensure_ascii=False)); print(len(areas), "areas", len(names), "names", f.stat().st_size, "bytes")
