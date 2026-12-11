# gds_report.py - аналіз і картинки для частини 5 (з results/part5_gds_*.csv)
import glob
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

files = sorted(glob.glob("results/part5_gds_*.csv"))
tables = {}
for f in files:
    try:
        df = pd.read_csv(f)
    except Exception:
        continue
    tables[tuple(df.columns)] = df

movie_edges = tables.get(("source", "target", "weight", "source_pr", "target_pr"))
user_edges = tables.get(("source", "target", "weight", "source_comm", "target_comm"))
comm_genres = tables.get(("community", "genre", "cnt"))
genre_totals = tables.get(("genre", "cnt"))

log = open("logs/part5_report.txt", "w", encoding="utf-8")


def out(text=""):
    print(text)
    log.write(str(text) + "\n")


# ---------- жанри по кластерах ----------
if comm_genres is not None and genre_totals is not None:
    total_share = genre_totals.set_index("genre")["cnt"] / genre_totals["cnt"].sum()
    out("Топ-3 жанри в 10 найбільших кластерах")
    out("lift = частка жанру в кластері / частка жанру серед усіх високих оцінок")
    rows = []
    for comm, g in comm_genres.groupby("community", sort=False):
        share = g.set_index("genre")["cnt"] / g["cnt"].sum()
        lift = (share / total_share).dropna().sort_values(ascending=False)
        top_cnt = g.sort_values("cnt", ascending=False)["genre"].head(3).tolist()
        top_lift = [f"{k} ({v:.2f})" for k, v in lift.head(3).items()]
        rows.append({"community": comm, "high_ratings": int(g["cnt"].sum()),
                     "top3_by_count": ", ".join(top_cnt), "top3_by_lift": ", ".join(top_lift)})
    res = pd.DataFrame(rows).sort_values("high_ratings", ascending=False)
    with pd.option_context("display.max_colwidth", 80, "display.width", 250):
        out(res.to_string(index=False))
    res.to_csv("results/part5_community_genres_summary.csv", index=False)

# ---------- картинка: граф фільмів ----------
if movie_edges is not None and len(movie_edges):
    G = nx.Graph()
    for r in movie_edges.itertuples():
        G.add_edge(r.source, r.target, weight=r.weight)
        G.nodes[r.source]["pr"] = r.source_pr
        G.nodes[r.target]["pr"] = r.target_pr
    pr = [G.nodes[n].get("pr", 1) for n in G.nodes]
    pos = nx.spring_layout(G, seed=42, k=0.9)
    plt.figure(figsize=(16, 12))
    nx.draw_networkx_edges(G, pos, alpha=0.3)
    nx.draw_networkx_nodes(G, pos, node_size=[300 * p for p in pr], node_color=pr, cmap="viridis")
    nx.draw_networkx_labels(G, pos, labels={n: n[:28] for n in G.nodes}, font_size=8)
    plt.title("Топ-30 фільмів за PageRank і ребра CO_RATED між ними (розмір = PageRank)")
    plt.axis("off")
    plt.savefig("screenshots/part5_pagerank_graph.png", dpi=110, bbox_inches="tight")
    plt.close()
    out(f"\nscreenshots/part5_pagerank_graph.png: {G.number_of_nodes()} фільмів, {G.number_of_edges()} ребер")

# ---------- картинка: кластери користувачів ----------
if user_edges is not None and len(user_edges):
    G = nx.Graph()
    for r in user_edges.itertuples():
        G.add_edge(r.source, r.target)
        G.nodes[r.source]["c"] = r.source_comm
        G.nodes[r.target]["c"] = r.target_comm
    comms = sorted({G.nodes[n]["c"] for n in G.nodes})
    color = {c: i for i, c in enumerate(comms)}
    pos = nx.spring_layout(G, seed=42)
    plt.figure(figsize=(14, 12))
    nx.draw_networkx_edges(G, pos, alpha=0.1)
    nx.draw_networkx_nodes(G, pos, node_size=15,
                           node_color=[color[G.nodes[n]["c"]] for n in G.nodes], cmap="tab10")
    plt.title("Користувачі (вибірка) з 5 найбільших спільнот Louvain, колір = спільнота")
    plt.axis("off")
    plt.savefig("screenshots/part5_louvain_users.png", dpi=110, bbox_inches="tight")
    plt.close()
    out(f"screenshots/part5_louvain_users.png: {G.number_of_nodes()} користувачів, {G.number_of_edges()} ребер")

log.close()
