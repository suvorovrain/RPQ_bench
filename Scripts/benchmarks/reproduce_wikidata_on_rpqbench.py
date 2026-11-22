#!/usr/bin/env python3
"""Reproduce eight composite Wikidata query shapes on a full RPQBench graph.

Run prepare first, inspect query/profile JSON, then run sequential native pilots
or repeated measurements. Dataset inputs are never modified.
"""
import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import signal
import statistics
import subprocess
import time


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def read_small_matrix(path):
    with path.open() as f:
        lines = (line for line in f if line.strip() and not line.startswith('%'))
        n, _, count = map(int, next(lines).split())
        if count > 100_000:
            raise ValueError(f'{path}: seed label exceeds the small-relation bound')
        edges = {(int(row.split()[0]), int(row.split()[1])) for row in lines}
    return n, edges


def closure(edges):
    adjacent = defaultdict(set)
    for source, target in edges:
        adjacent[source].add(target)
    reached = set()
    for source in adjacent:
        todo = list(adjacent[source]); seen = set()
        while todo:
            target = todo.pop()
            if target in seen:
                continue
            seen.add(target); todo.extend(adjacent.get(target, ()))
        reached.update((source, target) for target in seen)
    return reached


def compose(left, right):
    index = defaultdict(set)
    for source, target in right:
        index[source].add(target)
    return {(source, target) for source, mid in left for target in index.get(mid, ())}


def prepare(args):
    args.output.mkdir(parents=True, exist_ok=True)
    labels = {}
    for line in (args.graph / 'edges.txt').read_text().splitlines():
        name, ident = line.rsplit(maxsplit=1)
        labels[name.strip('<>')] = int(ident)
    relations = {}; profile = []
    for label in ('coauthor', 'record', 'predecessor'):
        n, relation = read_small_matrix(args.graph / f'{labels[label]}.txt')
        relations[label] = relation
        closed = closure(relation)
        profile.append(dict(label=label, vertices=n, input_nnz=len(relation),
                            active_rows=len({s for s, t in relation}),
                            active_columns=len({t for s, t in relation}),
                            positive_closure_nnz=len(closed),
                            star_nnz=n + len({(s, t) for s, t in closed if s != t})))
    a, b, c = (relations[label] for label in ('coauthor', 'predecessor', 'record'))
    ca, cb = closure(a), closure(b)
    # Identity is represented implicitly over all n graph vertices.
    star_product_extra = ca | cb | compose(ca, cb)
    nested_extra = closure(star_product_extra)
    union = a | b | c
    targets = sorted({t for s, t in a}, key=lambda t: (-sum(v == t for s, v in union), t))
    t1 = targets[0]
    t2 = next(t for t in sorted({t for s, t in union}, key=lambda t: (-sum(v == t for s, v in union), t)) if t != t1)
    product = compose(a, b)
    if not product:
        raise ValueError('coauthor/predecessor product has no witness on this graph')
    ps, pt = min(product)
    source = min(s for s, t in compose(a, cb) | a)
    wanted = {t1, t2, pt, source}; names = {}
    with (args.graph / 'vertices.txt').open() as f:
        for line in f:
            name, ident = line.rsplit(maxsplit=1); ident = int(ident)
            if ident in wanted:
                names[ident] = name
                if len(names) == len(wanted):
                    break
    if len(names) != len(wanted):
        raise ValueError('missing endpoint names')
    def incoming(rel, target):
        return {s for s, t in rel if t == target}
    rows = [
        (152, 'any-any', '?x ((<coauthor>)*/(<predecessor>)*) ?y', n + len({(s,t) for s,t in star_product_extra if s != t})),
        (149, 'any-con', f'?x ((<record>|<predecessor>)|<coauthor>) {names[t1]}', len(incoming(union, t1))),
        (150, 'any-con', f'?x ((<record>|<predecessor>)|<coauthor>) {names[t2]}', len(incoming(union, t2))),
        (132, 'any-con', f'?x (((<coauthor>)*/(<predecessor>)*))+ {names[t1]}', len(incoming(nested_extra, t1) | {t1})),
        (624, 'any-con', f'?x (<predecessor>|(<coauthor>)*) {names[t1]}', len(incoming(b | ca, t1) | {t1})),
        (652, 'any-con', f'?x (<coauthor>/<predecessor>) {names[pt]}', len(incoming(product, pt))),
        (84, 'con-any', f'{names[source]} (<coauthor>/(<predecessor>)*) ?y', len({t for s,t in (a | compose(a, cb)) if s == source})),
        (357, 'any-con', f'?x (<record>|<coauthor>) {names[t1]}', len(incoming(c | a, t1))),
    ]
    queries = []
    for ident, (original, semantic, pattern, count) in enumerate(rows, 1):
        assert count > 0
        # Fixed endpoints give one pair per target/source. Any-any count is
        # a relation count; Pathrex result_count instead counts distinct targets.
        queries.append(dict(id=str(ident), wikidata_id=original, semantic=semantic,
                            pattern=pattern, expected_pairs=count,
                            expected_gb_pairs=count + (1 if semantic == 'any-any' else 0),
                            gb_padding_pairs=1 if semantic == 'any-any' else 0,
                            expected_pathrex_targets=n if semantic == 'any-any' else (1 if semantic == 'any-con' else count)))
    (args.output / 'pathrex.txt').write_text(''.join(f"{q['id']},{q['pattern']}\n" for q in queries))
    (args.output / 'matrix.tsv').write_text(''.join(f"{q['id']} {q['pattern']}#\n" for q in queries))
    write_json(args.output / 'queries.json', queries)
    write_json(args.output / 'matrix-profile.json', profile)
    write_json(args.output / 'preparation.json', dict(graph=str(args.graph.resolve()), vertices=n,
        labels=len(labels), seed_product_nnz=len(product),
        caveat='Wikidata 152 uses the same variable at both endpoints. This reproduction uses distinct variables to compare supported relation semantics, without claiming diagonal-only filtering.'))
    print(json.dumps(dict(queries=queries, profile=profile), ensure_ascii=False), flush=True)


def run(args):
    queries = json.loads((args.output / 'queries.json').read_text())
    if args.ids:
        queries = [q for q in queries if q['id'] in args.ids.split(',')]
    phase = args.output / args.phase; phase.mkdir(exist_ok=True)
    env = dict(os.environ, OMP_NUM_THREADS=str(args.threads), OMP_DYNAMIC='FALSE',
               OMP_PROC_BIND='close', OMP_PLACES='cores')
    records = []
    for q in queries:
        for engine in args.engines.split(','):
            name = f"q{q['id']}-{engine}"
            prefix = phase / name
            query = prefix.with_suffix('.query')
            result = prefix.with_suffix('.json')
            if engine == 'pang-hybrid':
                query.write_text(f"{q['id']},{q['pattern']}\n")
                command = [str(args.pathrex), 'bench', '-g', str(args.graph), '-q', str(query),
                    '--base-iri', 'http://example.org/', '-a', 'rpqmatrix', '-p', 'pang-hybrid',
                    '--runs', str(args.runs), '--warm-up-runs', str(args.warmups), '-o', str(result)]
            elif engine == 'gb':
                query.write_text(f"{q['id']} {q['pattern']}#\n")
                command = [str(args.gb), str(args.gb_dataset), str(query), '9', '150144666', str(args.runs), str(args.warmups)]
            else:
                raise ValueError(engine)
            # Real cgroup bound covers descendants and prevents host-wide OOM.
            command = ['systemd-run', '--user', '--scope', '--quiet',
                f'--unit=rpqrepro-{name}-{time.time_ns()}',
                f'--property=MemoryMax={args.memory_gib}G', '--property=MemorySwapMax=0',
                '/usr/bin/time', '-v', *command]
            start = time.monotonic()
            with prefix.with_suffix('.stdout').open('w') as stdout, prefix.with_suffix('.stderr').open('w') as stderr:
                proc = subprocess.Popen(command, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
                try:
                    code = proc.wait(timeout=args.timeout)
                    status = 'ok' if code == 0 else 'process_error'
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGTERM)
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL); proc.wait()
                    code = proc.returncode; status = 'timeout'
            record = dict(query=q, engine=engine, status=status, exit_code=code,
                          wall_seconds=time.monotonic()-start, command=command,
                          runs=args.runs, warmups=args.warmups, threads=args.threads)
            try:
                if status != 'ok':
                    raise ValueError(status)
                if engine == 'gb':
                    values = [line.split(';') for line in prefix.with_suffix('.stdout').read_text().splitlines() if line.startswith(q['id']+';')]
                    assert len(values) == args.runs + args.warmups
                    assert all(int(v[1]) == q.get('expected_gb_pairs', q['expected_pairs']) for v in values), ('wrong pair count', values)
                    record['samples_ms'] = [int(v[2])/1e6 for v in values[args.warmups:]]
                    record['mean_ms'] = statistics.mean(record['samples_ms'])
                else:
                    data = json.loads(result.read_text())
                    answer = data['results'][0]['algorithms']['rpqmatrix']
                    assert answer['status'] == 'ok', answer
                    assert answer['result_count'] == q['expected_pathrex_targets'], ('wrong target count', answer['result_count'])
                    raw = json.loads(result.with_suffix('.runs.json').read_text())['results'][0]['algorithms']['rpqmatrix']
                    for scope in ('total', 'ffi_only'):
                        samples = [v/1e6 for v in raw[scope+'_ns']]
                        assert len(samples) == args.runs
                        record[scope+'_samples_ms'] = samples
                        record[scope+'_mean_ms'] = statistics.mean(samples)
                record['verification'] = 'count_matches_independent_sparse_oracle'
                record['known_gb_padding_pairs'] = q.get('gb_padding_pairs', 0) if engine == 'gb' else 0
            except Exception as exc:
                if status == 'ok':
                    record['status'] = 'validation_error'
                record['error'] = str(exc)
            records.append(record)
            write_json(prefix.with_suffix('.record.json'), record)
            write_json(phase / 'records.json', records)
            print(json.dumps(record, ensure_ascii=False), flush=True)
    report(args.output, args.phase)



def run_batch(args):
    """Load the full graph once per engine; keep every query's raw samples."""
    queries=json.loads((args.output/'queries.json').read_text())
    if args.ids:queries=[q for q in queries if q['id'] in args.ids.split(',')]
    phase=args.output/args.phase;phase.mkdir(exist_ok=True)
    env=dict(os.environ,OMP_NUM_THREADS=str(args.threads),OMP_DYNAMIC='FALSE',OMP_PROC_BIND='close',OMP_PLACES='cores')
    for engine in args.engines.split(','):
        prefix=phase/('batch-'+engine);query=prefix.with_suffix('.query');result=prefix.with_suffix('.json')
        if engine=='pang-hybrid':
            query.write_text(''.join(q['id']+','+q['pattern']+'\n' for q in queries))
            native=[str(args.pathrex),'bench','-g',str(args.graph),'-q',str(query),'--base-iri','http://example.org/','-a','rpqmatrix','-p','pang-hybrid','--runs',str(args.runs),'--warm-up-runs',str(args.warmups),'-o',str(result),'--results-jsonl',str(prefix.with_suffix('.partial.jsonl'))]
        elif engine=='gb':
            query.write_text(''.join(q['id']+' '+q['pattern']+'#\n' for q in queries))
            native=[str(args.gb),str(args.gb_dataset),str(query),'9','150144666',str(args.runs),str(args.warmups)]
        else:raise ValueError(engine)
        command=['systemd-run','--user','--scope','--quiet',f'--unit=rpqrepro-batch-{engine}-{time.time_ns()}',f'--property=MemoryMax={args.memory_gib}G','--property=MemorySwapMax=0','/usr/bin/time','-v',*native]
        write_json(prefix.with_suffix('.command.json'),dict(command=command,environment={k:env[k] for k in ('OMP_NUM_THREADS','OMP_DYNAMIC','OMP_PROC_BIND','OMP_PLACES')}))
        start=time.monotonic();status='ok'
        with prefix.with_suffix('.stdout').open('w') as stdout,prefix.with_suffix('.stderr').open('w') as stderr:
            proc=subprocess.Popen(command,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
            try:
                code=proc.wait(timeout=args.timeout)
                if code!=0:status='process_error'
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                code=proc.returncode;status='timeout'
        native_results={};raw_results={}
        if engine=='pang-hybrid' and status=='ok':
            native_results={r['query_id']:r['algorithms']['rpqmatrix'] for r in json.loads(result.read_text())['results']}
            raw_results={r['query_id']:r['algorithms']['rpqmatrix'] for r in json.loads(result.with_suffix('.runs.json').read_text())['results']}
        for q in queries:
            record=dict(query=q,engine=engine,status=status,exit_code=code,batch_wall_seconds=time.monotonic()-start,runs=args.runs,warmups=args.warmups,threads=args.threads)
            try:
                if status!='ok':raise ValueError(status)
                if engine=='gb':
                    values=[line.split(';') for line in prefix.with_suffix('.stdout').read_text().splitlines() if line.startswith(q['id']+';')]
                    assert len(values)==args.runs+args.warmups,('sample count',len(values))
                    assert all(int(v[1])==q.get('expected_gb_pairs',q['expected_pairs']) for v in values),('wrong pair count',values)
                    record['samples_ms']=[int(v[2])/1e6 for v in values[args.warmups:]]
                    record['mean_ms']=statistics.mean(record['samples_ms'])
                else:
                    answer=native_results[q['id']];assert answer['status']=='ok',answer
                    assert answer['result_count']==q['expected_pathrex_targets'],('wrong target count',answer['result_count'])
                    for scope in ('total','ffi_only'):
                        samples=[v/1e6 for v in raw_results[q['id']][scope+'_ns']]
                        assert len(samples)==args.runs
                        record[scope+'_samples_ms']=samples;record[scope+'_mean_ms']=statistics.mean(samples)
                record['verification']='count_matches_independent_sparse_oracle'
                record['known_gb_padding_pairs']=q.get('gb_padding_pairs',0) if engine=='gb' else 0
            except Exception as exc:
                if status=='ok':record['status']='validation_error'
                record['error']=str(exc)
            write_json(phase/f"q{q['id']}-{engine}.record.json",record)
            print(json.dumps(record,ensure_ascii=False),flush=True)
    report(args.output,args.phase)


def report(output, phase):
    directory = output / phase
    records = [json.loads(p.read_text()) for p in directory.glob('q*-*.record.json')]
    by_key = {(r['query']['id'], r['engine']):r for r in records}
    rows = []
    for q in json.loads((output / 'queries.json').read_text()):
        a, b = (by_key.get((q['id'], engine), {}) for engine in ('pang-hybrid', 'gb'))
        row = dict(id=q['id'], wikidata_id=q['wikidata_id'], pattern=q['pattern'],
            gb_padding_affects_answer=bool(q.get('gb_padding_pairs',0)),
            pang_status=a.get('status','not_run'), gb_status=b.get('status','not_run'),
            pang_total_ms=a.get('total_mean_ms'), pang_exec_ms=a.get('ffi_only_mean_ms'), gb_ms=b.get('mean_ms'))
        for key, record, sample_key in [('pang_total', a, 'total_samples_ms'), ('pang_exec', a, 'ffi_only_samples_ms'), ('gb', b, 'samples_ms')]:
            samples = record.get(sample_key, [])
            if samples:
                row[key+'_median_ms'] = statistics.median(samples)
                row[key+'_rsd_percent'] = 100*statistics.stdev(samples)/statistics.mean(samples) if len(samples)>1 else None
        if a.get('status') == b.get('status') == 'ok':
            row['slowdown_total'] = row['pang_total_ms']/row['gb_ms']
            row['slowdown_exec'] = row['pang_exec_ms']/row['gb_ms']
        rows.append(row)
    write_json(directory / 'comparison.json', rows)
    with (directory/'comparison.csv').open('w') as f:
        fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    lines=['# Full RPQBench: pang-hybrid vs RPQ-matrix_GB', '',
        'Ratio = Pathrex mean / GB mean; values above 1 mean Pathrex is slower. Times are milliseconds. See the companion JSON/CSV for medians and sample RSD.', '',
        '| Query | Wikidata ID | Pang Total, ms | Pang Exec, ms | GB, ms | Total / GB | Exec / GB |',
        '|---|---:|---:|---:|---:|---:|---:|']
    def fmt(value):
        return '—' if value is None else f'{value:.6f}'
    for r in rows:
        ident=r['id']+(' †' if r['gb_padding_affects_answer'] else '')
        lines.append('| '+ ' | '.join([ident,str(r['wikidata_id']),fmt(r.get('pang_total_ms')),fmt(r.get('pang_exec_ms')),fmt(r.get('gb_ms')),fmt(r.get('slowdown_total')),fmt(r.get('slowdown_exec'))])+' |')
    lines += ['', '† GB pads matrices with one isolated vertex. The any-any star query consequently has one additional identity pair; treat its timing as diagnostic, not strict answer-equivalent reproduction.', '', '## Queries', '', '```text']
    lines += [q['id']+': '+q['pattern'] for q in json.loads((output/'queries.json').read_text())]
    lines += ['```', '']
    (directory/'comparison.md').write_text('\n'.join(lines))



def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare','run','report'])
    p.add_argument('--graph', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--pathrex', type=Path)
    p.add_argument('--gb', type=Path)
    p.add_argument('--gb-dataset', type=Path)
    p.add_argument('--runs', type=int, default=4)
    p.add_argument('--warmups', type=int, default=1)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--memory-gib', type=int, default=22)
    p.add_argument('--timeout', type=int, default=600)
    p.add_argument('--ids')
    p.add_argument('--batch', action='store_true')
    p.add_argument('--engines',default='pang-hybrid,gb')
    p.add_argument('--phase',default='measured')
    args=p.parse_args()
    if args.action=='prepare':prepare(args)
    elif args.action=='run':
        (run_batch if args.batch else run)(args)
    else:report(args.output,args.phase)


if __name__=='__main__':main()
