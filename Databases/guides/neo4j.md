# Neo4j

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Use [Docker](README.md#docker) with Neo4j 5.26 Community. Free local port `17687`.

```bash
Scripts/runners/run_rpq250k --engines neo4j --name neo4j-smoke
```

**Inputs.** The [Bolt loader](../../Scripts/runners/cypher.py) batches nodes and typed edges and creates a uniqueness constraint on `Node.id`. The small-run container uses a 512 MiB maximum heap.

**Timing.** Adds `result_available_after` and `result_consumed_after` from the same Bolt summary. Both are integer milliseconds. The runner checks all IDs.

[Adapter](../../Scripts/runners/neo4j/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
