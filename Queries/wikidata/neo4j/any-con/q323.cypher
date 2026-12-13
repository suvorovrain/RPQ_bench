MATCH (s:Node)-[:P166]->()-[:P279*0..]->(t:Node {id: 4372})
RETURN DISTINCT s.id AS id;
