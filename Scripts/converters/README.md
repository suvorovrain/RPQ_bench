# Prepare inputs

Run from the repository root after [downloading the sources](../../Datasets/README.md).

## RPQBench

```bash
python -m Scripts.converters.general.dataset --bootstrap-250k
python -m Scripts.converters.general.queries
```

The first command builds `Datasets/rpq_250k/pathrex` (Matrix Market and ID maps) and `prepared` (manifest, CSV, RDF and native layouts). It reuses existing directories. Move both aside before changing graphs. Validate one adapter with `python -m Scripts.converters.general.inputs postgres`.

The second command writes [basic4](../../Queries/README.md#generated-suites) for all 15 engines. Use `--engines pathrex postgres` to restrict generation. A different suite must have a fresh name if its files differ.

## Custom queries

Use one `id,<source> expression ?target` per line with names from `vertices.txt` and `edges.txt`. Supported operators are `/ | * + ?` and parentheses. The converter builds an automaton and computes distinct target IDs by traversing the graph with it. The graph must fit in memory.

```bash
python -m Scripts.converters.general.queries --suite custom \
  --catalog Queries/pathrex/rpq_250k/basic4/pathrex.txt --engines duckdb pathrex
Scripts/runners/run_rpq250k --query-set custom --engines duckdb pathrex
```

For other inputs use `--manifest file.json` with a verified `queries` array. See [the writer](general/queries.py) and [validation](../runners/config.py).

- `con-any` needs `targets` and `count`. SQL and LA-RPQ also use automaton fields. RDF engines read `sparql`. Custom Cypher requires a `cypher` map with a `default` or engine-specific entry.
- Other modes require `mode`, `id`, `pattern` and a verified `target_count` for PathRex or `pair_count` for Ring and both matrix engines. Use distinct variables for two free endpoints. The general runner limits other adapters to fixed sources.

## Small RDF graphs

```bash
python -m Scripts.converters.general.dataset --dataset demo --source graph.nt --format nt
echo '1,<v1> (<rel1>)* ?t' > patterns.txt
python -m Scripts.converters.general.queries --dataset demo --suite demo \
  --graph Datasets/demo/prepared/pathrex --catalog patterns.txt --engines duckdb
```

Use `nt`, `n3` or `turtle`. [Normalization](general/prepare_rdf.py) assigns safe names to resources and predicates. Adapt the sample pattern using the new dictionaries. Add this entry under `datasets` in a [config copy](../runners/README.md#configuration) and run `python -m Scripts.runners --dataset demo --config my-config.json`.

```json
{
  "demo": {
    "prepared": "Datasets/demo/prepared",
    "graph": "Datasets/demo/prepared/pathrex",
    "query_set": "demo",
    "engines": ["duckdb"]
  }
}
```

For Wikidata use the [large graph procedure](../../Datasets/README.md#wikidata).
