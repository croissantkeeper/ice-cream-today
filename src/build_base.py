"""Full-service grocery list and walking graph from the Overture extracts."""
from pathlib import Path
import re
import geopandas as gpd, numpy as np, pandas as pd, shapely

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "data/processed"
CRS = 32615  # UTM 15N, metres

# Chains that sell a full range of fresh food. Matching on names keeps out corner
# stores that Overture also labels "grocery_store". Independents are missed.
CHAINS = {
    "H-E-B": r"^(?:h-?e-?b|heb|joe v'?s)\b", "Kroger": r"^kroger", "Fiesta": r"^fiesta(?: mart)?\b",
    "Walmart": r"^walmart (?:supercenter|neighborhood market)", "ALDI": r"^aldi\b",
    "Food Town": r"^food ?town", "Foodarama": r"^foodarama", "El Rancho": r"^el rancho super",
    "La Michoacana": r"^la michoacana (?:meat|super)", "Sellers Bros": r"^sellers bros",
    "Whole Foods": r"^whole foods", "Trader Joe's": r"^trader joe", "Randalls": r"^randalls",
    "Target": r"^(?:super)?target$", "H Mart": r"^h ?mart", "99 Ranch": r"^99 ranch",
}
FOOD = {"food_and_beverage_store", "superstore", "department_store", "discount_store"}
NO_WALK = {"motorway", "trunk"}

def groceries():
    d = pd.read_parquet(RAW / "places.parquet")
    d["name"] = d.names.map(lambda x: x["primary"] if x else "")
    d = d[d.basic_category.isin(FOOD) & ~d.operating_status.isin(["permanently_closed", "temporarily_closed"]) & (d.confidence >= 0.6)].copy()
    d["chain"] = None
    for k, rx in CHAINS.items():
        d.loc[d.name.str.contains(rx, flags=re.I, regex=True), "chain"] = k
    # Records checked by hand: a warehouse, beverage-only shops, and a Baytown store placed 40 km from Baytown
    d = d[~d.name.str.contains(r"warehouse|baytown|\bbev", case=False)]
    d = d.dropna(subset=["chain"])
    g = gpd.GeoDataFrame(d[["id", "name", "chain", "confidence"]], geometry=shapely.from_wkb(d.geometry), crs=4326).to_crs(CRS)
    g = g.sort_values("confidence", ascending=False)
    keep = []
    for _, s in g.groupby("chain"):  # one record per chain within 250 m
        got = []
        for i, p in s.geometry.items():
            if all(p.distance(q) > 250 for q in got):
                got.append(p); keep.append(i)
    g = g.loc[keep].to_crs(4326)
    g["lon"], g["lat"] = g.geometry.x, g.geometry.y
    g.drop(columns="geometry").sort_values(["chain", "name"]).to_csv(OUT / "groceries.csv", index=False)
    print("groceries", len(g)); print(g.chain.value_counts().to_string())

def graph():
    s = pd.read_parquet(RAW / "segments.parquet")
    s = s[(s.subtype == "road") & ~s["class"].isin(NO_WALK)]
    geo = gpd.GeoSeries(shapely.from_wkb(s.geometry), crs=4326).to_crs(CRS).values
    ids, U, V, L = {}, [], [], []
    for line, con in zip(geo, s.connectors):
        if con is None or len(con) < 2: continue
        con = sorted(con, key=lambda c: c["at"])
        n = line.length
        for a, b in zip(con[:-1], con[1:]):
            ua = ids.setdefault(a["connector_id"], len(ids)); ub = ids.setdefault(b["connector_id"], len(ids))
            U.append(ua); V.append(ub); L.append((b["at"] - a["at"]) * n)
    xy = np.zeros((len(ids), 2))
    for line, con in zip(geo, s.connectors):
        if con is None: continue
        for c in con:
            if c["connector_id"] in ids:
                p = line.interpolate(c["at"], normalized=True); xy[ids[c["connector_id"]]] = p.x, p.y
    np.savez_compressed(RAW / "walk_graph.npz", u=U, v=V, metres=L, xy=xy)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, lab = connected_components(coo_matrix((np.ones(len(U)), (U, V)), (len(ids),)*2), directed=False)
    print("graph nodes", len(ids), "edges", len(U), "largest component share", round(np.bincount(lab).max()/len(ids), 3))

if __name__ == "__main__":
    groceries(); graph()
