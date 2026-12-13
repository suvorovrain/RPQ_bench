MATCH (s:Node)-[:P106|P39|P31]->()-[:P279*0..]->(t:Node {id: 12675})
RETURN DISTINCT s.id AS id;
