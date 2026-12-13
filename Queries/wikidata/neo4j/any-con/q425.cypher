MATCH (s:Node)-[:P27]->()-[:P279*0..]->(t:Node {id: 49})
RETURN DISTINCT s.id AS id;
