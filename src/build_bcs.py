"""Data for the Bryan-College Station page: street graph, stores, sample homes, ZIP codes, 2026 weather."""
from pathlib import Path
import json, re
import geopandas as gpd, numpy as np, pandas as pd, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data/raw/bcs"; OUT = ROOT / "bcs"; OUT.mkdir(exist_ok=True)
LON, LAT = -96.50, 30.48; KX, KY = 111320*np.cos(np.radians(30.63)), 110860  # local metres, repeated in the page
xy = lambda g: (np.round((shapely.get_x(g)-LON)*KX), np.round((shapely.get_y(g)-LAT)*KY))
CLASS = {"motorway": 0, "trunk": 1, "primary": 2, "secondary": 3, "tertiary": 4, "residential": 5, "living_street": 5, "unclassified": 5, "service": 6, "unknown": 6}  # else 7: people only

def main():
    s = pd.read_parquet(RAW / "segment.parquet"); s = s[(s.subtype == "road") & (s["class"] != "steps")]
    ll = shapely.from_wkb(s.geometry); N = shapely.length(gpd.GeoSeries(ll, crs=4326).to_crs(32614).values); ids, P, E, names = {}, [], [], {}
    for g, n, con, cl, nm in zip(ll, N, s.connectors, s["class"], s.names):
        if con is None or len(con) < 2: continue
        con = sorted(con, key=lambda c: c["at"]); k = []; name = (nm or {}).get("primary") or ""
        for c in con:
            if c["connector_id"] not in ids: ids[c["connector_id"]] = len(ids); P.append(g.interpolate(c["at"], normalized=True))
            k.append(ids[c["connector_id"]])
            if name: names.setdefault(k[-1], set()).add(name)
        for a in range(len(k)-1):
            if k[a] != k[a+1]: E.append((k[a], k[a+1], max(round((con[a+1]["at"]-con[a]["at"])*n), 1), CLASS.get(cl, 7)))
    e = np.array(E); lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(P),)*2), directed=False)[1]
    big = np.bincount(lab).argmax(); new = np.full(len(P), -1); good = np.flatnonzero(lb := (lab == big)); new[good] = np.arange(len(good))
    e = e[lb[e[:, 0]]]; e[:, 0], e[:, 1] = new[e[:, 0]], new[e[:, 1]]; X, Y = xy(np.array(P)[good]); q = np.c_[X, Y]; tree = cKDTree(q)
    print("nodes", len(good), "edges", len(e), "kept", round(len(good)/len(P), 3))
    cross = {}
    for i, v in names.items():
        if new[i] >= 0 and len(v) > 1:
            v = sorted(v)
            for a in range(len(v)):
                for b in range(a+1, len(v)): cross.setdefault(f"{v[a]} & {v[b]}", int(new[i]))

    d = pd.read_parquet(RAW / "place.parquet"); d["n"] = d.names.map(lambda x: x["primary"] if x else "")
    want = {"H-E-B": r"^h-?e-?b(?: bakery| pharmacy| curbside.*)?$", "Kroger": r"^kroger$", "Walmart": r"^walmart(?: supercenter| neighborhood market)?$", "Target": r"^target$", "ALDI": r"^aldi$",
            "Sprouts": r"^sprouts", "Village Foods": r"^village foods", "Brookshire Brothers": r"^brookshire brothers$", "La Michoacana": r"^la michoacana"}
    d = d[(d.confidence > .9) & ~d.n.str.contains("Foods & Pharmacy")]  # drops a stray Walmart point and a second Village Foods record
    d = d[~d.operating_status.isin(["permanently_closed", "temporarily_closed"])]; st = []
    for c, r in want.items():
        for _, p in d[d.n.str.contains(r, case=False)].sort_values("confidence", ascending=False).iterrows():
            g = shapely.from_wkb(p.geometry); x, y = xy(g)
            if all(np.hypot(x-z["x"], y-z["y"]) > 400 for z in st if z["c"] == c):
                ad = p.addresses[0]["freeform"] if p.addresses is not None and len(p.addresses) else ""
                dist, k = tree.query([x, y]); st.append({"c": c, "a": ad or "", "x": int(x), "y": int(y), "k": int(k), "d": int(dist)}); print("  ", c, "|", p.n, "|", ad, round(p.confidence, 2), int(dist))

    a = pd.read_csv(ROOT / "data/raw/phx/b25044.dat", sep="|", dtype={"GEO_ID": str}, usecols=["GEO_ID", "B25044_E001"]); a = a[a.GEO_ID.str.startswith("1500000US48041")]; a["GEOID"] = a.GEO_ID.str[9:]
    bg = gpd.read_file(f"zip://{RAW/'bg.zip'}", where="COUNTYFP='041'")[["GEOID", "geometry"]].merge(a, on="GEOID").to_crs(4326)
    zc = gpd.read_file(f"zip://{RAW/'zcta.zip'}", bbox=(-96.50, 30.48, -96.15, 30.78)).to_crs(4326)[["ZCTA5CE20", "geometry"]]
    res = np.unique(e[e[:, 3] == 5][:, :2]); pts = gpd.GeoSeries(np.array(P)[good][res], crs=4326); rng = np.random.default_rng(1); H = []
    for r in bg.itertuples():
        c = res[pts.within(r.geometry).values]
        if len(c) and r.B25044_E001 > 0: c = rng.choice(c, min(25, len(c)), replace=False); H += [(int(k), r.B25044_E001/len(c)) for k in c]
    hp = gpd.GeoDataFrame(H, columns=["k", "w"], geometry=np.array(P)[good][[h[0] for h in H]], crs=4326).sjoin(zc, how="left"); hp = hp[~hp.index.duplicated()]
    print("homes", len(hp), "households", round(hp.w.sum())); print(hp.groupby("ZCTA5CE20").w.sum().round().to_string())
    # exact check values for the page's own search
    g = coo_matrix((np.r_[e[:, 2], e[:, 2]].astype(float), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(q),)*2)
    ok = np.isin(e[:, 3], [0, 1], invert=True); f = pd.DataFrame(e[ok][:, :3], columns=["u", "v", "m"]); f[["u", "v"]] = np.sort(f[["u", "v"]].values, 1); f = f.groupby(["u", "v"], as_index=False).m.min()
    g = coo_matrix((f.m.astype(float), (f.u, f.v)), (len(q),)*2).tocsr(); src = [z["k"] for z in st[:4]]; D = dijkstra(g, directed=False, indices=src); tgt = hp.k.values[::97][:25]
    json.dump({"stores": 4, "homes": [int(t) for t in tgt], "m": [[None if np.isinf(D[i, t]) else round(D[i, t]) for t in tgt] for i in range(4)]}, open(RAW / "check.json", "w"))

    h = pd.read_csv(RAW / "ghcnh.psv", sep="|", usecols=["DATE", "temperature", "temperature_Quality_Code"], low_memory=False); qc = h.temperature_Quality_Code
    h = h[qc.isna() | ~qc.astype(str).str.strip().isin(["3", "7", "S", "I"])]; t = pd.to_datetime(h.DATE, utc=True).dt.tz_convert("America/Chicago"); F = pd.to_numeric(h.temperature, errors="coerce")*9/5+32
    w = F.groupby([t.dt.date, t.dt.hour]).mean().unstack().dropna(thresh=20).loc[lambda z: pd.to_datetime(z.index).year == 2026]; hot = w.loc[w.max(axis=1).idxmax()]; jul = w[pd.to_datetime(w.index).month == 7]
    days = {"hot_date": str(hot.name), "hot": [round(v) for v in hot.interpolate(limit_direction="both")], "july": [round(v) for v in jul.median()], "over90": int((w.max(axis=1) > 90).sum()), "last": str(w.index[-1])}; print(days)
    zs = sorted(hp.ZCTA5CE20.dropna().unique())
    out = {"nodes": q.astype(int).ravel().tolist(), "edges": e.ravel().tolist(), "stores": st, "homes": [[int(k), round(w_, 1), zs.index(z) if z in zs else -1] for k, w_, z in zip(hp.k, hp.w, hp.ZCTA5CE20)], "zips": zs, "cross": sorted(cross.items()), "days": days}
    json.dump(out, open(OUT / "town.json", "w"), separators=(",", ":"), ensure_ascii=False); print("crossings", len(cross), "bytes", (OUT / "town.json").stat().st_size)

main()
