#!/usr/bin/env python3
"""Pang membership sampling on denser RPQBench labels; no closure materialization."""
import collections
import json
import os
from pathlib import Path
import random
import resource
import statistics
import time
from run_native import GRAPH
from run_statistics import DFA,percentile

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('RPQ_EXPERIMENT_ROOT',str(HERE.parent)))
OUT=ROOT/'large-sampling-results'

def main():
    OUT.mkdir(exist_ok=True);labels={'r':3,'c':4,'e':5,'a':6,'b':9}
    adj={};ends={};metadata={};started=time.perf_counter()
    for label,index in labels.items():
        graph=collections.defaultdict(set);targets=set();edges=0
        with (GRAPH/f'{index}.txt').open() as f:
            line=next(s for s in f if not s.startswith('%'));n,_,expected=map(int,line.split())
            for s in f:
                if not s.strip() or s.startswith('%'):continue
                u,v=map(int,s.split()[:2]);u-=1;v-=1;graph[u].add(v);targets.add(v);edges+=1
        assert edges==expected
        adj[label]=dict(graph);ends[label]=targets
        metadata[label]=dict(n=n,nnz=edges,rows=len(graph),cols=len(targets),file=str(GRAPH/f'{index}.txt'))
        print(json.dumps(dict(loaded=label,**metadata[label])),flush=True)
    load_ms=1000*(time.perf_counter()-started)
    support_cache={}
    def sources(expr):
        key=json.dumps(expr)
        if key in support_cache:return support_cache[key]
        if isinstance(expr,str):result=set(adj[expr])
        elif expr[0]=='seq' and isinstance(expr[1],str):
            tail=sources(expr[2]);result={v for v,neighbors in adj[expr[1]].items() if not neighbors.isdisjoint(tail)}
        elif expr[0]=='alt':result=sources(expr[1])|sources(expr[2])
        elif expr[0]=='plus':result=sources(expr[1])
        else:raise ValueError(expr)
        support_cache[key]=result;return result
    queries=[('r','r'),('r','c'),('c','r'),('c','c'),('e','r'),('r','e'),('a','r'),('r','a'),
             ('r',('seq','r','r')),('r',('seq','r','c')),('c',('seq','c','r')),('c',('seq','r','c')),
             ('r',('seq','r',('seq','c','r'))),('c',('plus',('seq','r','c')))]
    audits=[];trials=[]
    for label,expr in queries:
        key=f'{label}/{json.dumps(expr)}';truth=sources(expr);population=sorted(ends[label]);actual=len(ends[label]&truth)
        begin=time.perf_counter();dfa=DFA(expr);compile_ms=1000*(time.perf_counter()-begin)
        audits.append(dict(key=key,source_label=label,expr=expr,population=len(population),join_true=actual,dfa_states=len(dfa.transitions),compile_ms=compile_ms))
        for size in [32,128,512,2048]:
            for seed in range(24):
                sample=random.Random(20261115+seed).choices(population,k=size)
                cache={};steps=0;found=0;begin=time.perf_counter()
                for v in sample:
                    if v not in cache:
                        result,work,_=dfa.exists(v,adj,budget=10_000_000);steps+=work
                        assert result is not None and result==(v in truth),(key,v,result)
                        cache[v]=result
                    found+=cache[v]
                elapsed=1000*(time.perf_counter()-begin);estimate=len(population)*found/size
                error=max(estimate,1)/max(actual,1) if estimate>=actual else max(actual,1)/max(estimate,1)
                trials.append(dict(key=key,budget=size,seed=seed,population=len(population),join_true=actual,
                    join_estimate=estimate,qerror=error,false_zero=not found and actual>0,elapsed_ms=elapsed,edges_seen=steps,unique_probes=len(cache)))
        print(json.dumps(dict(completed=key,join_true=actual,population=len(population))),flush=True)
    summaries=[]
    for size in [32,128,512,2048]:
        data=[r for r in trials if r['budget']==size]
        positive=[r for r in data if r['join_true']>0]
        summaries.append(dict(budget=size,trials=len(data),positive_trials=len(positive),false_zeros=sum(r['false_zero'] for r in data),
            positive_qerror_p50=statistics.median(r['qerror'] for r in positive),positive_qerror_p95=percentile([r['qerror'] for r in positive],.95),
            probe_ms_p50=statistics.median(r['elapsed_ms'] for r in data),probe_ms_p95=percentile([r['elapsed_ms'] for r in data],.95)))
    for filename,data in [('metadata.json',metadata),('audit.json',audits),('trials.json',trials),('summary.json',summaries)]:
        (OUT/filename).write_text(json.dumps(data,indent=2)+'\n')
    (OUT/'status.json').write_text(json.dumps(dict(stage='complete',trials=len(trials),queries=len(queries),
        load_ms=load_ms,peak_rss_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024**2),indent=2)+'\n')
    print(json.dumps(dict(summary=summaries,status='complete')),flush=True)

if __name__=='__main__':main()
