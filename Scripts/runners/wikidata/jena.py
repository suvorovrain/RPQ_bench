from common import *
import hashlib
import queue
import threading
import uuid

TIMEOUT_SECONDS = TIMEOUT_S

def watch(e, items, proc, logfile, kill_container, limit):
    events = queue.Queue()

    def read_output():
        try:
            for line in proc.stdout:
                events.put((time.monotonic(), line))
        finally:
            events.put((time.monotonic(), None))

    threading.Thread(target=read_output, daemon=True).start()
    by_id = {q['id']: q for q in items}
    current = None
    deadline = None
    iteration = None
    while True:
        try:
            wait = None if deadline is None else max(0, deadline - time.monotonic())
            arrived, line = events.get(timeout=wait)
            expired = deadline is not None and arrived >= deadline
        except queue.Empty:
            expired = True
        if expired:
            kill_container()
            save(e, current, 'timeout', limit_seconds=limit, iteration=iteration,
                 reason='external wall-clock limit; Jena container stopped')
            print(f"WATCHDOG;{current['id']};{iteration};{limit}", file=logfile, flush=True)
            return current
        if line is None:
            return current
        logfile.write(line)
        logfile.flush()
        fields = line.rstrip('\r\n').split(';')
        event = fields[0]
        if event == 'BEGIN':
            current = by_id[fields[1]]
            active(e, current)
            rows = []
        elif event == 'ITERATION':
            iteration = int(fields[2])
            deadline = arrived + limit
        elif event == 'TIMEOUT':
            deadline = None
            save(e, current, 'timeout', limit_seconds=limit, iteration=iteration,
                 reason='Jena QueryCancelledException')
        elif event == 'ERROR':
            deadline = None
            save(e, current, 'error', reason=';'.join(fields[2:])[:1500])
        elif event == 'TIMING':
            deadline = None
            _, key, index, count, parse_ns, exec_ns = fields
            assert key == current['id'] and len(rows) == int(index)
            rows.append((int(count), dict(ms=int(exec_ns)/1e6, parse_ms=int(parse_ns)/1e6)))
            if len(rows) == 10:
                measured(e, current, rows, 'Jena transaction after SPARQL parse')

def run(e,items):
    db=unique('Results/wiki/wiki16-20261127/Results/wiki/*resume-jena/jena/jena-tdb')
    tools=base/'.rpq-runtime/tools';work=here/'jena';work.mkdir(exist_ok=True)
    file=work/'queries.tsv';file.write_text(''.join(f"{q['id']}\t{q['sparql']}\n" for q in items))
    name='wiki-final-jena';img='3e3c176ffed1'
    version = hashlib.sha256((here/'NightJena.java').read_bytes()).hexdigest()[:16]
    classes = 'jena/classes-' + version
    (here/classes).mkdir(exist_ok=True)
    if not (here/classes/'NightJena.class').exists():
        docker('run','--rm','--user',f'{os.getuid()}:{os.getgid()}','-v',f'{here}:/night','-v',f'{tools}:/tools:ro',img,'javac','-proc:none','-cp','/tools/apache-jena-6.2.0/lib/*','-d',f'/night/{classes}','/night/NightJena.java')
    args=['sudo','-n','docker','run','--rm','--label','rpq.bench=wikidata-final','--name',name,'--memory','95g','--memory-swap','95g','-v',f'{db}:/db','-v',f'{work}:/night:ro','-v',f'{tools}:/tools:ro',img,'java','-Xmx24g','-cp',f'/night/classes-{version}:/tools/apache-jena-6.2.0/lib/*','NightJena','/db','/night/queries.tsv',str(TIMEOUT_SECONDS)]
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc, (work/(uuid.uuid4().hex+'.log')).open('w') as f:
        current = watch(e, items, proc, f, lambda: docker('kill', name, check=False), TIMEOUT_SECONDS)
        rc = proc.wait()
    if rc and current and not path(e,current).exists():save(e,current,'error',reason=f'JVM exit {rc}')
    if not current and rc:raise RuntimeError('TDB2 startup failed')
