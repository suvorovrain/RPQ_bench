"""Sequential, resumable execution. Each worker handles a small batch of one engine."""
import argparse
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

from common import here, log, path, qs, save

ENGINES = ("postgres", "duckdb", "millenniumdb", "jena", "ring", "rpqmatrixGB",
           "pathrex", "pathrex-old", "rpqmatrix", "neo4j")


def worker(engine, items):
    if engine in ("postgres", "duckdb"):
        from sql_db import run
    elif engine == "millenniumdb":
        from rdf import mdb as run
    elif engine == "jena":
        from jena import run
    elif engine == "neo4j":
        from graph_db import run
    else:
        from native import run
    run(engine, items)


def run(engines):
    with (here / "queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for engine in engines:
            work = [q for q in qs if engine in q["jobs"]]
            while batch := [q for q in work if not path(engine, q).exists()][:16]:
                marker = here / "active.json"
                marker.unlink(missing_ok=True)
                ids = [q["id"] for q in batch]
                log(f"START {engine} {ids}")
                cmd = [sys.executable, __file__, "--worker", engine, *ids]
                with (here / f"{engine}.log").open("a") as stream:
                    code = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT).returncode
                if code and marker.exists():
                    key = json.loads(marker.read_text())
                    q = next(q for q in batch if q["id"] == key["id"] and key["engine"] == engine)
                    if not path(engine, q).exists():
                        save(engine, q, "worker_failure", reason=f"worker exit {code}, see {engine}.log")
                if not any(path(engine, q).exists() for q in batch):
                    raise RuntimeError(f"No progress for {engine}. Inspect {engine}.log before resuming.")
                log(f"END {engine} worker exit {code}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engines", nargs="+", choices=ENGINES, default=ENGINES)
    parser.add_argument("--worker", choices=ENGINES)
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, [q for q in qs if q["id"] in args.ids and args.worker in q["jobs"]])
    else:
        if Path("/sys/devices/system/cpu/smt/active").read_text().strip() != "0":
            raise RuntimeError("SMT is enabled, which differs from the original measurement")
        if len(os.sched_getaffinity(0)) != 16:
            raise RuntimeError("The original measurement used 16 physical CPUs")
        os.environ.update(OMP_NUM_THREADS="16", OMP_DYNAMIC="FALSE", OMP_PROC_BIND="FALSE")
        run(args.engines)
