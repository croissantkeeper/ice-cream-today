"""Two static figures for the README."""
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, pandas as pd
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "data/processed"; F = ROOT / "figures"; F.mkdir(exist_ok=True)
INK, MUTED, GRID, BG = "#191919", "#666666", "#c2c2c2", "#ffffff"
WALK, WAIT = "#257de0", "#f47230"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK, "figure.facecolor": BG, "axes.facecolor": BG, "font.size": 10})

def split():
    s = pd.concat(pd.read_csv(P / f"summary_{c}.csv") for c in ["main", "short_access", "very_short_access"])
    lab = ["Up to 1,200 m", "Up to 600 m", "Up to 400 m"]
    fig, ax = plt.subplots(figsize=(8, 3.3)); y = np.arange(3)[::-1]
    ax.barh(y, s.walk, .5, color=WALK, edgecolor=BG, lw=2, label="Walking")
    ax.barh(y, s.wait_random, .5, left=s.walk, color=WAIT, edgecolor=BG, lw=2, label="Waiting")
    for i, r in zip(y, s.itertuples()):
        ax.text(r.walk/2, i, f"{r.walk:.1f}", ha="center", va="center", color="white", weight="bold")
        ax.text(r.walk + r.wait_random/2, i, f"{r.wait_random:.1f}", ha="center", va="center", color="white", weight="bold")
        ax.text(r.walk + r.wait_random + .7, i, f"{r.walk+r.wait_random:.1f} min; {r.reachable:.0%} of trips possible", va="center", color=MUTED)
    ax.set_yticks(y, lab); ax.set_xlim(0, 60); ax.set_xlabel("Outdoor minutes per grocery round trip"); ax.set_ylabel("Walk allowed to or from a stop")
    ax.spines[["top", "right", "left"]].set_visible(False); ax.spines["bottom"].set_color(GRID); ax.tick_params(length=0)
    ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1), borderaxespad=0)
    fig.savefig(F / "walk_vs_wait.png", dpi=200, bbox_inches="tight"); plt.close(fig)

def pilot_map():
    d = pd.read_parquet(P / "pilot_trips_short_access.parquet").dropna(subset=["total"])
    d["o"] = d.walk + d.wait_random
    bg = gpd.read_file(P / "block_groups.gpkg").to_crs(32615)
    c = gpd.GeoSeries(gpd.points_from_xy([-95.325], [29.775]), crs=4326).to_crs(32615)[0]
    b = bg[(bg.representative_point().distance(c) < 2000) & (bg.households > 0)].reset_index(drop=True)
    b["o"] = d.groupby("bg").o.mean()
    b[["GEOID", "households", "carfree", "carfree_moe", "o"]].rename(columns={"o": "outdoor_min_600m"}).round(1).to_csv(P / "pilot_block_groups.csv", index=False)
    g = pd.read_csv(P / "groceries.csv"); g = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326).to_crs(32615)
    fig, ax = plt.subplots(figsize=(8, 7)); R = 5200
    bg.plot(ax=ax, color="#f0efec", edgecolor=BG, lw=.6)
    cm = LinearSegmentedColormap.from_list("b", ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    b.plot("o", ax=ax, cmap=cm, edgecolor=BG, lw=1.2, legend=True, legend_kwds={"label": "Outdoor minutes per round trip (600 m walk limit)", "shrink": .6})
    g = g[g.within(gpd.GeoSeries([c]).buffer(R*1.3)[0]) & (abs(g.geometry.x-c.x) < R*.93) & (abs(g.geometry.y-c.y) < R*.93)]
    ax.scatter(g.geometry.x, g.geometry.y, s=60, color="#f47230", edgecolor=BG, lw=1.5, zorder=3)
    for r in g.itertuples():
        right = r.geometry.x - c.x > R*.55
        ax.annotate(r.chain, (r.geometry.x, r.geometry.y), xytext=(-7 if right else 7, -13 if r.chain == "La Michoacana" else 5), textcoords="offset points", ha="right" if right else "left", fontsize=9)
    ax.set_xlim(c.x-R, c.x+R); ax.set_ylim(c.y-R, c.y+R); ax.axis("off")
    fig.savefig(F / "pilot_map.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    print(b[["GEOID", "carfree", "o"]].describe().round(1))

split(); pilot_map()
