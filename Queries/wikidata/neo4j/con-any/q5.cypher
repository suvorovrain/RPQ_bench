MATCH (s:Node {id: 3005})-[:P31]->()-[:P279*0..]->(t:Node)
RETURN DISTINCT t.id AS id;
