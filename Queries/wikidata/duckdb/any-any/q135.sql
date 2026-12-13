WITH RECURSIVE tr(a,p,b) AS (
    VALUES (0,277,1),(0,117,1),(0,284,1)),
reach(s,v,q) AS (SELECT e.src,e.dst,tr.b FROM edges e JOIN tr ON tr.p=e.pid AND tr.a=0
    UNION
    SELECT reach.s,e.dst,tr.b
    FROM reach JOIN tr ON reach.q=tr.a
    JOIN edges e ON e.src=reach.v AND e.pid=tr.p)
SELECT DISTINCT s,v FROM reach WHERE q IN (1)
ORDER BY 1,2;
