"""
Carga de datos desde PostgreSQL hacia Neo4j.
Mantiene nodos Person, Company, PublicEntity, Contract, PoliticalDonation
y relaciones REPRESENTS, WON_CONTRACT, AWARDED_CONTRACT, WORKS_AT, MADE_DONATION.
"""
import os
from typing import Any

import pandas as pd
from neo4j import GraphDatabase


class GraphLoader:
    """Carga entidades y relaciones en Neo4j desde DataFrames o PostgreSQL."""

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

    def upsert_person(self, doc_type: str, doc_number: str, full_name: str | None = None, normalized_name: str | None = None) -> None:
        """Crea o actualiza nodo Person."""
        with self.driver.session() as session:
            session.run(
                """
                MERGE (p:Person {doc_type: $doc_type, doc_number: $doc_number})
                SET p.full_name = $full_name, p.normalized_name = $normalized_name
                """,
                doc_type=doc_type,
                doc_number=doc_number,
                full_name=full_name or "",
                normalized_name=normalized_name or "",
            )

    def upsert_company(self, ruc: str, name: str | None = None) -> None:
        """Crea o actualiza nodo Company."""
        with self.driver.session() as session:
            session.run(
                "MERGE (c:Company {ruc: $ruc}) SET c.name = $name",
                ruc=ruc,
                name=name or "",
            )

    def upsert_public_entity(self, code: str, name: str | None = None, sector: str | None = None) -> None:
        """Crea o actualiza nodo PublicEntity."""
        with self.driver.session() as session:
            session.run(
                "MERGE (e:PublicEntity {code: $code}) SET e.name = $name, e.sector = $sector",
                code=code,
                name=name or "",
                sector=sector or "",
            )

    def upsert_contract(
        self,
        source_id: str,
        amount: float | None = None,
        object_contract: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> None:
        """Crea o actualiza nodo Contract."""
        with self.driver.session() as session:
            session.run(
                """
                MERGE (c:Contract {source_id: $source_id})
                SET c.amount = $amount, c.object_contract = $object_contract,
                    c.start_date = $start_date, c.end_date = $end_date
                """,
                source_id=source_id,
                amount=amount,
                object_contract=object_contract or "",
                start_date=start_date or "",
                end_date=end_date or "",
            )

    def link_company_contract_entity(
        self,
        contractor_ruc: str,
        contract_source_id: str,
        entity_code: str,
    ) -> None:
        """Crea relaciones Company -[:WON_CONTRACT]-> Contract <-[:AWARDED_CONTRACT]- PublicEntity."""
        with self.driver.session() as session:
            session.run(
                """
                MATCH (company:Company {ruc: $ruc})
                MATCH (contract:Contract {source_id: $source_id})
                MATCH (entity:PublicEntity {code: $code})
                MERGE (company)-[:WON_CONTRACT]->(contract)
                MERGE (entity)-[:AWARDED_CONTRACT]->(contract)
                """,
                ruc=contractor_ruc,
                source_id=contract_source_id,
                code=entity_code,
            )

    def link_person_represents_company(self, doc_type: str, doc_number: str, ruc: str) -> None:
        """Crea relación Person -[:REPRESENTS]-> Company."""
        with self.driver.session() as session:
            session.run(
                """
                MATCH (p:Person {doc_type: $doc_type, doc_number: $doc_number})
                MATCH (c:Company {ruc: $ruc})
                MERGE (p)-[:REPRESENTS]->(c)
                """,
                doc_type=doc_type,
                doc_number=doc_number,
                ruc=ruc,
            )

    def load_contracts_from_dataframe(self, df: pd.DataFrame) -> dict[str, int]:
        """
        Carga contratos desde un DataFrame con columnas:
        entity_code, entity_name, contractor_ruc, contractor_name, source_id, amount, object_contract, start_date, end_date
        """
        stats = {"entities": 0, "companies": 0, "contracts": 0, "links": 0}
        for _, row in df.iterrows():
            entity_code = str(row.get("entity_code", "")).strip()
            ruc = str(row.get("contractor_ruc", "")).strip()
            source_id = str(row.get("source_id", "")).strip()
            if not entity_code or not ruc or not source_id:
                continue
            self.upsert_public_entity(entity_code, row.get("entity_name"))
            self.upsert_company(ruc, row.get("contractor_name"))
            self.upsert_contract(
                source_id,
                amount=float(row["amount"]) if pd.notna(row.get("amount")) else None,
                object_contract=row.get("object_contract"),
                start_date=str(row["start_date"]) if pd.notna(row.get("start_date")) else None,
                end_date=str(row["end_date"]) if pd.notna(row.get("end_date")) else None,
            )
            self.link_company_contract_entity(ruc, source_id, entity_code)
            stats["entities"] += 1
            stats["companies"] += 1
            stats["contracts"] += 1
            stats["links"] += 1
        return stats
