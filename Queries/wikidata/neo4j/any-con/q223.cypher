MATCH (s:Node)-[:P106]->()-[:P279*0..]->(t:Node {id: 2900})
RETURN DISTINCT s.id AS id;
