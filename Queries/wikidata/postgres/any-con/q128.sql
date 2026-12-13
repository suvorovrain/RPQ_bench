WITH RECURSIVE tr(a,p,b) AS (
    VALUES (1,38,1),(0,38,1),(0,195,0),(0,402,2),(2,38,1),(2,402,2)),
reach(v,q) AS (
    VALUES (CAST(67597 AS BIGINT),0),(CAST(67597 AS BIGINT),1),(CAST(67597 AS BIGINT),2)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
