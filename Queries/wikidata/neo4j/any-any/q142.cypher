MATCH (n0:Node)
WITH DISTINCT n0
MATCH (n0)-[:P1376*0..]->(n1:Node)
WITH DISTINCT n0, n1
MATCH (n1)-[:P1376*0..]->(n2:Node)
RETURN DISTINCT n0.id AS s, n2.id AS t;
