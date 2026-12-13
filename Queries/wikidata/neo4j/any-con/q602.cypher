MATCH (s:Node)-[:P31]->()-[:P279*1..]->(t:Node {id: 23855})
RETURN DISTINCT s.id AS id;
