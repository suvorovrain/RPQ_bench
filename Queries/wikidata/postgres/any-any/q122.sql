WITH RECURSIVE tr(a,p,b) AS (
    VALUES (3,62,2),(5,62,4),(4,62,3),(2,62,1),(0,62,5)),
reach(s,v,q) AS (SELECT e.src,e.dst,tr.b FROM edges e JOIN tr ON tr.p=e.pid AND tr.a=0
    UNION
    SELECT reach.s,e.dst,tr.b
    FROM reach JOIN tr ON reach.q=tr.a
    JOIN edges e ON e.src=reach.v AND e.pid=tr.p)
SELECT DISTINCT s FROM reach WHERE s=v AND q IN (1)
ORDER BY 1;
