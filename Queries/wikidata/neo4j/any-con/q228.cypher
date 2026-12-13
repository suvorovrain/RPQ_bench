MATCH (s:Node)-[:P106]->()-[:P279*0..]->(t:Node {id: 14515})
RETURN DISTINCT s.id AS id;
