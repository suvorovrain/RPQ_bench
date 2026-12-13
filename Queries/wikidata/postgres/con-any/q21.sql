WITH RECURSIVE transitions(q,label,r) AS (
    VALUES (2,62,1), (2,41,3), (1,62,1), (3,41,3), (0,62,2), (0,41,2)),
reach(v,q) AS (
    VALUES (CAST(147932 AS BIGINT),0)
    UNION
    SELECT e.dst,t.r FROM reach r JOIN transitions t ON r.q=t.q
    JOIN edges e ON e.src=r.v AND e.pid=t.label)
SELECT DISTINCT v FROM reach WHERE q IN (3,1,2)
ORDER BY v;
