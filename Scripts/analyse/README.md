# Summarize a run

Use the [Python environment](../../README.md#get-the-code-and-queries). Pass one [run directory](../runners/README.md#timeouts-and-output) containing `metadata.json`.

```bash
python -m Scripts.analyse.report Results/rpq_250k/*-first-run
```

Use `--tables-only` to skip plots or `--output DIR` to change the default `analysis/` destination.

| File | Contents |
| --- | --- |
| `summary.csv` | Per engine, query and timer scope, including mean, median, standard deviation, min and max in ms |
| `samples.csv` | Individual measurements |
| `summary.json` | Summary and failures |
| `timings-*.png` | Per-query plots by engine, with a logarithmic time axis |

Filter `chart=True` for the main series. Other rows contain auxiliary timings. Check `verification`, `count_metric` and [timer boundaries](../../Databases/README.md) before comparing. Millisecond-resolution clocks can report zero. Keep these samples in the tables. A missing result is never a zero.

The [historical Wikidata queue](../runners/wikidata/README.md) uses a separate per-ID result format.
