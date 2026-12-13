WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,62,2),(0,41,1),(1,41,1),(2,62,2)),
reach(s,v,q) AS (SELECT e.src,e.dst,tr.b FROM edges e JOIN tr ON tr.p=e.pid AND tr.a=0
    UNION
    SELECT reach.s,e.dst,tr.b
    FROM reach JOIN tr ON reach.q=tr.a
    JOIN edges e ON e.src=reach.v AND e.pid=tr.p)
SELECT DISTINCT s,v FROM reach WHERE q IN (0,1,2)
    UNION
    SELECT i,i FROM generate_series(CAST(1 AS BIGINT),CAST(91601734 AS BIGINT)) AS g(i)
ORDER BY 1,2;
