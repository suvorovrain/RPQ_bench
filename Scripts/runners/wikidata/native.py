from common import *
import re,uuid
def run(e,items):
    tmp=here/'attempts'/uuid.uuid4().hex;tmp.mkdir(parents=True)
    file=tmp/'queries.txt';text=[]
    for q in items:
        if e in ('pathrex','pathrex-old'): text.append(q['id']+','+q['native'])
        elif e in ('rpqmatrixGB','rpqmatrix'):text.append(q['matrix_text'])
        elif e=='ring':text.extend([q['ring_text']]*10)
        else: raise ValueError(e)
    file.write_text('\n'.join(text)+('' if e=='ring' else '\n'))
    data=base/'Datasets/wiki/prepared'; bin=here/'bin';by={q['id']:q for q in items}
    if e in ('pathrex','pathrex-old'):
        output=tmp/'samples.jsonl'
        args=[bin/e,'bench','-g',base/'Datasets/wiki/pathrex','-q',file,'--base-iri','http://example.org/','-a','rpqmatrix','-p','pang-hybrid','--runs','8','--warm-up-runs','2','--results-jsonl',output,'-o',tmp/'native.json']
    elif e=='rpqmatrix':args=[bin/'rpqmatrix',data/'matrix/graph.dat',file,'1393','609358925','8','2']
    elif e=='rpqmatrixGB':args=[bin/'gb',data/'matrix-gb/graph.dat',file,'1393','609358925','8','2']
    else: args=[bin/'ring-bench',data/'matrix/graph.dat',file]
    samples={k:[] for k in by}; current=None;ringrow=0
    def flush_px():
        if not output.exists():return
        for line in output.read_text().splitlines():
            d=json.loads(line);q=by[d['query_id']]
            if path(e,q).exists():continue
            t=d['samples']['total_ns'];f=d['samples']['ffi_only_ns']
            assert len(t)==len(f)==8 and all(x>0 for x in t+f) and d['query_text']==q['native']
            save(e,q,'measured',count=d['result_count'],scope='prepare+execute; materialized relation nnz outside timer',samples=[dict(ms=a/1e6,ffi_ms=b/1e6) for a,b in zip(t,f)])
    with open(tmp/'run.log','w') as logf, subprocess.Popen(['stdbuf','-oL','-eL',*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace') as proc:
        for line in proc.stdout:
            logf.write(line);logf.flush();line=line.strip()
            if e in ('pathrex','pathrex-old'):
                if m:=re.match(r'\[query #\d+\] id=(\d+)',line):
                    flush_px();current=by[m[1]];active(e,current)
                elif '[error]' in line and current:save(e,current,'error',reason=line)
            elif e in ('rpqmatrix','rpqmatrixGB') and (mark:=re.match(r'query (\d+), iteration ',line)):current=by[mark[1]];active(e,current)
            elif e=='ring' and (mark:=re.fullmatch(r'Ring input row (\d+)',line)):
                current=items[(int(mark[1])-1)//10];active(e,current)
            elif e in ('ring','rpqmatrixGB','rpqmatrix') and (m:=re.fullmatch(r'(\d+);(\d+);([-+.\deE]+)',line)):
                k,n,t=m.groups()
                if e=='ring':
                    ringrow+=1;assert int(k)==ringrow
                    k=items[(ringrow-1)//10]['id'];current=by[k];active(e,current)
                samples[k].append((int(n),dict(ms=float(t)/(1e6 if e!='ring' else 1))))
                if len(samples[k])==10:
                    if any(ph['ms']<=0 for _,ph in samples[k]):save(e,by[k],'error',reason='native timer zero or skipped input')
                    else:measured(e,by[k],samples[k],'native solver')
                    if e=='ring' and ringrow//10<len(items):current=items[ringrow//10];active(e,current)
        rc=proc.wait()
    if e in ('pathrex','pathrex-old'):flush_px()
    left=[q for q in items if not path(e,q).exists()]
    if left:
        if current not in left:
            raise RuntimeError(f'{e} exited {rc} outside an active query, see {tmp}/run.log')
        failed=current
        if rc==-14: reason=f'{TIMEOUT_S}s per execution (SIGALRM)'
        else: reason=f'native process exit {rc}; see {tmp.name}/run.log'
        save(e,failed,'timeout' if rc==-14 else 'error',reason=reason)
        if rc==0:
            for q in left:
                if not path(e,q).exists():save(e,q,'error',reason='missing native output')
