MATCH (s:Node {id: 61})-[:P31]->()-[:P279*0..]->(t:Node)
RETURN DISTINCT t.id AS id;
