MATCH (s:Node)-[:P166]->()-[:P279*0..]->(t:Node {id: 88053})
RETURN DISTINCT s.id AS id;
