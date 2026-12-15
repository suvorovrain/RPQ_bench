from pathlib import Path
import json,sys,os,time,subprocess
from datetime import datetime,timezone
here=Path(__file__).resolve().parent
os.chdir(here)
base=(here/'data-root').resolve(strict=True)
TIMEOUT_S = json.loads((here/'timeout.json').read_text())['timeout_s']
if type(TIMEOUT_S) is not int or not 1 <= TIMEOUT_S <= 2147483:
    raise ValueError('invalid timeout_s')
os.environ['RPQ_QUERY_TIMEOUT_S'] = str(TIMEOUT_S)
extra=base/'Results/wiki/wiki16-extra-29'

qs=json.loads((here/'catalog.json').read_text())
def now(): return datetime.now(timezone.utc).isoformat()
def docker(*args,check=True):
    return subprocess.run(['sudo','-n','docker',*map(str,args)],text=True,capture_output=True,check=check,timeout=140).stdout
def log(msg):
    with open('status.log','a') as f: print(now(),msg,file=f,flush=True)
def path(engine,q):return here/'results'/engine/(q['id']+'.json')
def save(engine,q,status,**more):
    f=path(engine,q); f.parent.mkdir(parents=True,exist_ok=True)
    data=dict(time=now(),engine=engine,id=q['id'],status=status,timeout_s=TIMEOUT_S,**more)
    if status == 'measured':
        expected = q.get('expected_count')
        data['expected_count'] = expected
        if expected is not None and data['count'] != expected:
            data['status'] = 'wrong_count'
    tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False));tmp.replace(f)
def active(e,q):
    (here/'active.json').write_text(json.dumps(dict(time=now(),engine=e,id=q['id'])))
def measured(e,q,rows,scope):
    import math
    assert len(rows)==10 and len(set(n for n,ph in rows))==1
    assert all(math.isfinite(ph['ms']) and ph['ms']>=0 for _,ph in rows)
    save(e,q,'measured',count=rows[0][0],scope=scope,samples=[ph for _,ph in rows[2:]])
class QueryDeadline(Exception):
    """The engine or the benchmark timer cancelled this execution."""


def iterate(e,items,call,scope):
    for q in items:
        active(e,q)
        rows = []
        try:
            for i in range(10):
                rows.append(call(q,i))
            measured(e,q,rows,scope)
        except QueryDeadline as x:
            save(e,q,'timeout',iteration=len(rows),limit_seconds=TIMEOUT_S,reason=str(x))
        except Exception as x: save(e,q,'error',reason=repr(x)[:1500])
def unique(pattern):
    v=list(base.glob(pattern));assert len(v)==1,(pattern,v);return v[0]
