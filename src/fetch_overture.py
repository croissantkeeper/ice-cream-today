"""Walkable street segments and grocery places from Overture Maps' public S3 bucket."""
from pathlib import Path
import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "2026-12-16.0"
BBOX = (-95.60, 29.58, -95.20, 29.85)  # inner + south Houston

def fetch(theme, kind, cols, out):
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2")
    d = ds.dataset(f"overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={kind}", filesystem=s3, format="parquet")
    w, s, e, n = BBOX
    b = lambda k: pc.field("bbox", k)
    f = (b("xmin") < e) & (b("xmax") > w) & (b("ymin") < n) & (b("ymax") > s)
    t = d.to_table(columns=[c for c in cols if c in d.schema.names], filter=f)
    pq.write_table(t, ROOT / "data/raw" / out)
    print(out, t.num_rows, t.schema.names)

if __name__ == "__main__":
    fetch("places", "place", ["id", "names", "categories", "taxonomy", "basic_category", "confidence", "operating_status", "addresses", "geometry"], "places.parquet")
    fetch("transportation", "segment", ["id", "subtype", "class", "subclass", "connectors", "geometry"], "segments.parquet")
