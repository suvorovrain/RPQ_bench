MATCH (s:Node)-[:P740]->()-[:P131*0..]->(t:Node {id: 8425})
RETURN DISTINCT s.id AS id;
