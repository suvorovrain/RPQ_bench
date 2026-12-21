# RPQ Bench for agents

Run from the repository root in Bash on Linux. Start with `git status -sb` and `git submodule status`. Preserve local changes, especially inside engine checkouts. The following setup assumes a fresh clone. In an existing workspace reuse the venv and matching inputs.

## First working run

Requires Git, Python 3.12 with venv, Make and G++. DuckDB runs in process. This smoke test needs only the LA-RPQ tools submodule.

```bash
git submodule update --init vendor/larpq
python3.12 -m venv .rpq-runtime/venv
source .rpq-runtime/venv/bin/activate
python -m pip install -r Scripts/analyse/requirements.txt
```

Use [the RPQBench acquisition commands](Datasets/README.md#rpqbench-250k) to generate the N3 file or import an existing one. If `Datasets/rpq_250k/rpqbench_250k.n3` already exists, run `python -m Scripts.converters.general.sources rpq_250k` to copy the upstream catalog.

```bash
python -m Scripts.converters.general.dataset --bootstrap-250k
python -m Scripts.converters.general.queries
Scripts/runners/run_rpq250k --dry-run
name="smoke-$(date -u +%Y%m%dT%H%M%SZ)-$$"
Scripts/runners/run_rpq250k --engines duckdb --threads 2 --name "$name"
run=(Results/rpq_250k/*-"$name")
python -m Scripts.analyse.report "$run"
```

Check `$run/duckdb/result.json` for `completed` and four passing measurements (IDs 1, 2, 3 and 5). Open `$run/analysis/summary.csv` for timings. On failure inspect `$run/info.txt` and `$run/duckdb/run.log`. A dry run checks selection only.

## Run the requested workload

- **Other engines.** Follow the [engine guide](Databases/README.md) for each selected ID. [Native build commands](Databases/guides/build-native.md) use the pinned submodules. Docker engines use [locked images](Databases/guides/runtime-lock.json). Omit `--engines` only when all configured engines are ready.
- **Configuration.** Use [runner flags](Scripts/runners/README.md) or a local copy of [config.json](Scripts/runners/config.json). Defaults are one warmup, four measurements, all visible CPUs and 600 seconds per execution. Engines run sequentially. Use the user's experiment settings when provided.
- **Custom inputs.** Follow the [converter guide](Scripts/converters/README.md). Graph preparation reuses existing directories. Keep the source, ID maps, prepared graph and query suite together. Use fresh output paths for different inputs.
- **Wikidata.** [Fetch the reviewed translations](Queries/README.md#reviewed-wikidata-workload) and verify 247 IDs. [Download and project the graph](Datasets/README.md#wikidata) on the experiment host. Check disk and RAM first. Follow [the Wikidata guide](Scripts/runners/wikidata/README.md) for current PathRex or the historical queue. The latter requires the original database stores and pinned revisions.

## Verify and hand off

Run the changed engine on a small suite before a full experiment. Preserve the reviewed query semantics and record unsupported cases. Compare shared query IDs with matching answer metrics and check each engine's timer scope. Report the exact command, revisions, result path, successes, timeouts and failures.

Keep downloaded datasets, query files, local credentials, runtime directories and results out of Git. Stage explicit paths and check `git diff --cached --stat` and `git diff --cached --check`. Update submodule pins only when requested.
