MATCH (s:Node)-[:P22|P25|P40|P1038|P3373]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
