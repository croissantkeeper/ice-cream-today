"""Pick the hot day: hourly Houston Hobby (KHOU) observations from NOAA ISD's public S3 bucket.

Heat index is the NWS Rothfusz regression with its standard adjustments (shade values;
direct sun can feel considerably hotter).
"""
import gzip, sys, urllib.request
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STATION = "722440-12918"

def heat_index_f(t, rh):
    t, rh = np.asarray(t, float), np.asarray(rh, float)
    simple = 0.5 * (t + 61 + (t - 68) * 1.2 + rh * 0.094)
    hi = (-42.379 + 2.04901523*t + 10.14333127*rh - .22475541*t*rh - .00683783*t*t
          - .05481717*rh*rh + .00122874*t*t*rh + .00085282*t*rh*rh - .00000199*t*t*rh*rh)
    dry = (rh < 13) & (t >= 80) & (t <= 112)
    hi = hi - np.where(dry, (13-rh)/4*np.sqrt(np.clip(17-abs(t-95), 0, None)/17), 0)
    wet = (rh > 85) & (t >= 80) & (t <= 87)
    hi = hi + np.where(wet, (rh-85)/10*(87-t)/5, 0)
    return np.where((simple + t)/2 < 80, simple, hi)

def main(year):
    raw = ROOT / f"data/raw/isd_{STATION}_{year}.gz"
    raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.exists():
        urllib.request.urlretrieve(f"https://noaa-isd-pds.s3.amazonaws.com/data/{year}/{STATION}-{year}.gz", raw)
    rows = []
    for l in gzip.open(raw, "rt", errors="replace"):
        t, d = int(l[87:92]), int(l[93:98])
        if t == 9999 or d == 9999 or l[92] in "2367" or l[98] in "2367":
            continue
        rows.append((l[15:27], t/10, d/10))
    df = pd.DataFrame(rows, columns=["utc", "t_c", "td_c"])
    df["local"] = pd.to_datetime(df.utc, format="%Y%m%d%H%M", utc=True).dt.tz_convert("America/Chicago")
    es = lambda x: np.exp(17.625*x/(243.04+x))
    df["rh"] = (100*es(df.td_c)/es(df.t_c)).clip(0, 100)
    df["t_f"] = df.t_c*9/5+32
    df["hi_f"] = heat_index_f(df.t_f, df.rh)
    df["date"], df["hour"] = df.local.dt.date, df.local.dt.hour
    h = df.groupby(["date", "hour"])[["t_f", "rh", "hi_f"]].mean().reset_index()
    day = h[h.hour.between(8, 20)].groupby("date").agg(tmax=("t_f", "max"), himax=("hi_f", "max"), himean=("hi_f", "mean"), n=("hour", "size"))
    day = day[day.n >= 12]
    day["weekday"] = pd.to_datetime(day.index).day_name()
    out = ROOT / "data/processed"; out.mkdir(parents=True, exist_ok=True)
    h.to_csv(out / f"weather_hourly_{year}.csv", index=False)
    print("last obs", df.local.max(), "complete days", len(day), "days HI>=100:", (day.himax >= 100).sum())
    print(day.sort_values("himean", ascending=False).head(12).round(1))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2025)
