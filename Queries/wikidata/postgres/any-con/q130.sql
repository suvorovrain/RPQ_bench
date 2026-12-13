WITH RECURSIVE tr(a,p,b) AS (
    VALUES (1,141,3),(3,141,2),(2,141,4),(0,141,1)),
reach(v,q) AS (
    VALUES (CAST(1807 AS BIGINT),1),(CAST(1807 AS BIGINT),2),(CAST(1807 AS BIGINT),3),(CAST(1807 AS BIGINT),4)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
