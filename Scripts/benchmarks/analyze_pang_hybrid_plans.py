#!/usr/bin/env python3
"""Time forced native plans on the two real RPQBench matrices, retaining N."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import signal
import statistics
import subprocess
import sys
import time

try:
    from reproduce_wikidata_on_rpqbench import closure, compose, read_small_matrix
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from reproduce_wikidata_on_rpqbench import closure, compose, read_small_matrix


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2) + '\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--mm-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cases',default='q4_rewrite_l,q1_plain,q1_l,q1_r,q4_plain_inner,q4_rewrite_plain,q4_current')
    p.add_argument('--runs',type=int,default=4)
    p.add_argument('--warmups',type=int,default=1)
    p.add_argument('--timeout',type=int,default=600)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    n,a=read_small_matrix(args.mm_dir/'6.txt');nb,b=read_small_matrix(args.mm_dir/'9.txt');assert n==nb
    ca,cb=closure(a),closure(b)
    product_extra=ca|cb|compose(ca,cb)
    expected_q1=n+sum(s!=t for s,t in product_extra)
    target=125
    original_bound={(s-1,t-1) for s,t in closure(product_extra) if t==target}|{(target-1,target-1)}
    rewrite_bound={(s-1,t-1) for s,t in closure(a|b) if t==target}|{(target-1,target-1)}
    assert original_bound==rewrite_bound
    write(args.output/'oracle.json',dict(n=n,expected_q1_pairs=expected_q1,target_file_id=target,
                                       expected_q4_pairs=sorted(original_bound)))
    env=dict(os.environ,OMP_NUM_THREADS='4',OMP_DYNAMIC='FALSE',OMP_PROC_BIND='close',OMP_PLACES='cores')
    all_records=[]
    for case in args.cases.split(','):
        prefix=args.output/case
        expected=expected_q1 if case.startswith('q1_') else len(original_bound)
        native=[str(args.binary),str(args.mm_dir),case,str(args.runs),str(args.warmups),str(target-1),str(expected)]
        command=['systemd-run','--user','--scope','--quiet',f'--unit=pang-analysis-{case}-{time.time_ns()}',
                 '--property=MemoryMax=22G','--property=MemorySwapMax=0','/usr/bin/time','-v',*native]
        write(prefix.with_suffix('.command.json'),dict(command=command,threads=4))
        start=time.monotonic();status='ok'
        with prefix.with_suffix('.jsonl').open('w') as stdout,prefix.with_suffix('.stderr').open('w') as stderr:
            proc=subprocess.Popen(command,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
            try:
                code=proc.wait(timeout=args.timeout)
                if code:status='process_error'
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                code=proc.returncode;status='timeout'
        record=dict(case=case,status=status,exit_code=code,wall_seconds=time.monotonic()-start,
                    runs=args.runs,warmups=args.warmups)
        try:
            data=[json.loads(line) for line in prefix.with_suffix('.jsonl').read_text().splitlines()]
            assert len(data)==args.runs+args.warmups
            assert sum(d['warmup'] for d in data)==args.warmups
            for d in data:
                assert d['nnz']==expected and d['n']==n
                if not case.startswith('q1_'):
                    assert {tuple(pair) for pair in d['pairs']}==original_bound
            samples=[d['elapsed_ms'] for d in data if not d['warmup']]
            record.update(samples_ms=samples,mean_ms=statistics.mean(samples),median_ms=statistics.median(samples),
                          rsd_percent=100*statistics.stdev(samples)/statistics.mean(samples) if len(samples)>1 else None,
                          expected_nnz=expected,verified_pairs=not case.startswith('q1_'))
        except Exception as exc:
            record['status']='validation_error' if status=='ok' else status;record['error']=str(exc)
        write(prefix.with_suffix('.record.json'),record);all_records.append(record)
        write(args.output/'summary.json',all_records)
        print(json.dumps(record),flush=True)


if __name__=='__main__':main()
