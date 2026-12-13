MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 25360})
RETURN DISTINCT s.id AS id;
