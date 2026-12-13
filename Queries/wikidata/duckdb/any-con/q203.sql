WITH RECURSIVE tr(a,p,b) AS (
    VALUES (3,41,2),(2,62,1),(0,41,3)),
reach(v,q) AS (
    VALUES (CAST(2226167 AS BIGINT),1)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
