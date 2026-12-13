MATCH (s:Node)-[:P50]->()-[:P31]->()-[:P279*1..]->(t:Node {id: 24309})
RETURN DISTINCT s.id AS id;
