// Observa Corrupción - Neo4j: constraints e índices
// Ejecutar en Neo4j Browser o con neo4j-driver.

CREATE CONSTRAINT person_doc IF NOT EXISTS
FOR (p:Person) REQUIRE (p.doc_type, p.doc_number) IS UNIQUE;

CREATE CONSTRAINT company_ruc IF NOT EXISTS
FOR (c:Company) REQUIRE c.ruc IS UNIQUE;

CREATE CONSTRAINT entity_code IF NOT EXISTS
FOR (e:PublicEntity) REQUIRE e.code IS UNIQUE;

CREATE INDEX contract_source_id IF NOT EXISTS
FOR (c:Contract) ON (c.source_id);

CREATE INDEX contract_amount IF NOT EXISTS
FOR (c:Contract) ON (c.amount);

CREATE INDEX donation_donor_doc IF NOT EXISTS
FOR (d:PoliticalDonation) ON (d.donor_doc);

CREATE INDEX donation_year IF NOT EXISTS
FOR (d:PoliticalDonation) ON (d.election_year);
