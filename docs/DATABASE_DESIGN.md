# Diseño de bases de datos

## PostgreSQL: modelo relacional

Objetivo: almacenar datos crudos y normalizados con trazabilidad, soportar ETL y consultas analíticas.

### Convenciones

- Todas las tablas de datos tienen `id` (UUID o bigserial), `created_at`, `updated_at`.
- Tablas de hechos tienen `source` (fuente), `source_id` (ID en la fuente), `ingested_at`.
- Claves naturales (ej. RUC, DNI + fuente) tienen constraint UNIQUE para upserts idempotentes.

### Entidades principales

#### Personas (identidades normalizadas)

```sql
CREATE TABLE dim_person (
  id            BIGSERIAL PRIMARY KEY,
  doc_type      VARCHAR(10) NOT NULL,   -- DNI, CE, etc.
  doc_number    VARCHAR(20) NOT NULL,
  full_name     VARCHAR(500),
  normalized_name VARCHAR(500),         -- nombre normalizado para matching
  source        VARCHAR(50),            -- primera fuente que lo identificó
  first_seen_at TIMESTAMPTZ,
  last_seen_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(doc_type, doc_number)
);
CREATE INDEX idx_person_doc ON dim_person(doc_type, doc_number);
CREATE INDEX idx_person_name ON dim_person USING gin(to_tsvector('spanish', normalized_name));
```

#### Empresas

```sql
CREATE TABLE dim_company (
  id            BIGSERIAL PRIMARY KEY,
  ruc           VARCHAR(11) NOT NULL UNIQUE,
  name          VARCHAR(500),
  legal_rep_doc VARCHAR(20),            -- DNI del representante (FK a dim_person opcional)
  domicile      TEXT,
  source        VARCHAR(50),
  first_seen_at TIMESTAMPTZ,
  last_seen_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_company_ruc ON dim_company(ruc);
```

#### Entidades públicas

```sql
CREATE TABLE dim_public_entity (
  id            BIGSERIAL PRIMARY KEY,
  code          VARCHAR(50) NOT NULL,   -- código pliego/entidad MEF/SEACE
  name          VARCHAR(500),
  sector        VARCHAR(200),
  source        VARCHAR(50),
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(code)
);
```

#### Contratos (SEACE)

```sql
CREATE TABLE fact_contract (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL DEFAULT 'SEACE',
  source_id     VARCHAR(100) NOT NULL,
  entity_id     BIGINT REFERENCES dim_public_entity(id),
  contractor_ruc VARCHAR(11),
  contractor_name VARCHAR(500),
  object_contract TEXT,
  amount        NUMERIC(18,2),
  currency      VARCHAR(5),
  start_date    DATE,
  end_date      DATE,
  process_type  VARCHAR(100),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  raw_url       TEXT,
  UNIQUE(source, source_id)
);
CREATE INDEX idx_contract_ruc ON fact_contract(contractor_ruc);
CREATE INDEX idx_contract_entity ON fact_contract(entity_id);
CREATE INDEX idx_contract_dates ON fact_contract(start_date, end_date);
```

#### Presupuesto / ejecución (MEF)

```sql
CREATE TABLE fact_budget (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL DEFAULT 'MEF',
  source_id     VARCHAR(150) NOT NULL,
  entity_id     BIGINT REFERENCES dim_public_entity(id),
  year          SMALLINT,
  pia           NUMERIC(18,2),
  pim           NUMERIC(18,2),
  executed      NUMERIC(18,2),
  category      VARCHAR(100),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE(source, source_id)
);
CREATE INDEX idx_budget_entity_year ON fact_budget(entity_id, year);
```

#### Donaciones políticas (ONPE)

```sql
CREATE TABLE fact_political_donation (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL DEFAULT 'ONPE',
  source_id     VARCHAR(100) NOT NULL,
  donor_doc     VARCHAR(20),
  donor_name    VARCHAR(500),
  donor_type    VARCHAR(50),            -- persona, empresa
  amount        NUMERIC(18,2),
  currency      VARCHAR(5),
  candidate_or_party VARCHAR(500),
  election_year SMALLINT,
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE(source, source_id)
);
CREATE INDEX idx_donation_doc ON fact_political_donation(donor_doc);
CREATE INDEX idx_donation_year ON fact_political_donation(election_year);
```

#### Declaraciones juradas / funcionarios (Contraloría)

```sql
CREATE TABLE fact_official (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL,
  source_id     VARCHAR(100) NOT NULL,
  person_id     BIGINT REFERENCES dim_person(id),
  doc_number    VARCHAR(20),
  full_name     VARCHAR(500),
  entity_id     BIGINT REFERENCES dim_public_entity(id),
  position      VARCHAR(300),
  start_date    DATE,
  end_date      DATE,
  salary_or_income NUMERIC(18,2),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE(source, source_id)
);
CREATE INDEX idx_official_person ON fact_official(person_id);
CREATE INDEX idx_official_entity ON fact_official(entity_id);
```

#### Landing (opcional, para trazabilidad de crudos)

```sql
CREATE TABLE landing_metadata (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL,
  file_or_job   VARCHAR(255),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  row_count     BIGINT,
  checksum      VARCHAR(64)
);
```

---

## Neo4j: modelo de grafo

Objetivo: modelar relaciones entre personas, empresas, entidades, contratos y donaciones para consultas de grafos y detección de patrones.

### Nodos

- **Person**: `(doc_type, doc_number, full_name, normalized_name)`
- **Company**: `(ruc, name)`
- **PublicEntity**: `(code, name, sector)`
- **Contract**: `(source_id, amount, object_contract, start_date, end_date)`
- **PoliticalDonation**: `(source_id, amount, election_year, candidate_or_party)`
- **Budget**: `(source_id, year, pia, pim, executed)`

### Relaciones

- `(Person)-[:REPRESENTS]->(Company)` — representante legal
- `(Company)-[:WON_CONTRACT]->(Contract)<-[:AWARDED_CONTRACT]-(PublicEntity)`
- `(Person)-[:WORKS_AT]->(PublicEntity)` con propiedades `position`, `start_date`, `end_date`
- `(Person|Company)-[:DONATED_TO]->(PoliticalDonation)` y relación hacia candidato/partido si se modela
- `(PublicEntity)-[:HAS_BUDGET]->(Budget)`
- `(Person)-[:LINKED_TO]->(Person)` — mismo titular (inferido por DNI/normalización)
- `(Company)-[:RELATED_TO]->(Company)` — mismo grupo (mismo representante, misma dirección, etc.)

### Índices y restricciones (Cypher)

```cypher
CREATE CONSTRAINT person_doc IF NOT EXISTS FOR (p:Person) REQUIRE (p.doc_type, p.doc_number) IS UNIQUE;
CREATE CONSTRAINT company_ruc IF NOT EXISTS FOR (c:Company) REQUIRE c.ruc IS UNIQUE;
CREATE CONSTRAINT entity_code IF NOT EXISTS FOR (e:PublicEntity) REQUIRE e.code IS UNIQUE;
CREATE INDEX contract_source_id IF NOT EXISTS FOR (c:Contract) ON (c.source_id);
CREATE INDEX donation_doc IF NOT EXISTS FOR (d:PoliticalDonation) ON (d.donor_doc);
```

Estos esquemas permiten consultas como: “todas las empresas cuyo representante es funcionario en la entidad que les adjudicó el contrato”, “donantes de campaña que luego recibieron contratos”, “personas que aparecen en nómina de varias entidades en el mismo periodo”.
