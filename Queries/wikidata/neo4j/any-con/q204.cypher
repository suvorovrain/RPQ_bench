MATCH (s:Node)-[:P31|P106]->()-[:P279*0..]->(t:Node {id: 352718})
RETURN DISTINCT s.id AS id;
