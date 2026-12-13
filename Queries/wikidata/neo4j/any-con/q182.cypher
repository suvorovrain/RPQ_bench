MATCH (s:Node)-[:P31*0..]->()-[:P279*0..]->(t:Node {id: 41723})
RETURN DISTINCT s.id AS id;
