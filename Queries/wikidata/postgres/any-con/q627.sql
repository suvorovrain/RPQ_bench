WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,41,1),(1,62,2)),
reach(v,q) AS (
    VALUES (CAST(114678 AS BIGINT),1),(CAST(114678 AS BIGINT),2)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
