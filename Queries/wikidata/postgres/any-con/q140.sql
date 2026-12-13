WITH RECURSIVE tr(a,p,b) AS (
    VALUES (1,141,1),(0,173,2),(0,141,1)),
reach(v,q) AS (
    VALUES (CAST(27 AS BIGINT),1),(CAST(27 AS BIGINT),2)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
