WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,62,2),(0,41,3),(0,141,1),(2,62,2),(1,62,2),(1,141,1),(3,62,2),(3,41,3)),
reach(v,q) AS (
    VALUES (CAST(82639 AS BIGINT),0),(CAST(82639 AS BIGINT),1),(CAST(82639 AS BIGINT),2),(CAST(82639 AS BIGINT),3)
    UNION
    SELECT e.src,tr.a
    FROM reach JOIN tr ON reach.q=tr.b
    JOIN edges e ON e.dst=reach.v AND e.pid=tr.p)
SELECT DISTINCT v FROM reach WHERE q=0
ORDER BY v;
