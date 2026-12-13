MATCH (s:Node)-[:P31*0..]->()-[:P279*0..]->(t:Node {id: 82639})
RETURN DISTINCT s.id AS id;
