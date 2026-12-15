from common import *
from graph_db import wait
import csv,io,re,uuid,urllib.request,urllib.parse,urllib.error
def http(url,text):
    data=text.encode()
    req=urllib.request.Request(url,data=data,headers={'Accept':'text/csv','Content-Type':'application/sparql-query'})
    with urllib.request.urlopen(req,timeout=TIMEOUT_S + 5) as res:
        if res.headers.get('X-SQL-State','00000')!='00000':raise RuntimeError('partial HTTP result '+str(res.headers))
        rows=csv.reader(io.TextIOWrapper(res,encoding='utf-8-sig',newline='')); head=next(rows)
        if text=='ASK {}':return 1
        assert [x.lstrip('?') for x in head] in (['s'],['t'],['s','t']),head
        n=0
        for row in rows:
            if len(row)!=len(head) or not all('http://example.org/' in v for v in row):raise ValueError('invalid RDF binding')
            n+=1
        return n
def mdb(e,items):
    state=unique('Results/wiki/wiki16-20261127/Results/wiki/*resume-millenniumdb/millenniumdb/millenniumdb-db-*')
    exe=base/'.rpq-runtime/build/millenniumdb/bin/mdb'
    f=here/('mdb-'+uuid.uuid4().hex+'.log')
    with f.open('w') as logf:
        proc=subprocess.Popen(['stdbuf','-oL','-eL',exe,'server',state,'--timeout',str(TIMEOUT_S),'--port','18345','--browser','false','--threads','16','--strings-dynamic','64MB','--strings-static','64MB','--tensors-dynamic','64MB','--tensors-static','64MB','--private-buffer','64MB','--versioned-buffer','64MB'],stdout=logf,stderr=logf)
        try:
            url='http://127.0.0.1:18345/sparql'
            wait(lambda:http(url,'ASK {}'))
            def call(q,i):
                off=f.stat().st_size
                http_error = None
                try:
                    n=http(url,q['sparql'])
                except urllib.error.HTTPError as exc:
                    if exc.code == 408:
                        raise QueryDeadline('MillenniumDB returned HTTP 408') from exc
                    http_error = exc
                except Exception as exc:
                    # A timeout after sending HTTP 200 can truncate the CSV stream.
                    http_error = exc
                for j in range(60):
                    with f.open() as stream:stream.seek(off);s=stream.read()
                    timeout = re.search(r'Worker \d+ timed out after \d+ ms',s)
                    if timeout:
                        raise QueryDeadline(timeout.group()) from http_error
                    m=re.search(r'Worker \d+ results: (\d+)\s+Parser\s*: ([\d.eE+-]+) ms\s+Optimizer\s*: ([\d.eE+-]+) ms\s+Execution\s*: ([\d.eE+-]+) ms',s)
                    if m:break
                    time.sleep(.05)
                if http_error is not None:
                    raise http_error
                assert m and q['sparql'] in s and int(m[1])==n,s[-1000:]
                a,b,c=map(float,m.groups()[1:]);return n,dict(ms=b+c,parser_ms=a,optimizer_ms=b,execution_ms=c)
            iterate(e,items,call,'MillenniumDB Optimizer+Execution')
        finally:
            proc.terminate()
            try:proc.wait(20)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
