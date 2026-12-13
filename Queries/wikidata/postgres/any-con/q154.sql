WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,12,1),(0,173,0),(1,12,1)),
reach(v,q) AS (
    VALUES (CAST(459 AS BIGINT),0),(CAST(459 AS BIGINT),1)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
