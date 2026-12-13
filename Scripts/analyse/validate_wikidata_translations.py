"""Execute the reviewed Wikidata SQL and Cypher against an independent relation evaluator."""
import ast
import csv
import json
import random
import re
import subprocess
import secrets
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import duckdb
import psycopg
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

ROOT = Path(__file__).resolve().parents[2]
SUITE = ROOT / "Queries/wikidata"
ARCHIVE = ROOT / "Results/wiki"
N = 91_601_734
V = range(1, 9)


def compose(a, b):
    return {(x, z) for x, y in a for u, z in b if u == y}


def relation(expr, labels):
    # Python's /, | and exponent precedence matches RPQ concatenation, union
    # and postfix repetition. Only these AST nodes are interpreted.
    tokens = re.findall(r"<P\d+>|[/|()*+]", expr)
    assert "".join(tokens) == expr
    code = "".join({"*": "**0", "+": "**1"}.get(t, t.strip("<>")) for t in tokens)

    def visit(node):
        if isinstance(node, ast.Name):
            return labels[node.id]
        left = visit(node.left)
        if isinstance(node.op, ast.BitOr):
            return left | visit(node.right)
        if isinstance(node.op, ast.Div):
            return compose(left, visit(node.right))
        assert isinstance(node.op, ast.Pow) and node.right.value in (0, 1)
        result = left.copy()
        while delta := compose(result, left) - result:
            result |= delta
        if node.right.value == 0:
            result |= {(v, v) for v in V}
        return result

    return visit(ast.parse(code, mode="eval").body)


def fixture(name, labels):
    rng = random.Random(20261213)
    for i, label in enumerate(sorted(labels)):
        if name == "empty":
            continue
        if name == "asymmetric":
            # Direction, repeated edges, a loop and several paths to one target.
            endpoints = [(1, 2), (1, 2), (2, 1), (2, 3), (3, 3), (4, 2), (1, 5), (5, 3)]
            shift = i % 6
            pairs = [(1 + (a - 1 + shift) % 6, 1 + (b - 1 + shift) % 6) for a, b in endpoints]
        elif name == "witness":
            pairs = [(1, 1), (1, 2), (2, 3), (3, 4), (5, 6), (6, 1)]
        else:
            pairs = [(rng.randint(1, 7), rng.randint(1, 7)) for _ in range(7)]
        for a, b in pairs:
            yield a, label, b


@contextmanager
def container_port(tag, port, settings):
    lock = json.loads((ROOT / "Databases/guides/runtime-lock.json").read_text())
    container = subprocess.check_output([
        "docker", "run", "--rm", "-d", "-p", f"127.0.0.1::{port}", *settings, lock["images"][tag],
    ], text=True).strip()
    try:
        addr = subprocess.check_output(["docker", "port", container, f"{port}/tcp"], text=True).strip()
        yield int(addr.split(":")[-1])
    finally:
        subprocess.run(["docker", "stop", container], check=True, stdout=subprocess.DEVNULL)


@contextmanager
def postgres():
    password = secrets.token_hex(16)
    with container_port("postgres:18", 5432, ["-e", "POSTGRES_PASSWORD=" + password]) as port:
        for attempt in range(90):
            try:
                db = psycopg.connect(dbname="postgres", user="postgres", password=password,
                                     host="127.0.0.1", port=port, connect_timeout=2, autocommit=True)
                break
            except psycopg.OperationalError:
                if attempt == 89:
                    raise
                time.sleep(1)
        with db:
            yield db


@contextmanager
def neo4j():
    settings = ["-e", "NEO4J_AUTH=none", "-e", "NEO4J_server_memory_heap_max__size=512m"]
    with container_port("neo4j:5.26-community", 7687, settings) as port:
        with GraphDatabase.driver(f"bolt://127.0.0.1:{port}", connection_timeout=2,
                                  notifications_min_severity="OFF") as driver:
            for attempt in range(90):
                try:
                    driver.verify_connectivity()
                    break
                except (OSError, ServiceUnavailable):
                    if attempt == 89:
                        raise
                    time.sleep(1)
            with driver.session() as session:
                yield session


def main():
    rows = [r for r in csv.DictReader((ROOT / "Queries/wikidata-harder-common.csv").read_text().splitlines())
            if r["status"] == "include"]
    ids = {int(r["id"]) for r in rows}
    for engine, suffix in (("neo4j", "cypher"), ("postgres", "sql"), ("duckdb", "sql")):
        files = list((SUITE / engine).glob(f"*/q*.{suffix}"))
        assert len(files) == len(rows) == len(ids) and {int(f.stem[1:]) for f in files} == ids
    pids = {k.strip("<>"): int(v) for k, v in (s.split() for s in
            (ARCHIVE / "20261130-wiki247-night/label-ids.txt").read_text().splitlines())}
    catalog = json.loads((ARCHIVE / "20261129-wiki16-extra/catalog.json").read_text())["queries"]
    catalog += json.loads((ARCHIVE / "20261130-wiki247-night/catalog.json").read_text())
    constants = {}
    for q in catalog:
        if q["id"].isdigit() and int(q["id"]) in ids:
            s, _, t = q["pattern"].split()
            if s.startswith("<") or t.startswith("<"):
                term, value = (s, q["source"]) if s.startswith("<") else (t, q["node"])
                assert constants.setdefault(term, value) == value
    labels = set(re.findall(r"<(P\d+)>", " ".join(r["original_rpq"].split()[1] for r in rows)))
    counts = Counter()
    with postgres() as pg, duckdb.connect() as duck, neo4j() as cy:
        print("Versions:", pg.execute("SHOW server_version").fetchone()[0], duckdb.__version__,
              cy.run("CALL dbms.components() YIELD versions RETURN versions[0]").single()[0], flush=True)
        for db in (pg, duck):
            db.execute("CREATE TEMP TABLE edges(src BIGINT, pid INTEGER, dst BIGINT)")
        duck.execute("SET threads=1")
        for graph in ("empty", "asymmetric", "random", "witness"):
            edges = list(fixture(graph, labels))
            rel = {lab: {(a, b) for a, p, b in edges if p == lab} for lab in labels}
            for bound in (False, True):
                # For bound queries keep the original literal in ALL three files,
                # renumbering the fixture's anchor vertex to that literal instead.
                vid = {v: (N - 10 + v if bound else v) for v in V}
                if bound:
                    assert not set(vid.values()) & set(constants.values())
                sql_edges = [(vid[a], pids[p], vid[b]) for a, p, b in edges]
                pg.execute("DELETE FROM edges")
                duck.execute("DELETE FROM edges")
                if sql_edges:
                    with pg.cursor() as cur:
                        cur.executemany("INSERT INTO edges VALUES (%s,%s,%s)", sql_edges)
                    duck.executemany("INSERT INTO edges VALUES (?,?,?)", sql_edges)
                cy.run("MATCH (n) DETACH DELETE n").consume()  # dedicated ephemeral container
                cy.run("UNWIND $nodes AS v CREATE (:Node {slot:v.slot,id:v.id})",
                       nodes=[{"slot":v, "id":i} for v,i in vid.items()]).consume()
                for lab in sorted(labels):
                    pairs = [[a,b] for a,p,b in edges if p == lab]
                    if pairs:
                        cy.run(f"UNWIND $pairs AS p MATCH (a:Node {{slot:p[0]}}),(b:Node {{slot:p[1]}}) "
                               f"CREATE (a)-[:{lab}]->(b)", pairs=pairs).consume()
                for r in rows:
                    mode = r["semantics"]
                    if (mode != "any-any") != bound:
                        continue
                    s, expr, t = r["original_rpq"].split()
                    if bound:
                        anchor = constants[s if mode == "con-any" else t]
                        old = vid[1]
                        for db in (pg, duck):
                            db.execute(f"UPDATE edges SET src={anchor} WHERE src={old}")
                            db.execute(f"UPDATE edges SET dst={anchor} WHERE dst={old}")
                        cy.run("MATCH (n:Node {slot:1}) SET n.id=$id", id=anchor).consume()
                        vid[1] = anchor
                    pairs = relation(expr, rel)
                    if mode == "con-any":
                        expected = {(vid[b],) for a,b in pairs if a == 1}
                    elif mode == "any-con":
                        expected = {(vid[a],) for a,b in pairs if b == 1}
                    elif s == t:
                        expected = {(vid[a],) for a,b in pairs if a == b}
                    else:
                        expected = {(vid[a],vid[b]) for a,b in pairs}
                    if graph == "witness" and not expected:
                        raise ValueError(f"No positive witness for {r['id']}")
                    for engine,db in (("postgres",pg),("duckdb",duck),("neo4j",cy)):
                        ext = "cypher" if engine == "neo4j" else "sql"
                        text = (SUITE / engine / mode / f'q{r["id"]}.{ext}').read_text()
                        if engine == "neo4j":
                            result = [tuple(record) for record in cy.run(text)]
                        else:
                            # Only the vertex-domain size for the empty path changes.
                            text = text.replace(f"generate_series(CAST(1 AS BIGINT),CAST({N} AS BIGINT))",
                                                f"generate_series(CAST(1 AS BIGINT),CAST({len(V)} AS BIGINT))")
                            result = db.execute(text).fetchall()
                        if set(result) != expected or len(result) != len(expected):
                            raise ValueError((engine, graph, r["id"], "missing", expected - set(result),
                                              "extra", set(result) - expected, "rows", len(result)))
                        counts[engine,graph] += 1
            print(graph, {e:counts[e,graph] for e in ("postgres","duckdb","neo4j")}, flush=True)


if __name__ == "__main__":
    main()
