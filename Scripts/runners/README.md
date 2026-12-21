# Run a benchmark

Complete [graph and query preparation](../converters/README.md) and [engine setup](../../Databases/README.md). Run from the repository root with the venv active.

```bash
Scripts/runners/run_rpq250k --dry-run
Scripts/runners/run_rpq250k --engines duckdb --queries 1 3 --name smoke
Scripts/runners/run_rpq250k --engines pathrex rpqmatrixGB --threads all \
  --warmups 2 --runs 8 --timeout-s 600 --name comparison
```

Omit `--engines` to run the configured list sequentially (all 15 for `rpq_250k`). `--dry-run` checks manifests and prints the selection. It does not start engines or verify binaries. Use `python -m Scripts.runners --dataset NAME` for other configured datasets. The [reviewed Wikidata files](wikidata/README.md) use a separate workflow.

## Configuration

Copy [config.json](config.json) and pass `--config my-config.json`. Paths inside the config are relative to the repository root.

| Key | Meaning |
| --- | --- |
| `defaults` | 1 warmup, 4 measured runs, all visible CPUs, 600 seconds per execution, no Docker memory limit |
| `defaults.runtime` | Tools and local builds under `.rpq-runtime` |
| `datasets.<name>` | `prepared`, `graph`, ordered `engines` and `query_set` |
| `competitors.<id>` | Global engine options |
| `datasets.<name>.competitors.<id>` | Per-dataset overrides |

For different query lists, merge this object into `datasets.rpq_250k`.

```json
{
  "engines": ["pathrex", "duckdb"],
  "competitors": {
    "pathrex": {"query_ids": ["1", "3"], "optimizer": "pang-hybrid"},
    "duckdb": {"query_ids": ["2"], "query_set": "basic4"}
  }
}
```

`query_dir` points to a specific suite directory. CLI flags take precedence. `--queries` applies the same IDs to every selected engine. `--query-set` forces the standard suite path even when `query_dir` is set. `--threads N` requests a CPU budget. Actual parallelism depends on the engine.

## Timeouts and output

`--timeout-s` applies separately to each warmup and measurement. Imports and builds have separate limits. Some clients allow five extra seconds for cancellation. A failed adapter stops its series. The runner continues with the next engine and exits nonzero if any failed.

Look in `Results/<dataset>/<UTC timestamp>-<name>/`.

- `info.txt`, `metadata.json` and `config.json` record commands, revisions and settings.
- `<engine>/` contains `queries/`, `run.log`, `result.json` and engine-specific artifacts.
- [Reports](../analyse/README.md) use `samples_ms` and `scope`. See [timers by engine](../../Databases/README.md) before comparing values.

## Local legacy replay

Only checkouts with the local `prepare_wiki247` helper and the `20261130-wiki247-night` archive support `Scripts/runners/prepare_wiki247 Results/wiki/wiki247-timeout-10m`. It snapshots `defaults.timeout_s` in `timeout.json`. On the original host with its stores and indices, run `python3 build.py` then `python3 bench_queue.py` inside the new directory.
