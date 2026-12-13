MATCH (s:Node {id: 587})-[:P31]->()-[:P279*1..]->(t:Node)
RETURN DISTINCT t.id AS id;
