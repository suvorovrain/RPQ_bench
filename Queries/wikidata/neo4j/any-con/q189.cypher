MATCH (s:Node)-[:P31*1..]->()-[:P279*1..]->(t:Node {id: 616})
RETURN DISTINCT s.id AS id;
