MATCH (s:Node)-[:P276*0..]->()-[:P17*0..]->(t:Node {id: 459})
RETURN DISTINCT s.id AS id;
