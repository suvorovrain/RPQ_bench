#!/usr/bin/env python3
"""Sequential factorial experiment; each child gets all CPUs. All responses checked."""
import collections
import json
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
GRAPH=Path(os.environ.get('RPQ_GRAPH_DIR','/home/suvorovrain/Projects/RPQ_bench/Datasets/rpqbench/pathrex'))
OUT=ROOT/'native-results'

def read_mm(path):
    with path.open() as f:
        line=next(s for s in f if not s.startswith('%'))
        n,_,count=map(int,line.split())
        edges={tuple(int(v)-1 for v in s.split()[:2]) for s in f if s.strip() and not s.startswith('%')}
    assert len(edges)==count
    return n,edges

def write_mm(path,n,edges):
    with path.open('w') as f:
        f.write(f'%%MatrixMarket matrix coordinate pattern general\n{n} {n} {len(edges)}\n')
        for a,b in sorted(edges):f.write(f'{a+1} {b+1}\n')

def compose(a,b):
    dest=collections.defaultdict(set)
    for s,t in b:dest[s].add(t)
    return {(s,t) for s,m in a for t in dest[m]}

def closure(a):
    adj=collections.defaultdict(set)
    for s,t in a:adj[s].add(t)
    result=set()
    for s in list(adj):
        reached=set();todo=list(adj[s])
        while todo:
            v=todo.pop()
            if v not in reached:reached.add(v);todo.extend(adj[v]-reached)
        result.update((s,t) for t in reached)
    return result

def main():
    OUT.mkdir(exist_ok=True)
    datasets=ROOT/'matrices';datasets.mkdir(exist_ok=True)
    n,a=read_mm(GRAPH/'6.txt');nb,b=read_mm(GRAPH/'9.txt');assert n==nb
    vertices=sorted({v for p in a|b for v in p}|{124})
    remap={v:i for i,v in enumerate(vertices)}
    ca,cb=closure(a),closure(b);cu=closure(a|b)
    extra=ca|cb|compose(ca,cb)
    def answer(case,target,dim,aa,bb):
        ac,bc=closure(aa),closure(bb)
        if case.startswith('q1_'):
            e=ac|bc|compose(ac,bc)
            return dim+sum(s!=t for s,t in e), e|{(v,v) for v in range(dim)} if dim<=4096 else None
        if case.startswith('q4_'):
            pairs={(s,t) for s,t in closure(aa|bb) if t==target}|{(target,target)}
        elif case=='bound_l' or case=='bound_plain':pairs={(s,t) for s,t in ac if t==target}|{(target,target)}
        elif case=='star_a':return dim+sum(s!=t for s,t in ac),ac|{(v,v) for v in range(dim)} if dim<=4096 else None
        elif case=='plus_a':pairs=ac
        elif case=='ab':pairs=compose(aa,bb)
        elif case=='union':pairs=aa|bb
        elif case=='dag':return dim+sum(s!=t for s,t in ac),ac|{(v,v) for v in range(dim)} if dim<=4096 else None
        else:raise ValueError(case)
        return len(pairs),pairs
    manifest=[]
    def add(group,case,storage='csr',variant='current',dim=n,target=124,compact=False,env_extra=None,force_remap=False):
        suffix='compact' if compact else str(dim)+('-remapped' if force_remap else '')
        remapped=compact or dim<n or force_remap
        ad={(remap[s],remap[t]) for s,t in a} if remapped else a
        bd={(remap[s],remap[t]) for s,t in b} if remapped else b
        actual_dim=len(vertices) if compact else dim
        actual_target=remap[target] if remapped else target
        af=datasets/f'a-{suffix}.mtx';bf=datasets/f'b-{suffix}.mtx'
        if not af.exists() or dim<n:write_mm(af,actual_dim,ad);write_mm(bf,actual_dim,bd)
        count,pairs=answer(case,actual_target,actual_dim,ad,bd)
        key=f'{group}-{case}-{storage}-{variant}-{suffix}-v{target}'
        env={}
        if case=='dag':env['RPQ_DAG_STAR']='1'
        if variant=='late-I':env['RPQ_LATE_IDENTITY']='1'
        if variant=='unmasked':env['RPQ_UNMASKED']='1'
        if env_extra:env.update(env_extra)
        manifest.append(dict(key=key,group=group,case=case,storage=storage,variant=variant,
                             n=actual_dim,target=actual_target,a=str(af),b=str(bf),
                             expected_nnz=count,expected_pairs=sorted(pairs) if pairs is not None and len(pairs)<=4096 else None,env=env))
    for storage in ['csr','csc']:
        for case in ['q1_l','q1_r','q1_plain','q4_l','q4_r','q4_plain']:
            add('factorial',case,storage)
            add('identity',case,storage,'late-I')
        for case in ['star_a','q1_l','q1_r']:
            add('masks',case,storage,'unmasked')
        for case in ['q1_l','q1_r','q1_plain']:
            add('padding',case,storage,compact=True)
            add('padding',case,storage,dim=1_000_000)
        for share in [True,False]:
            add('dag','dag',storage,'shared' if share else 'tree',
                env_extra={'RPQ_DAG_STAR':'1',**({} if share else {'RPQ_NO_SHARING':'1'})})
    targets=sorted(set([124, max(vertices)+1, max(collections.Counter(t for s,t in ca),key=collections.Counter(t for s,t in ca).get), next(v for v in vertices if not any(t==v for s,t in a))]))
    for target in targets:
        add('vertices','bound_l','csc',target=target)
        add('vertices','bound_plain','csc',target=target)
    # Same compact vertex IDs at all dimensions, isolating N from ID layout.
    add('padding-full','q1_l','csr',force_remap=True)
    # Small exact-result runs cover every forced alternative before full-N work.
    smoke=[]
    for storage in ['csr','csc']:
        for case in ['q1_l','q1_r','q1_plain','q4_l','q4_r','q4_plain','q4_rewrite_l','q4_rewrite_plain','star_a','plus_a','ab','union','bound_l','dag']:
            for variant in ['current','late-I','unmasked']:
                old=len(manifest);add('smoke',case,storage,variant,compact=True)
                smoke.append(manifest.pop())
    (OUT/'oracle.json').write_text(json.dumps(dict(n=n,a_edges=len(a),b_edges=len(b),active=len(vertices),
        a_plus=len(ca),b_plus=len(cb),ab=len(compose(a,b)),q1_extra=len(extra),q4_pairs=sorted({p for p in cu if p[1]==124}|{(124,124)}),
        targets=targets),indent=2)+'\n')
    random.Random(20261115).shuffle(manifest)
    jobs=smoke+manifest
    (OUT/'manifest.json').write_text(json.dumps(jobs,indent=2)+'\n')
    summaries=[]
    for i,job in enumerate(jobs):
        dest=OUT/job['key'];dest.mkdir(exist_ok=True)
        record_file=dest/'record.json'
        if record_file.exists():
            prior=json.loads(record_file.read_text())
            if prior.get('status')=='ok':summaries.append(prior);continue
            if prior.get('timeout'):summaries.append(prior);continue
        sm=job['group']=='smoke'
        runs,warmups=(1,0) if sm else (4,1)
        command=[str(ROOT/'probe'),job['a'],job['b'],job['case'],job['storage'],'16',str(runs),str(warmups),str(job['target']),str(job['expected_nnz'])]
        env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE','RPQ_PROFILE':'1',**job['env']}
        (dest/'command.json').write_text(json.dumps(dict(argv=command,env={k:env[k] for k in env if k.startswith(('OMP_','RPQ_'))}),indent=2)+'\n')
        (OUT/'status.json').write_text(json.dumps(dict(index=i,total=len(jobs),job=job['key'],time=time.time())))
        started=time.monotonic();record={**job,'runs':runs,'warmups':warmups}
        with (dest/'stdout.jsonl').open('w') as stdout,(dest/'stderr.log').open('w') as stderr:
            proc=subprocess.Popen(['/usr/bin/time','-v',*command],stdout=stdout,stderr=stderr,env=env,start_new_session=True)
            try:code=proc.wait(timeout=300)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL);code=proc.wait();record['timeout']=True
        record.update(exit_code=code,wall_s=time.monotonic()-started)
        try:
            data=[json.loads(line) for line in (dest/'stdout.jsonl').read_text().splitlines()]
            assert code==0,(code,record.get('timeout'))
            assert len(data)==runs+warmups
            for d in data:
                assert d['nnz']==job['expected_nnz']
                if job['expected_pairs'] is not None:assert sorted(map(tuple,d['pairs']))==sorted(map(tuple,job['expected_pairs']))
            samples=[d for d in data if not d['warmup']]
            record['status']='ok'
            for field in ['solve_ms','copy_ms','destroy_ms','total_ms']:
                values=[d[field] for d in samples]
                record[field+'_mean']=statistics.mean(values)
                record[field+'_rsd']=100*statistics.stdev(values)/statistics.mean(values) if len(values)>1 and statistics.mean(values) else None
            record['samples']=samples
        except Exception as exc:record.update(status='failed',error=repr(exc))
        record_file.write_text(json.dumps(record,indent=2)+'\n');summaries.append(record)
        (OUT/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
        print(json.dumps({k:record[k] for k in ['key','status','wall_s']}),flush=True)
        if sm and record['status']!='ok':raise SystemExit('Smoke verification failed')
    (OUT/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    (OUT/'status.json').write_text(json.dumps(dict(stage='complete',jobs=len(jobs),failed=sum(r['status']!='ok' for r in summaries))))

if __name__=='__main__':main()
