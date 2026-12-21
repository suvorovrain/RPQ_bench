# Ring-RPQ

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build SDSL and Ring](build-native.md#ring-rpq). Allow write access for the cached index.

```bash
Scripts/runners/run_rpq250k --engines ring --name ring-smoke
```

**Inputs.** `matrix/graph.dat` and dictionaries. The adapter builds the index if `.nTriples` is absent. `ring.tsv` uses one `pattern#` per line without IDs, blank lines or a trailing newline. Keep the converter's single-letter variables `?s` and `?t`.

**Timing.** An instrumented copy corrects the time scale and enforces a process alarm. The pinned engine uses 16-bit state masks. Check pair counts carefully on long expressions.

[Adapter](../../Scripts/runners/ring/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
