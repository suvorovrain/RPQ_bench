# FalkorDB

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Use [Docker](README.md#docker) with `6.2.1-redis`. Free local port `16389`.

```bash
Scripts/runners/run_rpq250k --engines falkordb --name falkordb-smoke
```

**Inputs.** Loads batches of nodes and typed edges through Redis. The [Cypher adapter](../../Scripts/runners/cypher.py) supplies basic4 patterns. Large imports can dominate setup time.

**Timing.** Reads `Query internal execution time` from the same `GRAPH.QUERY --compact` reply as the endpoint IDs.

[Adapter](../../Scripts/runners/falkordb/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
