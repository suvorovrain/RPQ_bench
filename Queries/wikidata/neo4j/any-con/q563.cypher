MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 4971})
RETURN DISTINCT s.id AS id;
