MATCH (s:Node)-[:P31]->()-[:P279*0..]->(t:Node {id: 23484632})
RETURN DISTINCT s.id AS id;
