# Virtuoso

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. Use [Docker](README.md#docker) with the locked Virtuoso 7 image. Free local port `18891`.

```bash
Scripts/runners/run_rpq250k --engines virtuoso --name virtuoso-smoke
```

**Inputs.** Loads `rdf/graph.nt` into a named graph. The runner adds a `FROM` clause and saves the submitted text as `q<ID>.virtuoso.rq`.

**Timing.** Matches query log entries to submitted text in order. Elapsed time has 1 ms resolution. Compilation is reported separately.

[Adapter](../../Scripts/runners/virtuoso/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
