"""Fetch campus, parks and water for the map from Overture's public bucket into data/raw/bcs/. Then run bcs_map.py."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
RAW = Path(__file__).resolve().parents[1]/"data/raw/bcs"; W, S, E, N = -96.45, 30.50, -96.18, 30.74
def get(kind):
    d = ds.dataset(f"overturemaps-us-west-2/release/2026-12-16.0/theme=base/type={kind}", filesystem=fs.S3FileSystem(anonymous=True, region="us-west-2"), format="parquet"); b = lambda k: pc.field("bbox", k)
    t = d.to_table(columns=["id", "names", "subtype", "class", "geometry"], filter=(b("xmin") < E) & (b("xmax") > W) & (b("ymin") < N) & (b("ymax") > S)); pq.write_table(t, RAW/f"{kind}.parquet"); return kind, t.num_rows
with ThreadPoolExecutor(2) as p: print(*p.map(get, ["land_use", "water"]))
