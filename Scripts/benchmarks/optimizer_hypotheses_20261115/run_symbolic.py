#!/usr/bin/env python3
"""A*B* via positive closures, with a single final materialization of I."""
import json
import os
from pathlib import Path
import statistics
import subprocess
from run_native import read_mm,compose,closure,GRAPH

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT/'extra-results'

def main():
    OUT.mkdir(exist_ok=True)
    if (OUT/'symbolic-identity-summary.json').exists():return
    subprocess.run(['bash',str(HERE/'build_native.sh')],check=True)
    records=[]
    for compact in [True,False]:
        for storage in ['csr','csc']:
            files=(ROOT/'matrices/a-compact.mtx',ROOT/'matrices/b-compact.mtx') if compact else (GRAPH/'6.txt',GRAPH/'9.txt')
            dim,aa=read_mm(files[0]);_,bb=read_mm(files[1]);pa=closure(aa);pb=closure(bb)
            extra=pa|pb|compose(pa,pb);expected=dim+sum(s!=t for s,t in extra)
            key=f'symbolic-identity-{storage}-'+('compact' if compact else 'full')
            cmd=[str(ROOT/'probe-original'),str(files[0]),str(files[1]),'q1_positive',storage,'16','4','1','0',str(expected)]
            env={**os.environ,'OMP_NUM_THREADS':'16','OMP_DYNAMIC':'FALSE','OMP_PROC_BIND':'FALSE'}
            with (OUT/(key+'.jsonl')).open('w') as out,(OUT/(key+'.stderr')).open('w') as err:
                subprocess.run(cmd,stdout=out,stderr=err,env=env,check=True,timeout=120)
            data=[json.loads(s) for s in (OUT/(key+'.jsonl')).read_text().splitlines()]
            if compact:
                exact=extra|{(v,v) for v in range(dim)}
                for d in data:assert set(map(tuple,d['pairs']))==exact
            records.append(dict(storage=storage,n=dim,total_ms_mean=statistics.mean(d['total_ms'] for d in data if not d['warmup']),expected_nnz=expected))
    (OUT/'symbolic-identity-summary.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(dict(symbolic_identity=records)),flush=True)

if __name__=='__main__':main()
