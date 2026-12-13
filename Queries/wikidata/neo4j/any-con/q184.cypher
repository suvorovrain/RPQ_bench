MATCH (s:Node)-[:P31*0..]->()-[:P279*0..]->(t:Node {id: 10555})
RETURN DISTINCT s.id AS id;
