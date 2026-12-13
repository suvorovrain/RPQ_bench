"""Stage the reviewed queries in a fresh directory, separate from the historical series."""
import argparse
import csv
import json
import shutil
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[2]
SUFFIX = dict(neo4j="cypher", postgres="sql", duckdb="sql", millenniumdb="rq", jena="rq",
              pathrex="txt", rpqmatrix="tsv", rpqmatrixGB="tsv", larpq="tsv", ring="tsv")


def catalog():
    admitted = {r["id"]: r for r in csv.DictReader((ROOT / "Queries/wikidata-harder-common.csv").open())
                if r["status"] == "include"}
    queries = {}
    seen = set()
    for row in csv.DictReader((SOURCE / "schedule.csv").open()):
        key, engine = row["id"], row["engine"]
        source_engine = "pathrex" if engine == "pathrex-old" else engine
        item = admitted[key]
        if source_engine not in item["engines"].split() or (key, engine) in seen:
            raise ValueError(f"Invalid schedule entry {key} {engine}")
        seen.add((key, engine))
        path = ROOT / "Queries/wikidata" / source_engine / item["semantics"] / f"q{key}.{SUFFIX[source_engine]}"
        query = queries.setdefault(key, dict(id=key, mode=item["semantics"], jobs=[]))
        expected = int(row["expected_count"]) if row["expected_count"] else None
        assert query.setdefault("expected_count", expected) == expected
        if row["action"] == "run":
            query["jobs"].append(engine)
        text = path.read_text().strip()
        if source_engine in ("postgres", "duckdb"):
            assert query.setdefault("sql", text) == text
        elif source_engine in ("millenniumdb", "jena"):
            assert query.setdefault("sparql", text) == text
        elif source_engine == "neo4j":
            query["neo4j"] = text
        elif source_engine == "pathrex":
            query_id, query["native"] = text.split(",", 1)
            assert query_id == key
        elif source_engine == "ring":
            query["ring_text"] = text
        elif source_engine in ("rpqmatrix", "rpqmatrixGB"):
            assert query.setdefault("matrix_text", text) == text
    required = {(i, e) for i, item in admitted.items() for e in item["engines"].split()}
    required |= {(i, "pathrex-old") for i, e in required if e == "pathrex"}
    if seen != required or len(queries) != 247:
        raise ValueError("Schedule and admission file disagree")
    return list(queries.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--data-root", type=Path, required=True, help="Checkout holding existing Wikidata and DB stores")
    args = parser.parse_args()
    queries = catalog()
    data = args.data_root.resolve(strict=True)
    args.directory.mkdir(parents=True, exist_ok=False)
    for name in ("common.py", "graph_db.py", "jena.py", "native.py", "rdf.py", "sql_db.py", "NightJena.java",
                 "run.py", "schedule.csv"):
        shutil.copy2(SOURCE / name, args.directory / name)
    (args.directory / "data-root").symlink_to(data, target_is_directory=True)
    (args.directory / "catalog.json").write_text(json.dumps(queries, indent=1))
    (args.directory / "timeout.json").write_text('{"timeout_s":600}\n')
