MATCH (s:Node)-[:P131]->()-[:P17*0..]->(t:Node {id: 790})
RETURN DISTINCT s.id AS id;
