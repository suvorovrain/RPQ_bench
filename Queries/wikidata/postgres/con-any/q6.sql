WITH RECURSIVE transitions(q,label,r) AS (
    VALUES (1,62,1), (2,62,1), (0,41,2)),
reach(v,q) AS (
    VALUES (CAST(3005 AS BIGINT),0)
    UNION
    SELECT e.dst,t.r FROM reach r JOIN transitions t ON r.q=t.q
    JOIN edges e ON e.src=r.v AND e.pid=t.label)
SELECT DISTINCT v FROM reach WHERE q IN (1)
ORDER BY v;
