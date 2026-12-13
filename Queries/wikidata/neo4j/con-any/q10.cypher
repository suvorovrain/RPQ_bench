MATCH (s:Node {id: 154737})-[:P31]->()-[:P279*0..]->(t:Node)
RETURN DISTINCT t.id AS id;
