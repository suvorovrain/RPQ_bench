from common import *
def wait(call):
    for i in range(90):
        try:return call()
        except Exception:
            if i==89:raise
            time.sleep(1)
def run(e,items):
    from neo4j import GraphDatabase,Query
    from neo4j.exceptions import Neo4jError
    name='wiki-final-neo'
    if not (extra/'db/full/neo4j/store/databases').is_dir():
        raise FileNotFoundError('Imported Neo4j data directory missing')
    docker('run','-d','--name',name,'--label','rpq.bench=wikidata-final','--memory','95g','--memory-swap','95g','-p','127.0.0.1:18587:7687','--user',f'{os.getuid()}:{os.getgid()}','-v',f'{extra}/db/full/neo4j/store:/data','-e','NEO4J_AUTH=none','-e','NEO4J_server_memory_heap_initial__size=512m','-e','NEO4J_server_memory_heap_max__size=8G','-e','NEO4J_server_memory_pagecache_size=40G','c7d25c0eeebf')
    try:
        with GraphDatabase.driver('bolt://127.0.0.1:18587',auth=None,connection_timeout=4) as driver:
            wait(driver.verify_connectivity)
            with driver.session() as session:
                def call(q,i):
                    try:
                        rs=session.run(Query(q[e],timeout=TIMEOUT_S))
                        n=sum(1 for _ in rs);m=rs.consume()
                    except Neo4jError as exc:
                        if exc.code.rsplit('.',1)[-1] in ('TransactionTimedOut','TransactionTimedOutClientConfiguration'):
                            raise QueryDeadline(str(exc)) from exc
                        raise
                    a=m.result_available_after;c=m.result_consumed_after
                    return n,dict(ms=a+c,available_ms=a,consumed_ms=c)
                iterate(e,items,call,'Bolt available+consumed')
    finally:docker('stop','-t','45',name,check=False);docker('rm',name,check=False)
