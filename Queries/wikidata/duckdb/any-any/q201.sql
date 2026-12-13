WITH RECURSIVE tr(a,p,b) AS (
    VALUES (3,41,2),(1,41,1),(2,41,1),(0,41,3)),
reach(s,v,q) AS (SELECT e.src,e.dst,tr.b FROM edges e JOIN tr ON tr.p=e.pid AND tr.a=0
    UNION
    SELECT reach.s,e.dst,tr.b
    FROM reach JOIN tr ON reach.q=tr.a
    JOIN edges e ON e.src=reach.v AND e.pid=tr.p)
SELECT DISTINCT s FROM reach WHERE s=v AND q IN (1)
ORDER BY 1;
