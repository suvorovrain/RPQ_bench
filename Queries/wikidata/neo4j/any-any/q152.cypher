MATCH (s:Node)-[:P25*0..]->()-[:P22*0..]->(t:Node)
WHERE s = t
RETURN DISTINCT s.id AS id;
