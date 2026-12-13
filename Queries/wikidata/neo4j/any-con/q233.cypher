MATCH (s:Node)-[:P106]->()-[:P279*1..]->(t:Node {id: 2906})
RETURN DISTINCT s.id AS id;
