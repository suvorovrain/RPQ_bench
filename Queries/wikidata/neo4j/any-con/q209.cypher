MATCH (s:Node)-[:P361*0..]->()-[:P131*0..]->(t:Node {id: 13198})
RETURN DISTINCT s.id AS id;
