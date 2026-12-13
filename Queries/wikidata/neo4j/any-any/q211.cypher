MATCH (s:Node)-[:P460|P2888|P2959]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
