MATCH (s:Node)-[:P180]->()-[:P279*0..]->(t:Node {id: 16266})
RETURN DISTINCT s.id AS id;
