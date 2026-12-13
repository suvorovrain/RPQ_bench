MATCH (s:Node)-[:P50]->()-[:P279*0..]->()-[:P31]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
