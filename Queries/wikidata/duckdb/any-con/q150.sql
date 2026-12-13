WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,83,1),(0,92,1),(0,65,1)),
reach(v,q) AS (
    VALUES (CAST(2446 AS BIGINT),1)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
