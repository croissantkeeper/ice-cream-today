"""Car-free households per block group: ACS 2019-2023 5-year table B25044."""
from pathlib import Path
import geopandas as gpd, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"

def main():
    a = pd.read_csv(RAW / "b25044.dat", sep="|", dtype={"GEO_ID": str}, usecols=["GEO_ID", "B25044_E001", "B25044_E003", "B25044_M003", "B25044_E010", "B25044_M010"])
    a = a[a.GEO_ID.str.startswith("1500000US48201")].copy()
    a["GEOID"] = a.GEO_ID.str[9:]
    a["households"] = a.B25044_E001
    a["carfree"] = a.B25044_E003 + a.B25044_E010
    a["carfree_moe"] = (a.B25044_M003.clip(lower=0)**2 + a.B25044_M010.clip(lower=0)**2) ** .5
    g = gpd.read_file(f"zip://{RAW/'bg.zip'}", where="COUNTYFP='201'")[["GEOID", "ALAND", "geometry"]]
    g = g.merge(a[["GEOID", "households", "carfree", "carfree_moe"]], on="GEOID", validate="1:1")
    g.to_file(ROOT / "data/processed/block_groups.gpkg", driver="GPKG")
    print("block groups", len(g), "households", g.households.sum(), "car-free", g.carfree.sum(), f"({g.carfree.sum()/g.households.sum():.1%})")
    return g

if __name__ == "__main__":
    main()
