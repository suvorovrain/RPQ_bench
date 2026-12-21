# Benchmark workflow

Run commands from the repository root in the [Python environment](../README.md#get-the-code-and-queries).

| Step | Guide |
| --- | --- |
| 1. Get the graph and original patterns | [Sources](../Datasets/README.md) |
| 2. Prepare inputs and expected answers | [Converters](converters/README.md) |
| 3. Install selected engines | [Builds and runtimes](../Databases/README.md) |
| 4. Run a generated suite | [Runner](runners/README.md) |
| 5. Compare samples | [Reports](analyse/README.md) |

The [reviewed Wikidata workload](runners/wikidata/README.md) has its own layout and runner.

Local archives are excluded from Git. Look for earlier scripts in the `archive/` directories under `Scripts/`, `converters/` and `runners/`. Old Wikidata benchmarks are under `Scripts/analyse/archive/benchmarks/benchmark_results/wikidata*`. Earlier runs are under `Results/archive/`.
