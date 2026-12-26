"""Go / no-go test: from the shop door to the fridge by bus in metro Phoenix, how long?

best   any listed store, whichever gets this home its groceries fastest at that departure
usual  one store per home: the one that is most often its fastest on that kind of day
"clock" starts when leaving the store; "planned" assumes the shopper checks out just in
time, so at most 5 minutes of the first wait count.
"""
from pathlib import Path
from heapq import heappop, heappush
import re, sys, time, zipfile
import geopandas as gpd, numba as nb, numpy as np, pandas as pd, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from model import csa, hms, INF, SPEED, MAX_TRANSFER, BUFFER

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data/raw/phx"; OUT = ROOT / "data/processed"
CRS = 32612
DAYS = {"weekday": "20270113", "saturday": "20270116", "sunday": "20270117"}
TIMES = np.arange(8*60, 21*60 + 1, 20) + 7.
CHAINS = {"Fry's": r"^fry'?s\b", "Safeway": r"^safeway", "Albertsons": r"^albertsons", "Bashas'": r"^bashas", "Food City": r"^food city",
          "Walmart": r"^walmart", "Target": r"^target$", "Sprouts": r"^sprouts", "WinCo": r"^winco", "ALDI": r"^aldi", "Trader Joe's": r"^trader joe",
          "Whole Foods": r"^whole foods", "El Super": r"^el super", "Los Altos": r"^los altos ranch", "Cardenas": r"^cardenas", "AJ's": r"^aj'?s fine",
          "Smart & Final": r"^smart (?:&|and) final", "El Rancho": r"^el rancho market", "Lee Lee": r"^lee lee", "99 Ranch": r"^99 ranch", "H Mart": r"^h mart", "Vallarta": r"^vallarta"}
NOT_STORE = r"fuel|pharmacy|pickup|money|corporate|office|warehouse|plant\b|photo|business|carniceria| inc\."

@nb.njit(parallel=True, cache=True)
def walk_table(ptr, nbr, met, src, slot, nslot, limit):
    """Bounded Dijkstra from each source node; metres to target slots (n_src x n_slot)."""
    out = np.full((len(src), nslot), np.float32(1e9))
    T = nb.get_num_threads(); n = len(ptr) - 1
    for th in nb.prange(T):
        d = np.full(n, 1e9)
        for q in range(th, len(src), T):
            seen = [src[q]]; d[src[q]] = 0.; h = [(0., src[q])]
            while h:
                x, u = heappop(h)
                if x > d[u]: continue
                if slot[u] >= 0: out[q, slot[u]] = x
                for e in range(ptr[u], ptr[u+1]):
                    y = x + met[e]; v = nbr[e]
                    if y <= limit and y < d[v]:
                        if d[v] >= 1e9: seen.append(v)
                        d[v] = y; heappush(h, (y, v))
            for v in seen: d[v] = 1e9
    return out

@nb.njit(parallel=True, cache=True)
def many(dep, arr, fs, ts, trip, starts, walks, t0s, fp, ft, fm, nt):
    n = len(t0s); at = np.empty((n, walks.shape[1])); lab = np.empty((n, walks.shape[1], 3)); rode = np.empty((n, walks.shape[1]), nb.boolean)
    for i in nb.prange(n):
        at[i], lab[i], rode[i] = csa(dep, arr, fs, ts, trip, starts[i], walks[i], t0s[i], fp, ft, fm, nt, 240.)
    return at, lab, rode

def stores():
    d = pd.read_parquet(RAW / "places.parquet"); d["name"] = d.names.map(lambda x: x["primary"] if x else "")
    d = d[d.basic_category.isin({"food_and_beverage_store", "superstore", "department_store", "discount_store"}) & (d.confidence >= .6)
          & ~d.operating_status.isin(["permanently_closed", "temporarily_closed"]) & ~d.name.str.contains(NOT_STORE, case=False)].copy()
    d["chain"] = None
    for k, r in CHAINS.items(): d.loc[d.name.str.contains(r, flags=re.I), "chain"] = k
    d = d.dropna(subset=["chain"]).sort_values("confidence", ascending=False)
    g = gpd.GeoSeries(shapely.from_wkb(d.geometry), index=d.index, crs=4326).to_crs(CRS); d["x"], d["y"] = g.x, g.y
    keep = []
    for _, s in d.groupby("chain"):
        got = np.empty((0, 2))
        for i, p in s[["x", "y"]].iterrows():
            if not len(got) or np.hypot(*(got - p.values.astype(float)).T).min() > 250: got = np.vstack([got, p.values.astype(float)]); keep.append(i)
    return d.loc[keep, ["name", "chain", "x", "y"]].reset_index(drop=True)

def graph():
    s = pd.read_parquet(RAW / "segments.parquet"); s = s[(s.subtype == "road") & ~s["class"].isin(["motorway", "trunk"])]
    geo = gpd.GeoSeries(shapely.from_wkb(s.geometry), crs=4326).to_crs(CRS).values
    ids, U, V, L, seg, pos = {}, [], [], [], [], []; N = shapely.length(geo)
    for i, con in enumerate(s.connectors):
        if con is None or len(con) < 2: continue
        con = sorted(con, key=lambda c: c["at"]); k = []
        for c in con:
            if c["connector_id"] not in ids: ids[c["connector_id"]] = len(ids); seg.append(i); pos.append(c["at"])
            k.append(ids[c["connector_id"]])
        for a in range(len(k)-1): U.append(k[a]); V.append(k[a+1]); L.append(max((con[a+1]["at"]-con[a]["at"])*N[i], .1))
    p = shapely.line_interpolate_point(geo[seg], pos, normalized=True); xy = np.c_[shapely.get_x(p), shapely.get_y(p)]
    e = pd.DataFrame({"u": np.minimum(U, V), "v": np.maximum(U, V), "m": L}).groupby(["u", "v"], as_index=False).m.min(); e = e[e.u != e.v]
    g = coo_matrix((np.r_[e.m, e.m], (np.r_[e.u, e.v], np.r_[e.v, e.u])), (len(xy),)*2).tocsr()
    lb = connected_components(g, directed=False)[1]; good = np.flatnonzero(lb == np.bincount(lb).argmax())
    return g, xy, good

def timetable(date):
    z = zipfile.ZipFile(RAW / "gtfs.zip"); rd = lambda f, c: pd.read_csv(z.open(f), dtype=str, skipinitialspace=True, usecols=c)
    cd = rd("calendar_dates.txt", ["service_id", "date", "exception_type"]); sv = set(cd[(cd.date == date) & (cd.exception_type == "1")].service_id)
    tr = rd("trips.txt", ["service_id", "trip_id"]); tr = set(tr[tr.service_id.isin(sv)].trip_id)
    t = STOP_TIMES[STOP_TIMES.trip_id.isin(tr)].copy()
    t["k"] = pd.factorize(t.trip_id)[0]; t = t.sort_values(["k", "q"]); same = t.k.values[1:] == t.k.values[:-1]
    c = pd.DataFrame({"dep": t.d.values[:-1], "arr": t.a.values[1:], "f": t.s.values[:-1], "t": t.s.values[1:], "k": t.k.values[1:], "q": t.q.values[:-1]})[same].sort_values(["dep", "arr", "k", "q"])
    return (c.dep.values, c.arr.values, c.f.values.astype(np.int64), c.t.values.astype(np.int64), c.k.values.astype(np.int64)), int(t.k.max())+1

if __name__ == "__main__":
    access = float(sys.argv[1]); T = time.time(); say = lambda *a: print(f"[{time.time()-T:.0f}s]", *a, flush=True)
    G, xy, good = graph(); say("graph", len(xy)); tree = cKDTree(xy[good])
    snap = lambda p: (lambda d, i: (good[i], d))(*tree.query(p))
    gs = stores(); say("stores", len(gs))
    z = zipfile.ZipFile(RAW / "gtfs.zip")
    st = pd.read_csv(z.open("stops.txt"), dtype=str, skipinitialspace=True); st = st[st.stop_lat.notna()].reset_index(drop=True)
    p = gpd.GeoSeries(gpd.points_from_xy(st.stop_lon.astype(float), st.stop_lat.astype(float)), crs=4326).to_crs(CRS); sxy = np.c_[p.x, p.y]
    sn, sd = snap(sxy); ok = sd < 300; st, sn, sd = st[ok].reset_index(drop=True), sn[ok], sd[ok]
    STOP_TIMES = pd.read_csv(z.open("stop_times.txt"), dtype=str, skipinitialspace=True, usecols=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"])
    STOP_TIMES["s"] = STOP_TIMES.stop_id.map(pd.Series(st.index, st.stop_id)); STOP_TIMES = STOP_TIMES.dropna(subset=["s", "arrival_time", "departure_time"])
    STOP_TIMES["a"], STOP_TIMES["d"], STOP_TIMES["q"] = hms(STOP_TIMES.arrival_time), hms(STOP_TIMES.departure_time), STOP_TIMES.stop_sequence.astype(int); say("stop_times")

    a = pd.read_csv(RAW / "b25044.dat", sep="|", dtype={"GEO_ID": str}, usecols=["GEO_ID", "B25044_E001", "B25044_E003", "B25044_E010"]); a = a[a.GEO_ID.str.startswith("1500000US04013")]
    a["GEOID"] = a.GEO_ID.str[9:]; a["carfree"] = a.B25044_E003 + a.B25044_E010
    bg = gpd.read_file(f"zip://{RAW/'bg.zip'}", where="COUNTYFP='013'")[["GEOID", "geometry"]].merge(a.rename(columns={"B25044_E001": "households"})[["GEOID", "households", "carfree"]], on="GEOID").to_crs(CRS)
    gp = gpd.GeoSeries(gpd.points_from_xy(*xy[good].T), crs=CRS); rng = np.random.default_rng(0); H = []
    ix = gp.sindex.query(bg.geometry, predicate="contains"); by = pd.Series(ix[1]).groupby(ix[0]).apply(np.array)
    for i, q in by.items():
        if bg.households[i] > 0: q = rng.choice(q, min(4, len(q)), replace=False); H += [(i, good[v], 1/len(q)) for v in q]
    H = pd.DataFrame(H, columns=["bg", "node", "w"]); H["weight"] = H.w * bg.carfree.values[H.bg]; say("homes", len(H), "carfree hh county", bg.carfree.sum(), "in area", round(H.weight.sum()))

    # walk tables: from homes / stores / stops to stop nodes
    un, inv = np.unique(sn, return_inverse=True); slot = np.full(len(xy), -1); slot[un] = np.arange(len(un)); csr = (G.indptr.astype(np.int64), G.indices.astype(np.int64), G.data)
    W = lambda src, lim, sl=slot, n=len(un): walk_table(*csr, np.asarray(src, dtype=np.int64), sl, n, lim)
    gn, gd = snap(gs[["x", "y"]].values)
    lim = lambda M, L: np.where(M <= L, M / SPEED, INF)
    h2s = lim(W(H.node.values, access)[:, inv] + sd, access); g2s = lim(W(gn, access)[:, inv] + sd + gd[:, None], access)
    ug, ig = np.unique(gn, return_inverse=True); sg = np.full(len(xy), -1); sg[ug] = np.arange(len(ug))
    h2g = lim(W(H.node.values, 1600., sg, len(ug))[:, ig] + gd, 1600.)
    M = W(sn, MAX_TRANSFER)[:, inv] + sd + sd[:, None]; r, c = np.nonzero(M <= MAX_TRANSFER); m = r != c; r, c = r[m], c[m]
    fp = (np.r_[0, np.cumsum(np.bincount(r, minlength=len(sn)))].astype(np.int64), c.astype(np.int64), (M[r, c]/SPEED).astype(float)); say("walk tables", len(c), "transfers")
    near = [np.flatnonzero(x < INF) for x in h2s]
    rows = []
    for day, date in DAYS.items():
        C, nt = timetable(date); ng = len(gs)
        best = np.full((len(H), len(TIMES)), INF); who = np.full(best.shape, -1); full = np.full((len(H), ng, len(TIMES), 4), np.nan, dtype=np.float32)
        for j, t0 in enumerate(TIMES):
            at, lab, rode = many(*C, np.full(ng, np.searchsorted(C[0], t0)), g2s, np.full(ng, t0), *fp, nt)
            A = np.where(rode, at, INF)
            for h, nb_ in enumerate(near):
                dw = h2g[h]
                if len(nb_):
                    X = A[:, nb_] + h2s[h, nb_]; k = X.argmin(1); b = X[np.arange(ng), k] - t0; l = lab[np.arange(ng), nb_[k]]
                    f = full[h, :, j]; use = b < 1e6
                    f[use] = np.c_[b, l[:, 0] + h2s[h, nb_[k]], l[:, 1], l[:, 2]][use]
                w = dw < np.nan_to_num(full[h, :, j, 0], nan=INF); full[h, w, j] = np.c_[dw, dw, 0*dw, 0*dw][w]
        el = full[..., 0]; 
        b = np.nan_to_num(el, nan=INF).argmin(1); none = np.isnan(el).all(1)
        usual = np.array([np.bincount(b[i][~none[i]]).argmax() if (~none[i]).any() else -1 for i in range(len(H))])
        for name in ("best", "usual"):
            g = b if name == "best" else np.repeat(usual[:, None], len(TIMES), 1)
            v = np.take_along_axis(full, np.maximum(g, 0)[:, None, :, None], 1)[:, 0]; v[g < 0] = np.nan
            q = pd.DataFrame(v.reshape(-1, 4), columns=["clock", "walk", "w1", "w2"]); q["home"] = np.repeat(np.arange(len(H)), len(TIMES)); q["t0"] = np.tile(TIMES, len(H)); q["store"] = g.ravel(); q["day"], q["case"] = day, name; rows.append(q)
        if day == "weekday":  # web page: one middling home per block group and its three quickest shops
            fast = np.nanmin(np.where(np.isnan(el), 999, el), 1).mean(1)
            rep = pd.Series(fast).groupby(H.bg.values).apply(lambda s: s.sort_values().index[(len(s)-1)//2]).values
            top = np.nan_to_num(el[rep], nan=240).mean(2).argsort(1)[:, :3]
            web = {}
        web[day] = full[rep[:, None], top][:, :, ::2]
        say(day, "connections", len(C[0]))
    src = rng.choice(len(sn), 6, replace=False)  # check the walking search against scipy
    ref = dijkstra(G, indices=sn[src], limit=access)[:, un]; mine = W(sn[src], access)
    assert np.allclose(np.where(np.isinf(ref), 1e9, ref), mine, rtol=1e-4), "walking distances disagree with scipy"
    say("walking distances match scipy:", int((mine < 1e9).sum()), "pairs")
    hx = xy[H.node.values[rep]]; near_stop = cKDTree(sxy[ok]).query(hx)[1]
    pd.to_pickle({"web": web, "top": top, "times": TIMES[::2], "GEOID": bg.GEOID.values[H.bg.values[rep]], "carfree": bg.carfree.values[H.bg.values[rep]], "home_xy": hx,
                  "label": st.stop_name.values[near_stop], "stores": gs, "bg": bg.iloc[H.bg.values[rep]]}, RAW / "web.pkl")
    d = pd.concat(rows, ignore_index=True); d["bg"] = H.bg.values[d.home]; d["weight"] = H.weight.values[d.home]; d["GEOID"] = bg.GEOID.values[d.bg]
    d["planned"] = d.clock - (d.w1 - BUFFER).clip(lower=0); d["outdoor"] = d.walk + d.w1.clip(upper=BUFFER) + d.w2
    d.to_parquet(OUT / f"phoenix_return_{int(access)}.parquet"); gs.to_csv(OUT / "phoenix_stores.csv", index=False)
    s = d.assign(none=d.clock.isna(), over=d.planned > 60, over_clock=d.clock > 60, bus=(d.w1 > 0))
    agg = lambda g: pd.Series({"no_trip": np.average(g.none, weights=g.weight), "over60_planned": np.average(g.over, weights=g.weight), "over60_clock": np.average(g.over_clock, weights=g.weight),
        "median_min": g.planned.median(), "mean_planned": np.average(g.planned.fillna(0), weights=g.weight*~g.none), "mean_outdoor": np.average(g.outdoor.fillna(0), weights=g.weight*~g.none), "walk_only": np.average(g.w1.eq(0), weights=g.weight)})
    print(s.groupby(["case", "day"]).apply(agg, include_groups=False).round(3).to_string())
