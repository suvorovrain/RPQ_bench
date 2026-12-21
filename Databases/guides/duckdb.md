# DuckDB

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Install the [Python dependencies](../../README.md#get-the-code-and-queries). DuckDB 1.5.6 runs in process.

```bash
Scripts/runners/run_rpq250k --engines duckdb --name duckdb-smoke
```

**Inputs.** The runner imports `csv/edges.csv` into a fresh database and executes `q<ID>.sql`. It fetches all distinct endpoints and checks the set.

**Timing.** Reads `latency` from each JSON profile under `profiles/`. Planner, optimizer and physical planner timings are separate. A watchdog calls `interrupt()` on timeout.

[Adapter](../../Scripts/runners/duckdb/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
