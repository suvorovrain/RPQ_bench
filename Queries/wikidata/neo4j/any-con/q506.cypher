MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 158585})
RETURN DISTINCT s.id AS id;
