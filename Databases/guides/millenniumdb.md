# MillenniumDB

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build mdb](build-native.md#millenniumdb). Free local port `12345`.

```bash
Scripts/runners/run_rpq250k --engines millenniumdb --name millenniumdb-smoke
```

**Inputs.** Runs `mdb import` on `rdf/graph.nt`, starts a local server, submits SPARQL to `/sparql` and verifies CSV bindings. The query timeout applies to the server. Import can take longer.

**Timing.** Matches each request to `server.log` and reads `Execution` in ms. `Parser` and `Optimizer` are separate phases. HTTP round-trip time is excluded.

[Adapter](../../Scripts/runners/millenniumdb/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
