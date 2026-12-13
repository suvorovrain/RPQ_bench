MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 77203})
RETURN DISTINCT s.id AS id;
