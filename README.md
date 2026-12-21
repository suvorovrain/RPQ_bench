# RPQ Bench

Benchmark regular path queries on [15 engines](Databases/README.md). Use RPQBench for a local run or [Wikidata](Datasets/README.md#wikidata) for the reviewed workload.

## Get the code and queries

Use Linux, Bash, Git, Python 3.12 with venv, Make and G++. Run commands from the repository root.

```bash
git clone --branch optimizer_analysis https://github.com/suvorovrain/RPQ_bench.git
cd RPQ_bench
git submodule update --init vendor/larpq
python3.12 -m venv .rpq-runtime/venv
source .rpq-runtime/venv/bin/activate
python -m pip install -r Scripts/analyse/requirements.txt
```

The analysis requirements include the runner dependencies. To skip plotting tools, install `Scripts/runners/requirements.txt` alone. To fetch **all** engine sources and nested dependencies, run `git submodule update --init --recursive --jobs 2`. This can take several GB.

## Get the inputs

| Dataset | Graph | Queries |
| --- | --- | --- |
| RPQBench 250k | [Generate or import N3](Datasets/README.md#rpqbench-250k) | [Download templates](Queries/README.md#download) or generate the four smoke tests below |
| Wikidata | [Download and project the Figshare snapshot](Datasets/README.md#wikidata) | [Original patterns](Queries/README.md#download) · [Reviewed translations](Queries/README.md#reviewed-wikidata-workload) |

## First run

[Generate or import RPQBench 250k](Datasets/README.md#rpqbench-250k) first. DuckDB runs in Python and needs no server.

```bash
python -m Scripts.converters.general.dataset --bootstrap-250k
python -m Scripts.converters.general.queries
Scripts/runners/run_rpq250k --engines duckdb --name first-run
python -m Scripts.analyse.report Results/rpq_250k/*-first-run
```

Use a unique run name so the glob matches one directory. Open `analysis/summary.csv` and `analysis/timings-*.png` there.

| Next step | Guide |
| --- | --- |
| Build and run another engine | [Engine list](Databases/README.md) |
| Select queries, threads, repetitions and timeouts | [Runner](Scripts/runners/README.md) |
| Prepare a custom graph or suite | [Converters](Scripts/converters/README.md) |
| Download Wikidata and run PathRex | [Graph](Datasets/README.md#wikidata) · [Workload](Scripts/runners/wikidata/README.md) |
| Interpret results | [Reports](Scripts/analyse/README.md) |
