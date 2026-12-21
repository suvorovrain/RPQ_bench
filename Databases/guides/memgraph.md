# Memgraph

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Use [Docker](README.md#docker) with the locked Memgraph image. Free local port `17688`.

```bash
Scripts/runners/run_rpq250k --engines memgraph --name memgraph-smoke
```

**Inputs.** The [Bolt loader](../../Scripts/runners/cypher.py) batches nodes and typed edges and creates a node ID index. For basic4 query 3 it unions the source with BFS results to include the zero-length path.

**Timing.** Uses `plan_execution_time` from the result summary. Parsing and planning are separate phases. The runner checks all IDs.

[Adapter](../../Scripts/runners/memgraph/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
