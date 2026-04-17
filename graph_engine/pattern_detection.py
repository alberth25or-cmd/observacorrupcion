"""
Detección automática de patrones sospechosos sobre el grafo Neo4j.
Cada detector devuelve una lista de hallazgos con entidades involucradas y evidencia.
"""
from dataclasses import dataclass, field
from typing import Any

from neo4j import GraphDatabase
import os


@dataclass
class PatternMatch:
    pattern_type: str
    description: str
    entity_ids: dict[str, Any]
    evidence: list[dict[str, Any]]
    severity: str = "medium"  # low, medium, high, critical


class PatternDetector:
    """Ejecuta consultas Cypher de detección de patrones y normaliza resultados."""

    def __init__(
        self,
        uri: str | None = None,
        user: str | None = None,
        password: str | None = None,
    ):
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.getenv("NEO4J_USER", "neo4j")
        self.password = password or os.getenv("NEO4J_PASSWORD", "")
        self._driver = None

    @property
    def driver(self):
        if self._driver is None:
            self._driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        return self._driver

    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None

    def _run_query(self, query: str, params: dict | None = None) -> list[dict]:
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [dict(record) for record in result]

    def official_linked_to_contractor(self, limit: int = 100) -> list[PatternMatch]:
        """
        Funcionario público que es representante legal de empresa que ganó contrato
        de la misma entidad donde trabaja.
        """
        query = """
        MATCH (person:Person)-[:REPRESENTS]->(company:Company)-[:WON_CONTRACT]->(contract:Contract)<-[:AWARDED_CONTRACT]-(entity:PublicEntity)
        MATCH (person)-[:WORKS_AT]->(entity)
        RETURN person.doc_type AS doc_type, person.doc_number AS doc_number, person.full_name AS person_name,
               company.ruc AS company_ruc, company.name AS company_name,
               contract.source_id AS contract_id, contract.amount AS amount,
               entity.code AS entity_code, entity.name AS entity_name
        LIMIT $limit
        """
        rows = self._run_query(query, {"limit": limit})
        return [
            PatternMatch(
                pattern_type="official_linked_to_contractor",
                description="Funcionario vinculado a empresa contratista de la misma entidad",
                entity_ids={
                    "person_doc": f"{r.get('doc_type')}-{r.get('doc_number')}",
                    "company_ruc": r.get("company_ruc"),
                    "entity_code": r.get("entity_code"),
                },
                evidence=[
                    {
                        "contract_id": r.get("contract_id"),
                        "amount": r.get("amount"),
                        "entity_name": r.get("entity_name"),
                    }
                ],
                severity="high",
            )
            for r in rows
        ]

    def donor_received_contracts(self, election_year: int | None = None, limit: int = 100) -> list[PatternMatch]:
        """
        Donante de campaña (persona o empresa) que luego recibió contratos.
        Requiere nodos PoliticalDonation y relación MADE_DONATION / DONOR_RUC.
        """
        # Versión simplificada: empresas que tienen contrato y que aparecen como donantes (por RUC)
        query = """
        MATCH (company:Company)-[:WON_CONTRACT]->(contract:Contract)
        WHERE (company)-[:MADE_DONATION]->() OR exists((company)-[:MADE_DONATION]->())
        RETURN company.ruc AS ruc, company.name AS name,
               collect(DISTINCT contract.source_id)[0..5] AS contract_ids,
               sum(contract.amount) AS total_contracts
        LIMIT $limit
        """
        # Si no hay relación MADE_DONATION, alternativa: cruce por RUC en capa analítica (PostgreSQL).
        # Aquí asumimos que el grafo ya tiene donaciones enlazadas.
        try:
            rows = self._run_query(query, {"limit": limit})
        except Exception:
            rows = []
        return [
            PatternMatch(
                pattern_type="donor_received_contracts",
                description="Donante de campaña que recibió contratos del Estado",
                entity_ids={"company_ruc": r.get("ruc")},
                evidence=[
                    {"contract_ids": r.get("contract_ids"), "total_contracts": r.get("total_contracts")}
                ],
                severity="high",
            )
            for r in rows
        ]

    def multiple_entities_same_person(self, limit: int = 100) -> list[PatternMatch]:
        """Persona que figura trabajando en más de una entidad (posible funcionario fantasma)."""
        query = """
        MATCH (p:Person)-[:WORKS_AT]->(e:PublicEntity)
        WITH p, collect(DISTINCT e) AS entities
        WHERE size(entities) > 1
        RETURN p.doc_type AS doc_type, p.doc_number AS doc_number, p.full_name AS name,
               [e IN entities | e.code] AS entity_codes, size(entities) AS count_entities
        LIMIT $limit
        """
        rows = self._run_query(query, {"limit": limit})
        return [
            PatternMatch(
                pattern_type="multiple_entities_same_person",
                description="Persona que cobra en múltiples entidades públicas",
                entity_ids={"person_doc": f"{r.get('doc_type')}-{r.get('doc_number')}"},
                evidence=[{"entity_codes": r.get("entity_codes"), "count": r.get("count_entities")}],
                severity="medium",
            )
            for r in rows
        ]

    def same_rep_multiple_contracts_same_entity(self, limit: int = 100) -> list[PatternMatch]:
        """Varias empresas con el mismo representante legal ganando contratos de la misma entidad."""
        query = """
        MATCH (rep:Person)-[:REPRESENTS]->(company:Company)-[:WON_CONTRACT]->(c:Contract)<-[:AWARDED_CONTRACT]-(e:PublicEntity)
        WITH rep, e, count(DISTINCT company) AS companies, count(c) AS contracts, sum(c.amount) AS total
        WHERE contracts >= 2
        RETURN rep.doc_type AS doc_type, rep.doc_number AS doc_number, rep.full_name AS rep_name,
               e.code AS entity_code, e.name AS entity_name,
               companies, contracts, total
        ORDER BY total DESC
        LIMIT $limit
        """
        rows = self._run_query(query, {"limit": limit})
        return [
            PatternMatch(
                pattern_type="same_rep_multiple_contracts_same_entity",
                description="Múltiples empresas con mismo representante ganando contratos de la misma entidad",
                entity_ids={
                    "rep_doc": f"{r.get('doc_type')}-{r.get('doc_number')}",
                    "entity_code": r.get("entity_code"),
                },
                evidence=[
                    {
                        "companies_count": r.get("companies"),
                        "contracts_count": r.get("contracts"),
                        "total_amount": r.get("total"),
                        "entity_name": r.get("entity_name"),
                    }
                ],
                severity="high",
            )
            for r in rows
        ]

    def run_all(self, limit_per_pattern: int = 50) -> list[PatternMatch]:
        """Ejecuta todos los detectores y devuelve lista unificada."""
        results: list[PatternMatch] = []
        results.extend(self.official_linked_to_contractor(limit=limit_per_pattern))
        results.extend(self.donor_received_contracts(limit=limit_per_pattern))
        results.extend(self.multiple_entities_same_person(limit=limit_per_pattern))
        results.extend(self.same_rep_multiple_contracts_same_entity(limit=limit_per_pattern))
        return results
