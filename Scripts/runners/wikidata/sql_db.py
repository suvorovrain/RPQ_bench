from common import *
import threading
def run(e,items):
    if e=='postgres':
        import psycopg
        name='wiki-final-pg'
        docker('volume','inspect','rpq-wiki16-pg-20261127')
        docker('run','-d','--name',name,'--label','rpq.bench=wikidata-final','--memory','90g','--memory-swap','90g','-p','127.0.0.1:18542:5432','-v','rpq-wiki16-pg-20261127:/var/lib/postgresql','-e','POSTGRES_DB=rpq','74935e722416','-c','shared_preload_libraries=pg_stat_statements','-c','pg_stat_statements.track_planning=on')
        try:
            for i in range(90):
                try:
                    con=psycopg.connect(host='127.0.0.1',port=18542,user='postgres',password=os.environ['WIKI_PG_PASSWORD'],dbname='rpq',connect_timeout=2,autocommit=True,prepare_threshold=None)
                    break
                except psycopg.OperationalError:
                    if i==89:raise
                    time.sleep(1)
            with con:
                assert con.execute('select edges from wiki16_imported').fetchone()[0]==609358925
                con.execute(f'SET statement_timeout = {TIMEOUT_S * 1000}')
                con.execute("SET temp_file_limit = '32GB'")
                def stats():
                    # Monitoring connections also update the database-wide counters.
                    rows = con.execute("""
                        SELECT queryid, plans, calls, total_plan_time, total_exec_time
                        FROM pg_stat_statements
                        WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
                          AND toplevel AND query ILIKE 'WITH RECURSIVE %'
                    """)
                    return {key: (plans, calls, plan_ms, exec_ms)
                            for key, plans, calls, plan_ms, exec_ms in rows}
                def call(q,i):
                    before=stats()
                    with con.cursor() as cur:
                        # Keep result size bounded client-side while consuming all returned rows.
                        try:
                            n=sum(1 for _ in cur.stream(q['sql'],size=8192))
                        except psycopg.errors.QueryCanceled as exc:
                            if "statement timeout" in (exc.diag.message_primary or str(exc)):
                                raise QueryDeadline(str(exc)) from exc
                            raise
                    after=stats()
                    changes=[k for k,v in after.items() if v[1]-before.get(k,(0,0,0,0))[1]==1]
                    assert len(changes)==1, changes
                    k=changes[0]; plans,calls,p,x=[a-b for a,b in zip(after[k],before.get(k,(0,0,0,0)))]
                    assert plans==calls==1,(plans,calls)
                    return n,dict(ms=p+x,planning_ms=p,execution_ms=x)
                iterate(e,items,call,'pg_stat_statements planning+execution')
        finally: docker('stop','-t','45',name,check=False);docker('rm',name,check=False)
    else:
        import duckdb
        db=unique('Results/wiki/wiki16-20261127/Results/wiki/*duckdb-all/duckdb/duckdb.duckdb')
        con=duckdb.connect(str(db),read_only=True)
        con.execute("SET threads=16");con.execute("SET memory_limit='64GB'");con.execute("SET max_temp_directory_size='32GB'")
        con.execute("SET enable_profiling='json'");con.execute("SET profiling_mode='detailed'")
        target=here/'duck-profile.json'
        def call(q,i):
            target.unlink(missing_ok=True)
            con.execute(f"SET profiling_output='{target}'")
            t=threading.Timer(TIMEOUT_S,con.interrupt);t.start()
            try:
                cur=con.execute(q['sql']);n=0
                while rows:=cur.fetchmany(8192): n+=len(rows)
            except duckdb.InterruptException as exc:
                raise QueryDeadline(f'DuckDB interrupted at {TIMEOUT_S}s') from exc
            finally: t.cancel();t.join()
            m=json.loads(target.read_text());assert m['query_name']==q['sql']
            return n,dict(ms=m['latency']*1000)
        try:iterate(e,items,call,'DuckDB profile latency')
        finally:con.close()
