# Graph sources

Start with the [repository and Python setup](../README.md#get-the-code-and-queries). Run one acquisition method per dataset. The source command also copies the pinned [query catalog](../Queries/README.md) to `upstream-queries.txt`.

## RPQBench 250k

Generate 250,000 triples with [LD-RPQB](https://github.com/Mamenglu/LD-RPQB). Build in a fresh directory to avoid the bundled object files and sample graph.

```bash
git -C vendor/larpq submodule update --init Datasets/RPQBench/LD-RPQB
ld=vendor/larpq/Datasets/RPQBench/LD-RPQB/LD-RPQB
work=$(mktemp -d)
cp -r "$ld/src" "$work/"
make -C "$work/src" -B -j2
cp "$ld/bin/"*.txt "$work/src/rpqbench_gen" "$work/"
python -m Scripts.converters.general.sources rpq_250k --generator "$work/rpqbench_gen"
```

For an **existing graph**, use `python -m Scripts.converters.general.sources rpq_250k --local /path/to/rpqbench_250k.n3` instead. Omit `--local` and its argument if `Datasets/rpq_250k/rpqbench_250k.n3` already exists. Generation can change the graph. Use the same N3 file for comparisons.

Continue with the [first run](../README.md#first-run). The 250k count describes the input. The reference projection contains 24,225 vertices, 61,017 unique edges and 9 labels. The local reference N3 has SHA-256 `07e5990f72d74214a192ff066b9a01096ebd731ea703b163f9b22dde44e8a675`.

## Wikidata

Use the [MillenniumDB challenge](https://github.com/MillenniumDB/path-query-challenge) snapshot [truthy_direct_properties.nt.bz2 on Figshare](https://figshare.com/s/50b7544ad6b1f51de060). Install `curl` and `bzip2`. The following download supports resuming.

```bash
(
set -e
mkdir -p Datasets/wiki
wiki="$PWD/Datasets/wiki"
curl -fL --retry 5 -C - -o "$wiki/wikidata.nt.bz2" \
  'https://ndownloader.figshare.com/files/34816081?private_link=50b7544ad6b1f51de060'
test "$(stat -c %s "$wiki/wikidata.nt.bz2")" = 9153289264
bzip2 -dk "$wiki/wikidata.nt.bz2"
python -m Scripts.converters.general.sources wiki
)
```

For an existing uncompressed file, use `python -m Scripts.converters.general.sources wiki --local /path/to/wikidata.nt`. The `--url` option only accepts a direct, uncompressed graph.

### Project and index

Use a large host. Allow space for roughly 150 GB of raw NT, 19 GB of projected edges and 11 GB of matrices, plus any database imports. `remove-dups` keeps unique lines in RAM. The Wikidata filter retains Q–P–Q edges with direct properties. Keep input order to preserve numeric IDs.

```bash
(
set -eo pipefail
wiki="$PWD/Datasets/wiki"
test ! -e "$wiki/pathrex"
test ! -e "$wiki/prepared"
tools="$PWD/vendor/larpq/Scripts"
(cd vendor/larpq/Datasets/Wikidata && sh ./truncate "$wiki/wikidata.nt") \
  | python "$tools/deprefix-nt" | python "$tools/remove-dups" > "$wiki/wikidata.projected.nt"
python "$tools/nt-to-mm" "$wiki/wikidata.projected.nt" "$wiki/pathrex"
python -m Scripts.converters.general.prepare_matrix "$wiki/pathrex" "$wiki/prepared" \
  --base-iri http://example.org/
python -m Scripts.converters.general.dataset --dataset wiki --engine rpqmatrixGB
)
```

Use fresh output paths. Check `prepared/manifest.json` against **91,601,734 vertices and 609,358,925 edges** before using the reviewed queries. `prepare_matrix` creates the GraphBLAS layout with links to the PathRex matrices. Add `--copy` for a standalone index. Database imports require additional files.

Continue with [Wikidata runs](../Scripts/runners/wikidata/README.md).
