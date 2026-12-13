MATCH (s:Node)-[:P27]->()-[:P17*0..]->(t:Node {id: 52})
RETURN DISTINCT s.id AS id;
