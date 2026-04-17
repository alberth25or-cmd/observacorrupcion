// Consultas de ejemplo para detección de patrones en el grafo

// 1. Funcionario vinculado a empresa contratista (mismo DNI como rep legal y como funcionario)
// MATCH (person:Person)-[:REPRESENTS]->(company:Company)-[:WON_CONTRACT]->(contract:Contract)<-[:AWARDED_CONTRACT]-(entity:PublicEntity)
// MATCH (person)-[:WORKS_AT]->(entity)
// RETURN person, company, contract, entity;

// 2. Donantes de campaña que recibieron contratos (persona o empresa donante → contratos)
// MATCH (donor:Person|Company)-[:MADE_DONATION]->(donation:PoliticalDonation)
// MATCH (company:Company)-[:WON_CONTRACT]->(contract:Contract)
// WHERE (donor:Company AND donor.ruc = company.ruc) OR (donor:Person)-[:REPRESENTS]->(company)
// RETURN donor, donation, company, contract LIMIT 100;

// 3. Empresas con mismo representante legal ganando varios contratos de la misma entidad
// MATCH (rep:Person)-[:REPRESENTS]->(company:Company)-[:WON_CONTRACT]->(c:Contract)<-[:AWARDED_CONTRACT]-(e:PublicEntity)
// WITH rep, e, count(DISTINCT company) AS companies, count(c) AS contracts, sum(c.amount) AS total
// WHERE contracts >= 2
// RETURN rep, e, companies, contracts, total ORDER BY total DESC;

// 4. Persona que trabaja en múltiples entidades en el mismo periodo (posible fantasma)
// MATCH (p:Person)-[w:WORKS_AT]->(e:PublicEntity)
// WITH p, count(DISTINCT e) AS entities
// WHERE entities > 1
// MATCH (p)-[w:WORKS_AT]->(e:PublicEntity)
// RETURN p, collect(e) AS entities, entities;

// 5. Camino corto entre un político/donante y una empresa contratista
// MATCH path = shortestPath(
//   (start:Person {doc_number: '12345678'})-[*..5]-(company:Company)-[:WON_CONTRACT]->(c:Contract)
// )
// RETURN path;
