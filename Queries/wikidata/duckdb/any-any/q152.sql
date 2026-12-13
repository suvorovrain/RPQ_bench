WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,67,1),(0,68,0),(1,67,1)),
reach(s,v,q) AS (SELECT e.src,e.dst,tr.b FROM edges e JOIN tr ON tr.p=e.pid AND tr.a=0
    UNION
    SELECT reach.s,e.dst,tr.b
    FROM reach JOIN tr ON reach.q=tr.a
    JOIN edges e ON e.src=reach.v AND e.pid=tr.p)
SELECT DISTINCT s FROM reach WHERE s=v AND q IN (0,1)
    UNION
    SELECT i FROM generate_series(CAST(1 AS BIGINT),CAST(91601734 AS BIGINT)) AS g(i)
ORDER BY 1;
