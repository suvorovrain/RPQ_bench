#!/usr/bin/env python3
"""Small native counterexamples and the actual previously built Rust loader audit."""
import json
import os
from pathlib import Path
import statistics
import subprocess
import hashlib
from run_native import write_mm, closure,read_mm,GRAPH

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT/'extra-results'

def main():
    OUT.mkdir(exist_ok=True);records=[]
    subprocess.run(['bash',str(HERE/'build_native.sh')],check=True)
    for name,a in [('cycle64',{(i,(i+1)%64) for i in range(64)}),('cycles2',{(i,i^1) for i in range(64)}),
                   ('chain64',{(i,i+1) for i in range(63)})]:
        ac=closure(a)
        for n in [128,1000000]:
            af=OUT/f'{name}-{n}.mtx';write_mm(af,n,a)
            for case in ['star_a','plus_a']:
                for mask in ['masked','unmasked']:
                    key=f'{name}-{n}-{case}-{mask}'
                    expected=n+sum(s!=t for s,t in ac) if case=='star_a' else len(ac)
                    command=[str(ROOT/'probe'),str(af),str(af),case,'csr','16','4','1','0',str(expected)]
                    env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE','RPQ_PROFILE':'1'}
                    if mask=='unmasked':env['RPQ_UNMASKED']='1'
                    with (OUT/(key+'.jsonl')).open('w') as out,(OUT/(key+'.stderr')).open('w') as err:
                        p=subprocess.run(command,stdout=out,stderr=err,env=env,timeout=120)
                    data=[json.loads(s) for s in (OUT/(key+'.jsonl')).read_text().splitlines()]
                    assert p.returncode==0 and len(data)==5
                    if expected<=4096:
                        pairs=ac|{(v,v) for v in range(n)} if case=='star_a' else ac
                        for d in data:assert set(map(tuple,d['pairs']))==pairs
                    records.append(dict(key=key,case=case,n=n,mask=mask,expected_nnz=expected,
                        total_ms=statistics.mean(d['total_ms'] for d in data if not d['warmup'])))
    (OUT/'native-summary.json').write_text(json.dumps(records,indent=2)+'\n')
    _,a=read_mm(GRAPH/'6.txt');_,b=read_mm(GRAPH/'9.txt');ca=closure(a);cu=closure(a|b)
    micro=[]
    for target in [102,124,209,46073772]:
        for case in ['bound_l','q4_rewrite_l']:
            pairs={(s,t) for s,t in (ca if case=='bound_l' else cu) if t==target}|{(target,target)}
            cmd=[str(ROOT/'probe-original'),str(GRAPH/'6.txt'),str(GRAPH/'9.txt'),case,'csc','16','200','20',str(target),str(len(pairs))]
            env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE'}
            key=f'micro-{case}-v{target}'
            with (OUT/(key+'.jsonl')).open('w') as out,(OUT/(key+'.stderr')).open('w') as err:
                subprocess.run(cmd,stdout=out,stderr=err,env=env,check=True,timeout=60)
            all_data=[json.loads(s) for s in (OUT/(key+'.jsonl')).read_text().splitlines()]
            for d in all_data:assert set(map(tuple,d['pairs']))==pairs
            data=[r for r in all_data if not r['warmup']]
            micro.append(dict(case=case,target=target,pairs=len(pairs),runs=200,warmups=20,
                total_ms_median=statistics.median(r['total_ms'] for r in data),total_ms_mean=statistics.mean(r['total_ms'] for r in data)))
    (OUT/'micro-summary.json').write_text(json.dumps(micro,indent=2)+'\n')
    symbolic=[]
    for compact in [True,False]:
        for storage in ['csr','csc']:
            files=(ROOT/'matrices/a-compact.mtx',ROOT/'matrices/b-compact.mtx') if compact else (GRAPH/'6.txt',GRAPH/'9.txt')
            dim=read_mm(files[0])[0];expected=dim+816
            key=f'symbolic-identity-{storage}-'+('compact' if compact else 'full')
            cmd=[str(ROOT/'probe-original'),str(files[0]),str(files[1]),'q1_positive',storage,'16','4','1','0',str(expected)]
            env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE'}
            with (OUT/(key+'.jsonl')).open('w') as out,(OUT/(key+'.stderr')).open('w') as err:
                subprocess.run(cmd,stdout=out,stderr=err,env=env,check=True,timeout=120)
            data=[json.loads(s) for s in (OUT/(key+'.jsonl')).read_text().splitlines()]
            if compact:
                aa=read_mm(files[0])[1];bb=read_mm(files[1])[1];pa=closure(aa);pb=closure(bb)
                from run_native import compose
                exact=pa|pb|compose(pa,pb)|{(v,v) for v in range(dim)}
                for d in data:assert set(map(tuple,d['pairs']))==exact
            symbolic.append(dict(storage=storage,n=dim,total_ms_mean=statistics.mean(d['total_ms'] for d in data if not d['warmup']),expected_nnz=expected))
    (OUT/'symbolic-identity-summary.json').write_text(json.dumps(symbolic,indent=2)+'\n')
    # One full-N repeat with completely unmodified production kernels checks
    # that the profiling hooks did not create the seconds-scale finding.
    key='uninstrumented-q1_l-csr'
    cmd=[str(ROOT/'probe-original'),str(GRAPH/'6.txt'),str(GRAPH/'9.txt'),'q1_l','csr','16','4','1','124','57761990']
    env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE'}
    with (OUT/(key+'.jsonl')).open('w') as out,(OUT/(key+'.stderr')).open('w') as err:
        subprocess.run(cmd,stdout=out,stderr=err,env=env,check=True,timeout=300)
    # Reuse the preserved binary linked to the unchanged ThreadScope implementation.
    # Only the input graph is new and tiny; no historical timing is reused.
    graph=OUT/'thread-graph';graph.mkdir(exist_ok=True)
    write_mm(graph/'1.txt',128,{(i,i+1) for i in range(63)})
    (graph/'edges.txt').write_text('<a> 1\n')
    (graph/'vertices.txt').write_text(''.join(f'<v{i}> {i+1}\n' for i in range(128)))
    probe='/home/suvorovrain/Projects/rpqbench-repro-20261101/optimizer-analysis/thread-scope-probe'
    audit=[]
    for threads in [4,16]:
        for bind in ['FALSE','close']:
            env={**os.environ,'OMP_NUM_THREADS':str(threads),'OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':bind,'OMP_PLACES':'cores'}
            p=subprocess.run([probe,str(graph)],capture_output=True,text=True,env=env,timeout=60)
            audit.append(dict(threads=threads,bind=bind,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
    (OUT/'thread-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    native_audit=[]
    for bind in ['FALSE','close']:
        env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':bind,'OMP_PLACES':'cores'}
        p=subprocess.run(['/home/suvorovrain/Projects/rpqbench-repro-20261101/optimizer-analysis/native-thread-probe'],capture_output=True,text=True,env=env,check=True)
        native_audit.append(dict(bind=bind,stdout=p.stdout))
    (OUT/'native-thread-audit.json').write_text(json.dumps(native_audit,indent=2)+'\n')
    metadata={}
    for name,cmd in [('cpu',['lscpu','-J']),('kernel',['uname','-a']),('gcc',['gcc','--version']),
                     ('rustc',['rustc','--version']),('memory',['free','-b'])]:
        metadata[name]=subprocess.run(cmd,capture_output=True,text=True,check=True).stdout
    metadata['files']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
        [ROOT/'probe',ROOT/'probe-original',ROOT/'model-probe/target/release/rpq-cost-probe',HERE/'prepared/original.c',HERE/'prepared/cost.rs',HERE/'prepared/instrumented.c']}
    (ROOT/'runtime.json').write_text(json.dumps(metadata,indent=2)+'\n')
    (OUT/'status.json').write_text(json.dumps(dict(stage='complete',native_cases=len(records),thread_cases=len(audit))))
    print(json.dumps(dict(extra_native=len(records),thread_audits=audit)),flush=True)

if __name__=='__main__':main()
