MATCH (s:Node)-[:P279*0..]->()-[:P425]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
