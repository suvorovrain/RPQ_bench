# RPQ-matrix

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build the three baseline tools](build-native.md#rpq-matrix). Allow write access to the prepared graph.

```bash
Scripts/runners/run_rpq250k --engines rpqmatrix --name rpqmatrix-smoke
```

**Inputs.** `matrix/graph.dat` with `.P` and `.SO` dictionaries. The first run builds and caches `graph.dat.baseline-64`. `matrix.tsv` uses `id pattern#` with `?s` and `?t` for free endpoints. Repeated endpoint variables are unsupported.

**Timing.** The [matrix adapter](../../Scripts/runners/matrix.py) reads `id;count;ns` and checks pair counts, positive times and sample counts. Index construction is excluded.

[Adapter](../../Scripts/runners/rpqmatrix/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
