# PostgreSQL

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Use [Docker](README.md#docker) with PostgreSQL 18. Free local port `15542`.

```bash
Scripts/runners/run_rpq250k --engines postgres --name postgres-smoke
```

**Inputs.** Imports `csv/edges.csv` and executes `q<ID>.sql`. The runner enables `pg_stat_statements` with planning statistics and sets `statement_timeout`.

**Timing.** Uses the per-call change in `total_exec_time`. Planning time is separate. The runner checks cursor results and requires one matching call and plan.

[Adapter](../../Scripts/runners/postgres/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
