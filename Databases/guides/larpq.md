# LA-RPQ

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build GraphBLAS and LAGraphX](build-native.md#la-rpq). Keep GCC available for the C driver.

```bash
Scripts/runners/run_rpq250k --engines larpq --name larpq-smoke
```

**Inputs.** `matrix/graph.dat` and `larpq.tsv`. Use numeric query IDs and at most 63 states. The converter remaps the start state to zero and encodes final states as a bit mask.

**Timing.** The [driver](../../Scripts/runners/larpq/driver.c) waits for vector materialization. It checks counts for measured samples and returns the final endpoint set for verification.

[Adapter](../../Scripts/runners/larpq/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
