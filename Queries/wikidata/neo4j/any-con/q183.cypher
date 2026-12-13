MATCH (s:Node)-[:P31*0..]->()-[:P279*0..]->(t:Node {id: 10289})
RETURN DISTINCT s.id AS id;
