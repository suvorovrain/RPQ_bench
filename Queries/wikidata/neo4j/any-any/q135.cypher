MATCH (s:Node)-[:P101|P425|P641]->(t:Node)
RETURN DISTINCT s.id AS s, t.id AS t;
