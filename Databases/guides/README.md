# Runtime setup

Start with the [repository and Python setup](../../README.md#get-the-code-and-queries) and [RPQBench inputs](../../Scripts/converters/README.md#rpqbench). Choose an [engine](../README.md) and run its command from the repository root. The adapter handles import, startup and shutdown.

- **Python** uses the [pinned packages](../../Scripts/runners/requirements.txt).
- **Native** engines use [these builds](build-native.md). Git submodule revisions determine the source versions.
- **Docker** images and Java downloads use [runtime-lock.json](runtime-lock.json). Its native binary hashes describe an earlier build.

## Docker

Use a local Docker daemon accessible without sudo. Confirm `docker info` works. Free the port listed in the engine guide. Docker can pull the selected image on first use. To prefetch all six images and both Java artifacts, run `python Scripts/runners/download_tools.py --images`.

## Java tools

Jena and Blazegraph also need Docker. Run `python Scripts/runners/download_tools.py` to download and verify both artifacts under `.rpq-runtime/tools/`. The runner uses Temurin 21 in a container.

## Input conventions

- SQL reads `prepared/csv/edges.csv` with `src,pid,dst` columns.
- Property graphs use `prepared/csv/nodes.csv` and `edges_<label>.csv`. [Cypher](../../Scripts/runners/cypher.py) comes from basic4 templates or the manifest. Missing translations are skipped.
- RDF engines use `prepared/rdf/graph.nt`, `pathrex/vertices.txt` and the manifest's `sparql` field. Generated `.rq` files are convenient for inspection.

The dated audits, smoke results and contracts in this directory document earlier runs. Use the [current runner](../../Scripts/runners/README.md) for new measurements.
