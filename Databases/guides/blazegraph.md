# Blazegraph

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Fetch the 2.1.6 RC JAR and Temurin 21](README.md#java-tools). Free local port `19999`.

```bash
Scripts/runners/run_rpq250k --engines blazegraph --name blazegraph-smoke
```

**Inputs.** Launches NanoSparqlServer with a fresh journal and posts `rdf/graph.nt`. The import HTTP request has its own **120 s** timeout. Use the small suite first.

**Timing.** Matches the query UUID to the top-level `QueryLog` elapsed field in whole milliseconds. SPARQL JSON results are checked against expected IDs.

[Adapter](../../Scripts/runners/blazegraph/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
