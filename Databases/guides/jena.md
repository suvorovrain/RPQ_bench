# Apache Jena

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Fetch Jena 6.2.0 and Temurin 21](README.md#java-tools). Set `competitors.jena.heap` to change `-Xmx768m`.

```bash
Scripts/runners/run_rpq250k --engines jena --name jena-smoke
```

**Inputs.** Imports `rdf/graph.nt` into TDB2. The [Java driver](../../Scripts/runners/jena/JenaBench.java) reads SPARQL from the selected manifest and maps bindings with `vertices.txt`.

**Timing.** Times the read transaction through result iteration. SPARQL parsing is recorded separately. Endpoint verification follows the timer.

[Adapter](../../Scripts/runners/jena/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
