MATCH (s:Node)-[:P106]->()-[:P279*0..]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
