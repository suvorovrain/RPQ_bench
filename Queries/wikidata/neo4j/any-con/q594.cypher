MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 189680})
RETURN DISTINCT s.id AS id;
