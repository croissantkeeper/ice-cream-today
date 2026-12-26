"""Outdoor minutes on a grocery round trip without a car, one pilot neighbourhood, one hot day.

Trip rule: leave home at time t, reach whichever listed store is quickest door to door,
shop SHOP minutes, go back. Transit is searched with the Connection Scan Algorithm.
Outdoor time = walking + waiting. Riding and shopping count as indoors.
Two waiting assumptions are reported:
  random   go straight to the stop and wait there
  planned  check the timetable, stay indoors, reach the first stop at most BUFFER min early
"""
from pathlib import Path
import argparse, zipfile
import geopandas as gpd, numba as nb, numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "data/processed"
CRS = 32615
CENTER, RADIUS = (-95.325, 29.775), 2000  # Fifth Ward
BOX = 12000            # stops and stores considered, m from centre
SERVICE_DATE = "20260916"  # an ordinary Wednesday in the current timetable
HOT_DAY = "2024-08-21"     # Wednesday; highest daytime heat index of 2024 at Hobby
SPEED = 1.2 * 60       # m/min
MAX_ACCESS, MAX_TRANSFER = 1200, 400  # m
SHOP, BUFFER = 45, 5   # min
DANGER = 103           # NWS "danger" heat index, F
INF = 1e9

@nb.njit(cache=True)
def csa(dep, arr, fs, ts, trip, start, stop_walk, t0, fp_ptr, fp_to, fp_min, ntrip, horizon):
    """Earliest arrival at each stop, with walk / first wait / later wait of that path."""
    n = len(stop_walk)
    at = np.full(n, INF); ride_at = np.full(n, INF); lab = np.zeros((n, 3)); rode = np.zeros(n, nb.boolean)
    for s in range(n):
        if stop_walk[s] < INF:
            at[s] = t0 + stop_walk[s]; lab[s, 0] = stop_walk[s]
    on = np.zeros(ntrip, nb.boolean); tl = np.zeros((ntrip, 3))
    for i in range(start, len(dep)):
        if dep[i] > t0 + horizon: break
        k, a, b = trip[i], fs[i], ts[i]
        if not on[k] and at[a] <= dep[i]:
            on[k] = True
            w = dep[i] - at[a]
            tl[k] = lab[a]
            if rode[a]: tl[k, 2] += w
            else: tl[k, 1] += w
        # Footpaths are relaxed for the best arrival BY VEHICLE at b, even if b was
        # reached earlier on foot: transfer walks are capped, so they do not chain.
        if on[k] and arr[i] < ride_at[b]:
            ride_at[b] = arr[i]
            if arr[i] < at[b]:
                at[b] = arr[i]; lab[b] = tl[k]; rode[b] = True
            for j in range(fp_ptr[b], fp_ptr[b+1]):
                c = fp_to[j]; x = arr[i] + fp_min[j]
                if x < at[c]:
                    at[c] = x; lab[c] = tl[k]; lab[c, 0] += fp_min[j]; rode[c] = True
    return at, lab, rode

def hms(s):
    p = s.str.split(":", expand=True).astype(float)
    return p[0]*60 + p[1] + p[2]/60

class Net:
    def __init__(self, stores_kept=None, access=MAX_ACCESS):
        c = gpd.GeoSeries(gpd.points_from_xy([CENTER[0]], [CENTER[1]]), crs=4326).to_crs(CRS)[0]
        z = np.load(RAW / "walk_graph.npz")
        n = len(z["xy"]); self.nxy = z["xy"]
        m = np.maximum(z["metres"], .1)
        # parallel edges would be summed by coo_matrix: keep the shortest
        e = pd.DataFrame({"u": np.minimum(z["u"], z["v"]), "v": np.maximum(z["u"], z["v"]), "m": m}).groupby(["u", "v"], as_index=False).m.min()
        g = coo_matrix((e.m, (e.u, e.v)), (n, n)).tocsr()
        from scipy.sparse.csgraph import connected_components
        _, lb = connected_components(g, directed=False)
        good = np.flatnonzero(lb == np.bincount(lb).argmax())
        tree = cKDTree(self.nxy[good])
        snap = lambda xy: (lambda d, i: (good[i], d))(*tree.query(xy))

        zf = zipfile.ZipFile(RAW / "gtfs.zip"); rd = lambda f, **k: pd.read_csv(zf.open(f), dtype=str, **k)
        cal, cd = rd("calendar.txt"), rd("calendar_dates.txt")
        wd = pd.Timestamp(SERVICE_DATE).day_name().lower()
        sv = set(cal[(cal[wd] == "1") & (cal.start_date <= SERVICE_DATE) & (cal.end_date >= SERVICE_DATE)].service_id)
        x = cd[cd.date == SERVICE_DATE]
        sv = (sv | set(x[x.exception_type == "1"].service_id)) - set(x[x.exception_type == "2"].service_id)
        tr = rd("trips.txt"); tr = tr[tr.service_id.isin(sv)]
        st = rd("stops.txt")
        p = gpd.GeoSeries(gpd.points_from_xy(st.stop_lon.astype(float), st.stop_lat.astype(float)), crs=4326).to_crs(CRS)
        st["x"], st["y"] = p.x, p.y
        st = st[np.hypot(st.x - c.x, st.y - c.y) < BOX].reset_index(drop=True)
        self.stops = st; sid = pd.Series(st.index, st.stop_id)
        t = rd("stop_times.txt", usecols=lambda k: k in {"trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type"})
        t = t[t.trip_id.isin(set(tr.trip_id)) & t.stop_id.isin(sid.index)].copy()
        t["a"], t["d"], t["q"], t["s"] = hms(t.arrival_time), hms(t.departure_time), t.stop_sequence.astype(int), t.stop_id.map(sid)
        t["k"] = pd.factorize(t.trip_id)[0]
        t = t.sort_values(["k", "q"])
        same = t.k.values[1:] == t.k.values[:-1]
        cn = pd.DataFrame({"dep": t.d.values[:-1], "arr": t.a.values[1:], "f": t.s.values[:-1], "t": t.s.values[1:], "k": t.k.values[1:], "q": t.q.values[:-1]})[same].sort_values(["dep", "arr", "k", "q"])
        self.c = [cn.dep.values, cn.arr.values, cn.f.values.astype(np.int64), cn.t.values.astype(np.int64), cn.k.values.astype(np.int64)]
        self.ntrip = int(t.k.max()) + 1

        gs = pd.read_csv(OUT / "groceries.csv")
        if stores_kept is not None: gs = gs[stores_kept(gs)]
        p = gpd.GeoSeries(gpd.points_from_xy(gs.lon, gs.lat), crs=4326).to_crs(CRS)
        gs["x"], gs["y"] = p.x.values, p.y.values
        self.stores = gs[np.hypot(gs.x - c.x, gs.y - c.y) < BOX - 1500].reset_index(drop=True)

        bg = gpd.read_file(OUT / "block_groups.gpkg").to_crs(CRS)
        bg = bg[(bg.representative_point().distance(c) < RADIUS) & (bg.households > 0)].reset_index(drop=True)
        self.bg = bg
        # homes: up to 12 street junctions per block group, evenly weighted
        rng = np.random.default_rng(0); hs = []
        gp = gpd.GeoSeries(gpd.points_from_xy(*self.nxy[good].T), crs=CRS)
        for i, poly in enumerate(bg.geometry):
            q = good[gp.sindex.query(poly, predicate="contains")]
            q = rng.choice(q, min(12, len(q)), replace=False)
            hs += [(i, v, 1/len(q)) for v in q]
        self.homes = pd.DataFrame(hs, columns=["bg", "node", "w"])

        sn, sd = snap(st[["x", "y"]].values); gn, gd = snap(self.stores[["x", "y"]].values)
        hn = self.homes.node.values
        D = lambda src, lim: dijkstra(g, directed=False, indices=src, limit=lim)
        dh, dg = D(hn, 1700), D(gn, 1700)
        lim = lambda M, L: np.where(M <= L, M / SPEED, INF)
        self.h2s = lim(dh[:, sn] + sd, access)
        self.g2s = lim(dg[:, sn] + sd + gd[:, None], access)
        self.h2g = lim(dh[:, gn] + gd, 1600)
        ptr, to, mi = [0], [], []
        for b in range(0, len(sn), 500):
            M = D(sn[b:b+500], MAX_TRANSFER)[:, sn] + sd + sd[b:b+500, None]
            for r, row in enumerate(M):
                j = np.flatnonzero(row <= MAX_TRANSFER); j = j[j != b + r]
                to += list(j); mi += list(row[j] / SPEED); ptr.append(len(to))
        self.fp = np.array(ptr), np.array(to, dtype=np.int64), np.array(mi)

    def run(self, walk, t0):
        i = np.searchsorted(self.c[0], t0)
        return csa(*self.c, i, walk, t0, *self.fp, self.ntrip, 180.)

def leg(net, walk_from, walk_to, direct, t0, at=None):
    """Quickest of transit and direct walking. walk_to: (targets, stops). Returns target, arrival, parts, first stop use."""
    a, lab, rode = at if at is not None else net.run(walk_from, t0)
    tot = np.where(rode, a, INF) + walk_to
    s = tot.argmin(1); best = tot[np.arange(len(s)), s]
    return s, best, lab, t0 + direct

def outdoor(walk, w1, w2):
    return walk + w1 + w2, walk + min(w1, BUFFER) + w2

def main(net, times, fixed=None):
    """fixed: optional store index per home; otherwise the quickest store at each departure."""
    rows, cache = [], {}
    for h in range(len(net.homes)):
        for t0 in times:
            s, best, lab, dw = leg(net, net.h2s[h], net.g2s, net.h2g[h], t0)
            tot = np.minimum(best, dw); g = int(tot.argmin()) if fixed is None else int(fixed[h])
            if tot[g] >= INF:
                rows.append((h, t0, -1) + (np.nan,)*9); continue
            if dw[g] <= best[g]: o = (dw[g]-t0, 0., 0., 0)
            else: o = (lab[s[g], 0] + net.g2s[g, s[g]], lab[s[g], 1], lab[s[g], 2], 1)
            back = np.ceil((tot[g] + SHOP) / 5) * 5  # 5-min grid so return searches can be shared
            if (g, back) not in cache: cache[g, back] = net.run(net.g2s[g], back)
            s2, b2, lab2, dw2 = leg(net, None, net.h2s[h:h+1], net.h2g[h:h+1, g], back, cache[g, back])
            if min(b2[0], dw2[0]) >= INF:
                rows.append((h, t0, g) + (np.nan,)*9); continue
            if dw2[0] <= b2[0]: r = (dw2[0]-back, 0., 0., 0)
            else: r = (lab2[s2[0], 0] + net.h2s[h, s2[0]], lab2[s2[0], 1], lab2[s2[0], 2], 1)
            rows.append((h, t0, g, *o, *r, min(b2[0], dw2[0]) - t0))
    d = pd.DataFrame(rows, columns=["home", "t0", "store", "o_walk", "o_w1", "o_w2", "o_bus", "r_walk", "r_w1", "r_w2", "r_bus", "total"])
    d["bg"] = net.homes.bg.values[d.home]
    d["weight"] = net.homes.w.values[d.home] * net.bg.carfree.values[d.bg]
    d["walk"] = d.o_walk + d.r_walk
    d["wait_random"] = d.o_w1 + d.o_w2 + d.r_w1 + d.r_w2
    d["wait_planned"] = d.o_w1.clip(upper=BUFFER) + d.o_w2 + d.r_w1.clip(upper=BUFFER) + d.r_w2
    return d

def summary(d, name):
    ok = d.dropna(subset=["total"]); W = lambda c: np.average(ok[c], weights=ok.weight)
    r = {"case": name, "reachable": ok.weight.sum()/d.weight.sum(), "by_transit": np.average((ok.o_bus+ok.r_bus) > 0, weights=ok.weight),
         "total_min": W("total"), "walk": W("walk"), "wait_random": W("wait_random"), "wait_planned": W("wait_planned")}
    r["walk_share_random"] = r["walk"]/(r["walk"]+r["wait_random"]); r["walk_share_planned"] = r["walk"]/(r["walk"]+r["wait_planned"])
    return r

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("case", choices=["main", "fixed", "short_access", "very_short_access", "no_small"]); case = ap.parse_args().case
    net = Net(stores_kept=(lambda g: ~g.chain.isin(["La Michoacana", "Target"])) if case == "no_small" else None,
              access={"short_access": 600, "very_short_access": 400}.get(case, MAX_ACCESS))
    times = np.arange(8*60, 19*60, 15) + 7.
    d = main(net, times)
    if case in ("main", "fixed"):
        usual = d.groupby("home").store.agg(lambda s: s.mode()[0]).values
    if case == "fixed": d = main(net, times, usual)
    d["store_name"] = d.store.map(net.stores.name)
    d.to_parquet(OUT / f"pilot_trips_{case}.parquet")
    pd.DataFrame([summary(d, case)]).to_csv(OUT / f"summary_{case}.csv", index=False)
    print(pd.Series(summary(d, case)).to_string())
