# Detección automática de irregularidades

## Patrones implementados

1. **Funcionario vinculado a empresa contratista**  
   Persona que es representante legal de una empresa que ganó contrato de la misma entidad donde esa persona trabaja (WORKS_AT).  
   Consulta: `(Person)-[:REPRESENTS]->(Company)-[:WON_CONTRACT]->(Contract)<-[:AWARDED_CONTRACT]-(Entity)` y `(Person)-[:WORKS_AT]->(Entity)`.

2. **Donante que recibió contratos**  
   Empresa o persona que donó a campañas (ONPE) y luego aparece como contratista en SEACE.  
   Requiere enlazar en el grafo donaciones (nodo PoliticalDonation, relación MADE_DONATION desde Person/Company).

3. **Persona en múltiples entidades**  
   Misma persona (Person) con relación WORKS_AT a más de una PublicEntity. Posible funcionario fantasma o doble cobro.

4. **Mismo representante, varias empresas, misma entidad**  
   Un representante legal con varias empresas que ganan contratos de la misma entidad. Posible concentración indebida.

## Cómo extender

- Añadir nuevos métodos en `graph_engine/pattern_detection.py` (clase `PatternDetector`) con una consulta Cypher y mapeo a `PatternMatch`.
- Registrar el método en `run_all()`.
- Incluir el tipo en el reporte PDF y en el frontend (patrones por tipo).

## Scoring de riesgo

En `graph_engine/risk_scoring.py`, el `RiskScorer` agrega por entidad (person/company) los patrones en los que participa y asigna peso por severidad (low/medium/high/critical). El score final se normaliza 0–100. Se puede refinar con factores adicionales (monto total de contratos, número de donaciones, etc.) leyendo desde Neo4j o PostgreSQL.
