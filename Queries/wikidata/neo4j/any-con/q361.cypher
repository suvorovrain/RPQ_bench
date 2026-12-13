MATCH (s:Node)-[:P19]->()-[:P131*0..]->(t:Node {id: 837})
RETURN DISTINCT s.id AS id;
