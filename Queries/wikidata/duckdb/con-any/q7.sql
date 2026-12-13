WITH RECURSIVE transitions(q,label,r) AS (
    VALUES (0,62,1), (0,41,1), (1,62,3), (1,41,2), (3,62,3), (2,41,2)),
reach(v,q) AS (
    VALUES (CAST(14378 AS BIGINT),0)
    UNION
    SELECT e.dst,t.r FROM reach r JOIN transitions t ON r.q=t.q
    JOIN edges e ON e.src=r.v AND e.pid=t.label)
SELECT DISTINCT v FROM reach WHERE q IN (2,1,3)
ORDER BY v;
