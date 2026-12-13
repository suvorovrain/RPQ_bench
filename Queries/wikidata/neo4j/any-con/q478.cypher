MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 139057})
RETURN DISTINCT s.id AS id;
