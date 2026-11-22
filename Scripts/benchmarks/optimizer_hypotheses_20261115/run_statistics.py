#!/usr/bin/env python3
"""Exact relations, the production Rust model, and Pang section 7.2.5 sampling."""
import collections
import functools
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import time
from run_native import read_mm, compose, closure, GRAPH

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('RPQ_EXPERIMENT_ROOT',str(HERE.parent)))
OUT=ROOT/'statistics-results'

def relation_product(x,y):
    a,ai=x;b,bi=y
    core=compose(a,b)
    if ai:core|=b
    if bi:core|=a
    return core,ai and bi

def evaluate(expr,labels):
    if isinstance(expr,str):
        if expr.startswith('v:'):
            v=int(expr[2:]);return {(v,v)},False
        return labels[expr],False
    op,*children=expr
    a,ai=evaluate(children[0],labels)
    if op in ['star','plus']:return closure(a),ai or op=='star'
    b,bi=evaluate(children[1],labels)
    if op=='alt':return a|b,ai or bi
    if op=='seq':return relation_product((a,ai),(b,bi))
    if op=='lstar':return relation_product((closure(a),True),(b,bi))
    if op=='rstar':return relation_product((a,ai),(closure(b),True))
    raise ValueError(op)

def stats_of(rel,n):
    core,identity=rel
    return dict(nnz=n+sum(s!=t for s,t in core) if identity else len(core),
        rows=n if identity else len({s for s,t in core}),
        cols=n if identity else len({t for s,t in core}),
        core_nnz=len(core),has_identity=identity)

def iterations(body,reflexive):
    result=(set(),True) if reflexive else (body.copy(),False)
    sequence=[]
    for i in range(1000):
        p,pi=relation_product(result,(body,False));old=result
        result=(result[0]|p,result[1] or pi)
        # With a symbolic full I, a newly discovered diagonal pair is not a
        # newly inserted matrix entry. Compare relations, not decompositions.
        if result[1]:result=({(s,t) for s,t in result[0] if s!=t},True)
        sequence.append(len(result[0]))
        if result==old:return dict(iterations=i+1,core_growth=sequence)
    raise ValueError('nonconvergence')

def reverse(expr):
    if isinstance(expr,str):return expr
    if expr[0]=='seq':return ('seq',reverse(expr[2]),reverse(expr[1]))
    return (expr[0],*(reverse(c) for c in expr[1:]))

class DFA:
    """Thompson construction, subset determinization, then partition minimization."""
    def __init__(self,expr):
        epsilon=collections.defaultdict(set);edges=collections.defaultdict(lambda:collections.defaultdict(set));count=0
        def node():
            nonlocal count
            x=count;count+=1;return x
        def build(e):
            s,t=node(),node()
            if isinstance(e,str):edges[s][e].add(t)
            elif e[0]=='seq':
                p,q=build(e[1]);r,u=build(e[2]);epsilon[s].add(p);epsilon[q].add(r);epsilon[u].add(t)
            elif e[0]=='alt':
                for c in e[1:]:
                    p,q=build(c);epsilon[s].add(p);epsilon[q].add(t)
            elif e[0] in ['plus','star']:
                p,q=build(e[1]);epsilon[s].add(p);epsilon[q].update([p,t])
                if e[0]=='star':epsilon[s].add(t)
            else:raise ValueError(e)
            return s,t
        start,end=build(expr)
        def close(st):
            result=set(st);todo=list(st)
            while todo:
                for v in epsilon[todo.pop()]-result:result.add(v);todo.append(v)
            return frozenset(result)
        alphabet=sorted({l for st in edges.values() for l in st})
        states=[close({start})];ids={states[0]:0};trans=[];accept=[]
        for st in states:
            row={};accept.append(end in st)
            for label in alphabet:
                dest=close({t for v in st for t in edges[v][label]})
                if dest not in ids:ids[dest]=len(states);states.append(dest)
                row[label]=ids[dest]
            trans.append(row)
        groups=[int(x) for x in accept]
        while True:
            mapping={};updated=[]
            for i,row in enumerate(trans):
                signature=(accept[i],tuple(groups[row[l]] for l in alphabet))
                if signature not in mapping:mapping[signature]=len(mapping)
                updated.append(mapping[signature])
            if updated==groups:break
            groups=updated
        self.start=groups[0];self.accept={groups[i] for i,x in enumerate(accept) if x}
        self.transitions={groups[i]:{l:groups[j] for l,j in row.items()} for i,row in enumerate(trans)}
        self.dead={i for i,row in self.transitions.items() if i not in self.accept and all(j==i for j in row.values())}
    def exists(self,vertex,adj,budget=100000):
        def neighbors(v,q):
            for label,r in self.transitions[q].items():
                if r in self.dead:continue
                for dest in adj.get(label,{}).get(v,()):
                    yield dest,r
        seen={(vertex,self.start)};steps=0
        if self.start in self.accept:return True,steps,len(seen)
        stack=[iter(neighbors(vertex,self.start))]
        while stack:
            try:dest,r=next(stack[-1])
            except StopIteration:stack.pop();continue
            steps+=1
            if steps>budget:return None,steps,len(seen)
            if r in self.accept:return True,steps,len(seen)+1
            if (dest,r) not in seen:
                seen.add((dest,r));stack.append(iter(neighbors(dest,r)))
        return False,steps,len(seen)

def percentile(values,p):
    values=sorted(values);return values[min(len(values)-1,int((len(values)-1)*p))]

def main():
    OUT.mkdir(exist_ok=True)
    if (ROOT/'probe-original').exists() and not (ROOT/'extra-results/symbolic-identity-summary.json').exists():
        subprocess.run(['python3',str(HERE/'run_symbolic.py')],check=True)
    n,a=read_mm(GRAPH/'6.txt');_,b=read_mm(GRAPH/'9.txt')
    vertices=sorted({v for edge in a|b for v in edge});remap={v:i for i,v in enumerate(vertices)}
    compact=lambda rel:{(remap[s],remap[t]) for s,t in rel}
    datasets=[('real',n,{'a':a,'b':b}),('real_compact',len(vertices),{'a':compact(a),'b':compact(b)})]
    for name,aa,bb in [
        ('cycle64',{(i,(i+1)%64) for i in range(64)},{(i,(i+7)%64) for i in range(64)}),
        ('cycles2',{(i,i^1) for i in range(64)},{(i,(i+2)%64) for i in range(64)}),
        ('chain64',{(i,i+1) for i in range(63)},{(i,i+1) for i in range(32,63)}),
        ('join_disjoint',{(i,32+i) for i in range(16)},{(i,16+i) for i in range(16)}),
        ('join_aligned',{(i,32+i) for i in range(16)},{(32+i,16+i) for i in range(16)}),
        ('hub',{(i,0) for i in range(1,64)},{(0,i) for i in range(1,64)}),
        ('clique16',{(i,j) for i in range(16) for j in range(16) if i!=j},{(i,j) for i in range(8,24) for j in range(8,24) if i!=j}),
        ('rare_join',{(i,64+i) for i in range(64)},{(64,0)}),
    ]:
        datasets.append((name,128,{'a':aa,'b':bb}))
    expressions={
        'ab':('seq','a','b'),'aa':('seq','a','a'),'ba':('seq','b','a'),
        'union':('alt','a','b'),'star_a':('star','a'),'plus_a':('plus','a'),
        'plus_b':('plus','b'),'plus_ab':('plus',('seq','a','b')),
        'plus_union':('plus',('alt','a','b')),
        'q1_l':('lstar','a',('star','b')),
        'q1_r':('rstar',('star','a'),'b'),
        'q1_plain':('seq',('star','a'),('star','b')),
        'dag':('seq',('star','a'),('star','a')),
    }
    specifications=[];exact=[];membership_checks=0
    for name,dim,labels in datasets:
        labelstats={l:stats_of((r,False),dim) for l,r in labels.items()}
        for key,e in expressions.items():
            specification=dict(key=f'{name}:{key}',dataset=name,n=dim,labels=labelstats,expr=e,
                               optimize=(name=='real' and key in ['q1_plain','dag']))
            specifications.append(specification)
            exact.append(dict(key=specification['key'],dataset=name,expr=e,**stats_of(evaluate(e,labels),dim)))
        starts={s for s,t in labels['a']};ends={t for s,t in labels['a']}
        ac=closure(labels['a']);targets=sorted({t for s,t in ac})
        counts=collections.Counter(t for s,t in ac)
        selected=sorted(set(targets[:3]+targets[-3:]+[max(starts|ends)+1,max(counts,key=counts.get),
            max(v for edges in labels.values() for pair in edges for v in pair)+1]))
        for v in selected:
            e=('lstar','a',f'v:{v}');key=f'{name}:bound:{v}'
            specifications.append(dict(key=key,dataset=name,n=dim,labels=labelstats,expr=e,optimize=False))
            exact.append(dict(key=key,dataset=name,expr=e,**stats_of(evaluate(e,labels),dim),
                              first_hop=sum(t==v for s,t in labels['a'])))
    (OUT/'model-input.jsonl').write_text(''.join(json.dumps(s)+'\n' for s in specifications))
    (OUT/'exact.json').write_text(json.dumps(exact,indent=2)+'\n')
    with (OUT/'model-input.jsonl').open() as inp,(OUT/'model-output.jsonl').open('w') as out:
        subprocess.run([str(ROOT/'model-probe/target/release/rpq-cost-probe')],stdin=inp,stdout=out,check=True)
    estimates=[json.loads(s) for s in (OUT/'model-output.jsonl').read_text().splitlines()]
    lookup={r['key']:r for r in estimates}
    comparisons=[]
    for truth in exact:
        pred=lookup[truth['key']]
        comparisons.append({**truth,'predicted_nnz':pred['nnz'],'predicted_rows':pred['rows'],
            'predicted_cols':pred['cols'],'score':pred['score'],'dag_score':pred['dag_score'],
            'qerror':max(pred['nnz'],1)/max(truth['nnz'],1) if pred['nnz']>=truth['nnz'] else max(truth['nnz'],1)/max(pred['nnz'],1),
            'steps_a_estimated':pred.get('steps_a'),
            'ab_seq_nnz':pred.get('ab_seq_nnz'),'ab_closure_nnz':pred.get('ab_closure_nnz')})
    (OUT/'model-comparison.json').write_text(json.dumps(comparisons,indent=2)+'\n')
    depths=[]
    for name,dim,labels in datasets:
        for label,rel in labels.items():
            sources={s for s,t in rel};targets={t for s,t in rel};j=len(sources&targets)
            coefficient=j*len(rel)/max(len(sources)*len(targets),1)
            depth=6 if coefficient>=1 else (max(1,min(64,math.ceil(-math.log(max(len(rel),1))/math.log(coefficient)))) if coefficient>0 else 1)
            depths.append(dict(dataset=name,label=label,n=dim,
                metadata=stats_of((rel,False),dim),star=iterations(rel,True),plus=iterations(rel,False),
                pang_exact_join=j,pang_growth=coefficient,pang_depth=depth,
                pang_plus_estimate=sum(coefficient**i*len(rel) for i in range(depth)),actual_plus=len(closure(rel))))
    (OUT/'depths.json').write_text(json.dumps(depths,indent=2)+'\n')
    # Each trial samples uniformly WITH replacement from the targets of a label,
    # exactly the population of eq.33. Membership uses a minimal DFA on the full graph.
    trials=[];dfa_audits=[];bounded_audits=[]
    query_shapes=[('a','a'),('a','b'),('b','a'),('a',('seq','a','b')),
                  ('b',('seq','b','a')),('a',('plus','a')),('b',('plus','b')),
                  ('a',('plus',('alt','a','b'))),('a',('seq',('plus','a'),'b'))]
    for name,dim,labels in datasets:
        if name=='real_compact':continue
        adj={l:collections.defaultdict(list) for l in labels}
        for l,edges in labels.items():
            for s,t in sorted(edges):adj[l][s].append(t)
        for l,e in query_shapes:
            rel,identity=evaluate(e,labels);assert not identity
            sources={s for s,t in rel};population=sorted({t for s,t in labels[l]})
            join=set(population)&sources
            compile_start=time.perf_counter();dfa=DFA(e);compile_ms=1000*(time.perf_counter()-compile_start)
            support={}
            for v in population:
                found,steps,states=dfa.exists(v,adj);membership_checks+=1
                assert found==(v in sources),(name,e,v,found)
                support[v]=found
            qkey=f'{name}:{l}/{json.dumps(e)}'
            # Exact join size isolates residual error from uniform-degree assumptions.
            exact_card=len(compose(labels[l],rel))
            denominator=len(population)*max(len(sources),1)
            per_join=len(labels[l])*len(rel)/denominator
            dfa_audits.append(dict(key=qkey,population=len(population),join_true=len(join),card_true=exact_card,
                card_with_exact_join=len(join)*per_join,compile_ms=compile_ms,dfa_states=len(dfa.transitions)))
            for work_budget in [8,64,256]:
                answers=[dfa.exists(v,adj,work_budget)[0] for v in population]
                bounded_audits.append(dict(key=qkey,edge_budget=work_budget,probes=len(population),
                    unknown=sum(x is None for x in answers),yes=sum(x is True for x in answers),no=sum(x is False for x in answers)))
            for budget in [8,32,128,512]:
                for seed in range(24):
                    rng=random.Random(20261115+seed);sample=rng.choices(population,k=budget)
                    cached={};success=0;steps=0;unknown=0;start=time.perf_counter()
                    for v in sample:
                        if v not in cached:
                            cached[v],edges_seen,_=dfa.exists(v,adj);steps+=edges_seen
                        if cached[v] is None:unknown+=1
                        elif cached[v]:success+=1
                    elapsed=1000*(time.perf_counter()-start)
                    assert unknown==0
                    estimate=len(population)*success/budget
                    global_rng=random.Random(20261115+seed)
                    global_hits=sum(global_rng.randrange(dim) in join for _ in range(budget))
                    trials.append(dict(key=qkey,dataset=name,budget=budget,seed=seed,join_true=len(join),
                        join_estimate=estimate,card_true=exact_card,card_estimate=estimate*per_join,
                        false_zero=not success and bool(join),elapsed_ms=elapsed,unique_probes=len(cached),edges_seen=steps,
                        uniform_V_estimate=dim*global_hits/budget,uniform_V_false_zero=not global_hits and bool(join)))
    (OUT/'sampling-trials.json').write_text(json.dumps(trials,indent=2)+'\n')
    (OUT/'sampling-audit.json').write_text(json.dumps(dfa_audits,indent=2)+'\n')
    (OUT/'sampling-bounded.json').write_text(json.dumps(bounded_audits,indent=2)+'\n')
    summaries=[]
    for budget in [8,32,128,512]:
        records=[r for r in trials if r['budget']==budget]
        errors=[max(r['join_estimate'],1)/max(r['join_true'],1) if r['join_estimate']>=r['join_true'] else max(r['join_true'],1)/max(r['join_estimate'],1) for r in records]
        summaries.append(dict(budget=budget,trials=len(records),false_zeros=sum(r['false_zero'] for r in records),
            uniform_V_false_zeros=sum(r['uniform_V_false_zero'] for r in records),
            join_qerror_p50=statistics.median(errors),join_qerror_p95=percentile(errors,.95),
            probe_ms_p50=statistics.median(r['elapsed_ms'] for r in records),probe_ms_p95=percentile([r['elapsed_ms'] for r in records],.95)))
    (OUT/'sampling-summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    (OUT/'status.json').write_text(json.dumps(dict(stage='complete',models=len(comparisons),
        exact_membership_checks=membership_checks,sampling_trials=len(trials),datasets=[x[0] for x in datasets]),indent=2)+'\n')
    print(json.dumps(dict(sampling=summaries,status='complete')),flush=True)
    if os.environ.get('RPQ_LARGE_SAMPLING','1')=='1':
        subprocess.run(['python3',str(HERE/'run_large_sampling.py')],check=True)

if __name__=='__main__':main()
