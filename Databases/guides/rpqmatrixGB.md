# RPQ-matrix GB

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build GraphBLAS, LAGraph and baselineGB_query](build-native.md#rpq-matrix-gb).

```bash
Scripts/runners/run_rpq250k --engines rpqmatrixGB --name rpqmatrixGB-smoke
```

**Inputs.** `matrix-gb/graph.dat.P`, `.SO` and `graph.dat.baseline-64/*.mat` come from the [converter](../../Scripts/converters/rpqmatrixGB/matrix_market.py). `matrix.tsv` uses `id pattern#` with `?s` and `?t`. Repeated endpoint variables are unsupported.

**Timing.** The solver waits for matrix materialization. The [adapter](../../Scripts/runners/matrix.py) checks pair counts and reads nanoseconds from `id;count;ns`.

[Adapter](../../Scripts/runners/rpqmatrixGB/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
