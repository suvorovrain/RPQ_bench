MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 214756})
RETURN DISTINCT s.id AS id;
