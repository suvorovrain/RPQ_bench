# Kùzu

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Install the [Python dependencies](../../README.md#get-the-code-and-queries). Kùzu 0.11.3 runs in process with a 512 MiB buffer pool.

```bash
Scripts/runners/run_rpq250k --engines kuzu --name kuzu-smoke
```

**Inputs.** Loads nodes and one relationship table per label. The [Cypher adapter](../../Scripts/runners/cypher.py) supplies basic4 patterns. Verify recursive path bounds before using other closures.

**Timing.** Reads `get_execution_time()` and records compilation separately. The runner consumes the result and checks endpoint IDs.

[Adapter](../../Scripts/runners/kuzu/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
