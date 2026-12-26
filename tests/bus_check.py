"""Independent check of bcs/bus.js straight from the GTFS files: rounds over whole trips. Writes data/raw/bcs/bus_check.json"""
import json, random, sys, zipfile
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[1]; B = json.loads((R/"bcs/bus.json").read_text()); random.seed(int(sys.argv[1])); PACE = 80.0
names = {}
read = lambda f, n: pd.read_csv(zipfile.ZipFile(R/"data/raw/bcs"/f).open(n), dtype=str)
def service(f, date):
    s = set(); z = zipfile.ZipFile(R/"data/raw/bcs"/f).namelist(); d = pd.Timestamp(date)
    if "calendar.txt" in z:
        c = read(f, "calendar.txt"); c = c[(c.start_date <= date) & (c.end_date >= date) & (c[d.day_name().lower()] == "1")]; s |= set(c.service_id)
    x = read(f, "calendar_dates.txt"); x = x[x.date == date]; return (s | set(x[x.exception_type == "1"].service_id)) - set(x[x.exception_type == "2"].service_id)
nA = read("tamu_gtfs.zip", "stops.txt"); order = {}
def load(date):
    T = []
    for f, tag in (("tamu_gtfs.zip", "A"), ("btd_gtfs.zip", "B")):
        r = read(f, "routes.txt"); t = read(f, "trips.txt"); t = t[t.service_id.isin(service(f, date))]
        if tag == "B": t = t[t.route_id.isin(r[r.route_long_name.str.startswith("Bryan")].route_id)]
        s = read(f, "stop_times.txt"); s = s[s.trip_id.isin(t.trip_id)].copy(); s["q"] = s.stop_sequence.astype(int); p = read(f, "stops.txt").set_index("stop_id")
        key = {i: (q.stop_name.strip(), round((float(q.stop_lon)+96.5)*111320*0.8604787)) for i, q in p.iterrows()}
        for i, h in s.sort_values("q").groupby("trip_id"):
            T.append([(find(p.loc[a.stop_id]), int(a.departure_time[:-6])*60+int(a.departure_time[-5:-3]), a.pickup_type != "1", a.drop_off_type != "1") for a in h.itertuples()])
    return T
import math
KX, KY = 111320*math.cos(math.radians(30.63)), 110860
idx = {(s[0], s[1], s[2]): i for i, s in reversed(list(enumerate(B["stops"])))}; same = {}
def find(q): return idx[(q.stop_name.strip(), round((float(q.stop_lon)+96.5)*KX), round((float(q.stop_lat)-30.48)*KY))]
first = {i: idx[(s[0], s[1], s[2])] for i, s in enumerate(B["stops"])}; assert all(first[i] == i for i in first), "two stops share a place"
out = []
for date in (B["class"], B["weekend"], "20270105", "20261229"):
    T = load(date); T.sort(key=lambda h: h[0][1])
    for _ in range(60):
        acc = random.choice([v for v in B["near"]["stores"] if v]); eg = random.choice([v for v in B["near"]["coffee"] if v]); t = random.randint(420, 1260)
        ready = {}; 
        for s, m in acc: ready[s] = min(ready.get(s, 1e9), t+m/PACE+1)
        res = None
        for k in range(3):
            arr = {}
            for h in T:
                on = False
                for s, x, can, off in h:
                    if x > t+200+60: break
                    if on and off and x < arr.get(s, 1e9): arr[s] = x
                    if not on and can and ready.get(s, 1e9) <= x and x <= t+200: on = True
            for s, m in eg:
                if s in arr:
                    c = arr[s]+m/PACE+5*k; res = c if res is None else min(res, c)
            ready = {}
            for s, a in arr.items():
                for q, m in [(s, 0)]+B["foot"][s]: ready[q] = min(ready.get(q, 1e9), a+m/PACE+1)
        out.append([date, acc, eg, t, res])
(R/f"data/raw/bcs/bus_check{sys.argv[1]}.json").write_text(json.dumps(out)); print(len(out), "checked,", sum(o[4] is None for o in out), "without a bus")
