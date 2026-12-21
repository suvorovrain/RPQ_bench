# Wikidata runs

[Download and project the graph](../../../Datasets/README.md#wikidata) and [restore the reviewed queries](../../../Queries/README.md#reviewed-wikidata-workload). The local workload uses one query per file. The general runner's `wiki/benchmark` manifests are separate and must be supplied explicitly.

## Current PathRex

[Build PathRex](../../../Databases/guides/build-native.md#pathrex). From the repository root, collect all 241 supported queries in schedule order. Use a fresh output directory for each run.

```bash
mkdir -p Results/wiki
out=$(mktemp -d Results/wiki/pathrex-XXXXXXXX)
python - <<'PY' > "$out/queries.txt"
from Scripts.runners.wikidata.prepare import catalog
rows = [q for q in catalog() if "native" in q]
assert len(rows) == 241
for q in rows:
    print(q["id"], q["native"], sep=",")
PY
echo "$out"
RPQ_QUERY_TIMEOUT_S=600 OMP_NUM_THREADS=16 \
  Databases/pathrex/target/release/pathrex bench \
  -g Datasets/wiki/pathrex --format mm -q "$out/queries.txt" \
  --base-iri=http://example.org/ -a rpqmatrix -p pang-hybrid \
  --warm-up-runs 2 --runs 8 --checkpoint "$out/checkpoint.json" \
  --results-jsonl "$out/samples.jsonl" -o "$out/summary.json"
```

Set the thread budget for your machine. The CLI appends completed queries to `samples.jsonl`. Use `samples.total_ns` for preparation plus execution. An alarm can terminate the process. For an interrupted run, keep the same files and query order and repeat the benchmark command with `--resume`. A timed-out query can time out again.

The stock CLI reports distinct reachable targets. For any-con and any-any queries this can differ from the pair count used in the historical experiment.

## Historical catch-up queue

This workflow requires the **original benchmark disk**. [schedule.csv](schedule.csv) marks each engine and ID as `run` or `reuse`. Only `run` jobs execute. Earlier results stay in their original directories. A blank `expected_count` means no independent count was available.

[build.py](build.py) checks for PathRex `4a26b3b` and `bb13874` and changes both drivers to report materialized pair counts. The current checkout pins a newer revision. Create a separate checkout for the historical package.

```bash
work=$(mktemp -d)
git clone --no-checkout . "$work/repo"
cd "$work/repo"
git checkout --detach 92d8c35
git submodule update --init Databases/rpq-matrix Databases/rpq-matrix_GB Databases/ring-rpq
git submodule update --init --recursive Databases/pathrex
Scripts/runners/wikidata/package.sh "$work/release"
echo "$work/release"
```

Copy the release directory to the original host. The scripts need the original `Datasets/wiki`, `Results/wiki` stores, `.rpq-runtime`, native libraries and locked images. Database jobs use passwordless `sudo -n docker`. Export `WIKI_PG_PASSWORD` for the existing PostgreSQL volume. The runner checks for 16 available CPUs with SMT off.

From the release directory, stage and build once.

```bash
python3 code/Scripts/runners/wikidata/prepare.py run --data-root "$HOME/RPQ_bench"
ln -s ../sources run/src
python3 code/Scripts/runners/wikidata/build.py run
```

On `made-in-heaven-v2` replace the last command with `code/Scripts/runners/wikidata/build_madeinheaven.sh run` to reuse that host's static GraphBLAS 10.3.1 build.

```bash
"$HOME/RPQ_bench/.rpq-runtime/venv/bin/python" run/run.py
```

Use `--engines postgres duckdb` for a subset. The [queue](run.py) runs engines sequentially with two warmups and eight measurements. The first 600 s timeout ends that engine's series for the ID. Check `run/status.log` and `run/results/<engine>/<id>.json`. Restarting skips IDs with saved results, including errors and timeouts.
