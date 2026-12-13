MATCH (s:Node)-[:P131]->()-[:P31*0..]->(t:Node {id: 11884})
RETURN DISTINCT s.id AS id;
