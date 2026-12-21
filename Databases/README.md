# Benchmark engines

Choose an engine for [RPQBench](../README.md#first-run). Each link includes setup, an exact command, inputs and timing details. IDs are case-sensitive.

| Engine | CLI ID | Runtime | Graph | Query | Main timer |
| --- | --- | --- | --- | --- | --- |
| [PathRex](guides/pathrex.md) | `pathrex` | Native | Matrix Market | ID + RPQ | Prepare, optimize and execute |
| [LA-RPQ](guides/larpq.md) | `larpq` | Native | Integer triples | Automaton | NFA execution and materialization |
| [RPQ-matrix](guides/rpqmatrix.md) | `rpqmatrix` | Native | Integer triples | Native RPQ | Parse and solve |
| [RPQ-matrix GB](guides/rpqmatrixGB.md) | `rpqmatrixGB` | Native | GraphBLAS layout | Native RPQ | Parse, solve and materialize |
| [Ring-RPQ](guides/ring.md) | `ring` | Native | Integer triples | Ordered RPQs | Native query call |
| [DuckDB](guides/duckdb.md) | `duckdb` | Python | Edge CSV | Recursive SQL | Profile latency |
| [Kùzu](guides/kuzu.md) | `kuzu` | Python | Property CSV | Cypher | Execution |
| [Apache Jena](guides/jena.md) | `jena` | Docker + tools | N-Triples | SPARQL | TDB2 read transaction |
| [PostgreSQL](guides/postgres.md) | `postgres` | Docker | Edge CSV | Recursive SQL | Executor |
| [MillenniumDB](guides/millenniumdb.md) | `millenniumdb` | Native | N-Triples | SPARQL | Server execution |
| [Blazegraph](guides/blazegraph.md) | `blazegraph` | Docker + tools | N-Triples | SPARQL | QueryLog elapsed |
| [Virtuoso](guides/virtuoso.md) | `virtuoso` | Docker | N-Triples | SPARQL | Query log elapsed |
| [Neo4j](guides/neo4j.md) | `neo4j` | Docker | Property CSV | Cypher | Bolt run and stream |
| [Memgraph](guides/memgraph.md) | `memgraph` | Docker | Property CSV | Cypher | Plan execution |
| [FalkorDB](guides/falkordb.md) | `falkordb` | Docker | Property CSV | Cypher | Internal execution |

All adapters exclude initial graph loading and warmups from reported samples. Database adapters consume results and use engine metrics. **Timer boundaries differ.** For example, PathRex includes optimization and PostgreSQL reports planning separately.

[Runtime setup](guides/README.md) · [Native builds](guides/build-native.md) · [Wikidata coverage](../Queries/README.md#reviewed-wikidata-workload) · [Run options](../Scripts/runners/README.md)
