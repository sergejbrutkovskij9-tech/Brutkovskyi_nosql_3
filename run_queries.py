# run_queries.py - запускає .cypher файли по одному запиту
# приклад: python run_queries.py queries/part3.cypher
import os
import re
import sys
import glob
import shutil
import time
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ["NEO4J_PASSWORD"]

os.makedirs("logs", exist_ok=True)
os.makedirs("results", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)


def split_statements(text):
    parts = re.split(r";\s*\n", text + "\n")
    result = []
    for p in parts:
        lines = [l for l in p.strip().splitlines()]
        code = [l for l in lines if l.strip() and not l.strip().startswith("//")]
        if code:
            comments = [l.strip().lstrip("/").strip() for l in lines if l.strip().startswith("//")]
            result.append((comments, p.strip()))
    return result


def total_db_hits(plan):
    hits = plan.get("dbHits", 0) or 0
    for child in plan.get("children", []):
        hits += total_db_hits(child)
    return hits


def save_png(df, title, path):
    df = df.head(10).copy()
    for c in df.columns:
        df[c] = df[c].astype(str).str.slice(0, 60)
    fig_h = 0.45 * (len(df) + 2)
    fig, ax = plt.subplots(figsize=(min(4 + 2.6 * len(df.columns), 18), fig_h))
    ax.axis("off")
    ax.set_title(title, fontsize=10, loc="left")
    if len(df):
        t = ax.table(cellText=df.values, colLabels=df.columns, loc="center", cellLoc="left")
        t.auto_set_font_size(False)
        t.set_fontsize(8)
        t.auto_set_column_width(list(range(len(df.columns))))
    else:
        ax.text(0, 0.5, "(0 rows)")
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def copy_csv_to_import(driver):
    # Neo4j Desktop читає LOAD CSV 'file:///...' зі своєї папки import,
    # тому копіюю туди наші csv. (У Docker папка ./import вже підключена.)
    settings = {}
    with driver.session() as s:
        try:
            for r in s.run("SHOW SETTINGS YIELD name, value "
                           "WHERE name IN ['server.directories.import', 'server.directories.neo4j_home'] "
                           "RETURN name, value"):
                settings[r["name"]] = r["value"]
        except Exception as e:
            print("SHOW SETTINGS не спрацював:", e)
    imp = settings.get("server.directories.import")
    home = settings.get("server.directories.neo4j_home")
    candidates = []
    if imp:
        if not os.path.isabs(imp) and home:
            imp = os.path.join(home, imp)
        candidates.append(imp)
    # запасний варіант - шукаю папки import у Neo4j Desktop
    for pattern in ["~/.Neo4jDesktop2/**/import", "~/.Neo4jDesktop/**/import"]:
        found = glob.glob(os.path.expanduser(pattern), recursive=True)
        found.sort(key=os.path.getmtime, reverse=True)
        candidates += found
    for folder in candidates:
        if folder and os.path.isdir(folder):
            if os.path.abspath(folder) == os.path.abspath("import"):
                return folder
            for f in ["users.csv", "movies.csv", "ratings.csv"]:
                shutil.copy(os.path.join("import", f), os.path.join(folder, f))
            print("CSV скопійовано в", folder)
            return folder
    print("Папку import не знайдено, LOAD CSV може не спрацювати. Знайдені налаштування:", settings)
    return None


def run_file(driver, path):
    name = os.path.splitext(os.path.basename(path))[0]
    statements = split_statements(open(path, encoding="utf-8").read())
    log = open(f"logs/{name}.txt", "w", encoding="utf-8")

    def out(text=""):
        print(text)
        log.write(text + "\n")
        log.flush()

    out(f"##### {path} - {len(statements)} запитів")
    for i, (comments, query) in enumerate(statements, 1):
        title = " | ".join(c for c in comments if c and not c.startswith("---")) or query.splitlines()[0]
        header = [c for c in comments if c.startswith("---")]
        out("\n" + "=" * 80)
        if header:
            out(header[0].strip("- "))
        out(f"[{i}] {query}")
        out("-" * 80)
        start = time.time()
        try:
            with driver.session() as s:
                result = s.run(query)
                records = [r.data() for r in result]
                summary = result.consume()
            took = time.time() - start
            df = pd.DataFrame(records)
            df.to_csv(f"results/{name}_{i:02d}.csv", index=False, encoding="utf-8")
            if len(df):
                with pd.option_context("display.max_colwidth", 70, "display.width", 250):
                    out(df.head(20).to_string(index=False))
                if len(df) > 20:
                    out(f"... всього рядків: {len(df)}")
            else:
                c = summary.counters
                out(f"(0 rows) nodes_created={c.nodes_created} rels_created={c.relationships_created} "
                    f"props_set={c.properties_set} rels_deleted={c.relationships_deleted} "
                    f"constraints_added={c.constraints_added} indexes_added={c.indexes_added}")
            if summary.profile:
                out(f"PROFILE: total db hits = {total_db_hits(summary.profile)}")
            out(f"час: {took:.2f} с")
            if name == "part3":
                save_png(df, f"part3 [{i}] {header[0].strip('- ') if header else ''}",
                         f"screenshots/part3_{i:02d}.png")
        except Exception as e:
            out(f"ПОМИЛКА: {type(e).__name__}: {e}")
    log.close()


driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
driver.verify_connectivity()
print("Підключено до", URI)
with driver.session() as s:
    for r in s.run("CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition"):
        print(r.data())

for path in sys.argv[1:]:
    if "part2" in path:
        copy_csv_to_import(driver)
    run_file(driver, path)

driver.close()
