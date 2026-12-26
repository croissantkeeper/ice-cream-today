"""Bus timetables for the Bryan-College Station page: Aggie Spirit and Brazos Transit District GTFS -> bcs/bus.json.
Run after build_bcs.py and bcs_coffee.py. Get the feeds first:
  curl -L -o data/raw/bcs/tamu_gtfs.zip https://transport.tamu.edu/webFS/gtfs/google_transit.zip
  curl -L -o data/raw/bcs/btd_gtfs.zip https://www.btd.org/2025btdgtfs/
python3 src/bcs_bus.py 20261226   (first day to keep)"""
from pathlib import Path
import json, sys, zipfile
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data/raw/bcs"; FROM = sys.argv[1] if len(sys.argv) > 1 else "20261226"
LON, LAT = -96.50, 30.48; KX, KY = 111320*np.cos(np.radians(30.63)), 110860
WALK, CHANGE = 1000, 300  # metres along streets: shop to stop, and between stops when changing
read = lambda f, n: pd.read_csv(zipfile.ZipFile(RAW / f).open(n), dtype=str)
mins = lambda s: s.str.split(":").map(lambda q: int(q[0])*60+int(q[1])+int(q[2])/60)

def feed(f, tag, keep):
    r = read(f, "routes.txt"); r = r[r.route_long_name.map(keep)]; t = read(f, "trips.txt").merge(r[["route_id"]]); s = read(f, "stop_times.txt"); s = s[s.trip_id.isin(t.trip_id)].copy()
    s["t"] = mins(s.departure_time); s["q"] = s.stop_sequence.astype(int); s = s.sort_values(["trip_id", "q"]); x = read(f, "calendar_dates.txt"); days = {}
    names = zipfile.ZipFile(RAW / f).namelist()
    if "calendar.txt" in names:
        for c in read(f, "calendar.txt").itertuples():
            for d in pd.date_range(max(c.start_date, FROM), min(c.end_date, "20270630")):
                if getattr(c, d.day_name().lower()) == "1": days.setdefault(d.strftime("%Y%m%d"), set()).add(c.service_id)
    for c in x[x.date >= FROM].itertuples():
        g = days.setdefault(c.date, set()); g.add(c.service_id) if c.exception_type == "1" else g.discard(c.service_id)
    p = read(f, "stops.txt"); return r, t, s, days, p[p.stop_id.isin(s.stop_id)], tag

def main():
    town = json.loads((ROOT / "bcs/town.json").read_text()); xy = np.array(town["nodes"]).reshape(-1, 2); tree = cKDTree(xy); e = np.array(town["edges"]).reshape(-1, 4)
    e = e[e[:, 3] > 1]; f = pd.DataFrame(e[:, :3], columns=["u", "v", "m"]); f[["u", "v"]] = np.sort(f[["u", "v"]].values, 1); f = f.groupby(["u", "v"], as_index=False).m.min()
    g = coo_matrix((f.m.astype(float), (f.u, f.v)), (len(xy),)*2).tocsr()
    stops, routes, pats, prof, trips, svc, days = [], [], {}, {}, [], {}, {}
    for r, t, s, dd, p, tag in [feed("tamu_gtfs.zip", "A", lambda n: True), feed("btd_gtfs.zip", "B", lambda n: n.startswith("Bryan"))]:
        si = {}
        for q in p.itertuples():
            x, y = round((float(q.stop_lon)-LON)*KX), round((float(q.stop_lat)-LAT)*KY); d, k = tree.query([x, y])
            if d > 150: print("stop off the map:", tag, q.stop_name, round(d)); continue
            si[q.stop_id] = len(stops); stops.append([q.stop_name.strip(), x, y, int(k), int(d)])
        ri = {}
        for q in r.itertuples():
            ri[q.route_id] = len(routes); n = q.route_short_name if tag == "A" else q.route_long_name.split("-")[2]
            routes.append([n, "#"+q.route_color, "Aggie Spirit" if tag == "A" else "Brazos Transit"])
        used = {z for v in dd.values() for z in v}; t = t[t.service_id.isin(used)].set_index("trip_id")
        for i, h in s[s.trip_id.isin(t.index)].groupby("trip_id", sort=False):
            h = h[h.stop_id.isin(si)]; a = np.floor(h.t.values+1e-6).astype(int)
            if len(h) < 2: continue
            q = t.loc[i]; board = "".join(h.pickup_type.fillna("0").map(lambda v: "0" if v == "1" else "1")); off = "".join(h.drop_off_type.fillna("0").map(lambda v: "0" if v == "1" else "1"))
            key = (ri[q.route_id], tuple(si[z] for z in h.stop_id), board, off); pi = pats.setdefault(key, len(pats)); o = prof.setdefault(tuple(int(v) for v in a-a[0]), len(prof))
            trips.append((svc.setdefault(q.service_id, len(svc)), pi, o, int(a[0])))
        for d, v in dd.items(): days.setdefault(d, []).extend(svc[z] for z in v if z in svc)
    trips = sorted(set(trips)); by = [[] for _ in svc]; [by[a].extend((b, c, d)) for a, b, c, d in trips]
    sn = np.array([z[3] for z in stops]); near = {}
    for kind in ("stores", "coffee"):
        D = dijkstra(g, directed=False, indices=[z["k"] for z in town[kind]], limit=WALK)
        near[kind] = [[[int(j), int(D[i, sn[j]]+z["d"]+stops[j][4])] for j in np.flatnonzero(D[i, sn]+z["d"] <= WALK)] for i, z in enumerate(town[kind])]
    D = dijkstra(g, directed=False, indices=sn, limit=CHANGE); foot = [[[int(j), int(D[i, sn[j]])] for j in np.flatnonzero(D[i, sn] <= CHANGE) if j != i] for i in range(len(sn))]
    size = {d: sum(len(by[v])//3 for v in days[d]) for d in days}; wk = lambda w: max((d for d in days if pd.Timestamp(d).dayofweek in w and d > "20270119"), key=lambda d: size[d])
    out = {"stops": stops, "routes": routes, "patterns": [[a, list(b), c, d] for a, b, c, d in pats], "profiles": [list(v) for v in prof], "services": by, "days": dict(sorted((d, v) for d, v in days.items() if v)), "near": near, "foot": foot,
           "class": wk((0, 1, 2, 3)), "weekend": wk((5, 6)), "from": FROM, "to": "20270511"}
    (ROOT / "bcs/bus.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print("stops", len(stops), "routes", len(routes), "patterns", len(pats), "profiles", len(prof), "trips", len(trips), "bytes", (ROOT / "bcs/bus.json").stat().st_size, "class day", out["class"], "weekend", out["weekend"])
    for k in near: print(k, "with a stop in reach:", sum(1 for v in near[k] if v), "of", len(near[k])); print("  none:", [town[k][i]["c"]+" "+town[k][i]["a"] for i, v in enumerate(near[k]) if not v])
    print("days without buses, first month:", [d.strftime("%m-%d") for d in pd.date_range(FROM, periods=21) if d.strftime("%Y%m%d") not in out["days"]])

main()
