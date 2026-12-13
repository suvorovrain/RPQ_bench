MATCH (n0:Node)
WITH DISTINCT n0
MATCH (n0)-[:P31]->(n1:Node)
WITH DISTINCT n0, n1
MATCH (n1)-[:P31]->(n2:Node)
WITH DISTINCT n0, n2
MATCH (n2)-[:P31]->(n3:Node)
WITH DISTINCT n0, n3
MATCH (n3)-[:P31*0..]->(n4:Node)
RETURN DISTINCT n0.id AS s, n4.id AS t;
