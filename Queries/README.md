# Query sources

## Download

```bash
git submodule update --init vendor/larpq
ls vendor/larpq/Datasets/{Wikidata/sparql-queries.txt,RPQBench/sparql-queries-templates.txt}
```

The [dataset commands](../Datasets/README.md) copy the catalogs into the corresponding dataset folders. To download just the original queries without Git, use the same pinned revision.

```bash
base=https://raw.githubusercontent.com/SparseLinearAlgebra/la-rpq/b321fb6c2dc2e089e9bab205579107ab51b6abb2/Datasets
curl -fL "$base/Wikidata/sparql-queries.txt" -o wikidata-queries.txt
curl -fL "$base/RPQBench/sparql-queries-templates.txt" -o rpqbench-templates.txt
```

Wikidata contains 660 numbered patterns. RPQBench templates contain paths without benchmark endpoints.

## Reviewed Wikidata workload

The benchmark uses reviewed translations of a subset of the original patterns. Download the pinned snapshot if your clone lacks it, then extract just the local inputs. Run from the repository root. Existing files are preserved and reported as conflicts.

```bash
rev=fafbb70e1d7a7da48f3f4c462630b984d72baf99
git cat-file -e "$rev^{commit}" 2>/dev/null || git fetch --no-tags origin "$rev"
git archive "$rev" Queries/wikidata Queries/wikidata-harder-common.csv \
  Results/wiki/20261129-wiki16-extra/catalog.json \
  Results/wiki/20261130-wiki247-night/catalog.json | tar -xkf -
python -c 'from Scripts.runners.wikidata.prepare import catalog; print(len(catalog()))'
```

Expect **247** IDs and 2,425 translated files. The translation validator reads the two historical catalogs. Only this README is tracked under `Queries/`.

Filter the 263 candidates in `Queries/wikidata-harder-common.csv` on `status=include` and membership in `engines`. The `reason` column records exclusions.

| Mode | Endpoint variables | Included |
| --- | --- | ---: |
| `con-any` | Fixed source, free target | 16 |
| `any-con` | Free source, fixed target | 210 |
| `any-any` | Both free | 21 |

Files follow `Queries/wikidata/<engine>/<mode>/q<ID>.<ext>`. Keep query files and catalogs local when adding suites.

| Engines | Format | Files per engine |
| --- | --- | ---: |
| DuckDB, PostgreSQL | SQL | 247 |
| Jena, MillenniumDB | SPARQL | 247 |
| Neo4j | Cypher | 247 |
| PathRex | Numbered pattern | 241 |
| Ring, RPQ-matrix, RPQ-matrix GB | Native TSV | 241 |
| LA-RPQ | Automaton TSV | 226 |

Six any-any patterns repeat the same variable at both ends and require diagonal results. Only the first three rows cover these. LA-RPQ has fixed-endpoint inputs only. File counts describe available translations, not successful runs. Compare engines on shared IDs with matching answer semantics.

- Wikidata LA-RPQ files use a zero-based fixed vertex, state count, start and final masks, reverse flag, transition count and triples after the ID. The basic4 driver expects a shorter format.
- The any-any and any-con SQL comes from the original overnight catalog. The [SQL converter](../Scripts/converters/general/queries.py) rebuilt the 16 con-any queries from saved automata. See the [SQL and Cypher checks](../Scripts/analyse/validate_wikidata_translations.py).

## Generated suites

The [general runner](../Scripts/runners/README.md) reads `Queries/<engine>/<dataset>/<suite>/manifest.json` and companion files. The [converter](../Scripts/converters/README.md) creates `basic4` from [four built-in cases](../Scripts/converters/general/prepare_250k.py) with IDs 1, 2, 3 and 5. These IDs are local to the suite. The [Wikidata runner](../Scripts/runners/wikidata/README.md) reads the reviewed files directly.
