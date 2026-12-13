MATCH (s:Node)-[:P131*0..]->()-[:P17]->(t:Node {id: 37})
RETURN DISTINCT s.id AS id;
