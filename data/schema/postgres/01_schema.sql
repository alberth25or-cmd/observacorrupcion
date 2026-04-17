-- Observa Corrupción - Schema PostgreSQL
-- Ejecutar en orden. Compatible con PostgreSQL 15+.

-- Personas (identidades normalizadas)
CREATE TABLE IF NOT EXISTS dim_person (
  id            BIGSERIAL PRIMARY KEY,
  doc_type      VARCHAR(10) NOT NULL,
  doc_number    VARCHAR(20) NOT NULL,
  full_name     VARCHAR(500),
  normalized_name VARCHAR(500),
  source        VARCHAR(50),
  first_seen_at TIMESTAMPTZ,
  last_seen_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(doc_type, doc_number)
);

CREATE INDEX IF NOT EXISTS idx_person_doc ON dim_person(doc_type, doc_number);
CREATE INDEX IF NOT EXISTS idx_person_name ON dim_person(normalized_name);

-- Empresas
CREATE TABLE IF NOT EXISTS dim_company (
  id            BIGSERIAL PRIMARY KEY,
  ruc           VARCHAR(11) NOT NULL UNIQUE,
  name          VARCHAR(500),
  legal_rep_doc VARCHAR(20),
  domicile      TEXT,
  source        VARCHAR(50),
  first_seen_at TIMESTAMPTZ,
  last_seen_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_company_ruc ON dim_company(ruc);

-- Entidades públicas
CREATE TABLE IF NOT EXISTS dim_public_entity (
  id            BIGSERIAL PRIMARY KEY,
  code          VARCHAR(50) NOT NULL,
  name          VARCHAR(500),
  sector        VARCHAR(200),
  source        VARCHAR(50),
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(code)
);

CREATE INDEX IF NOT EXISTS idx_entity_code ON dim_public_entity(code);

-- Contratos (SEACE)
CREATE TABLE IF NOT EXISTS fact_contract (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL DEFAULT 'SEACE',
  source_id     VARCHAR(100) NOT NULL,
  entity_id     BIGINT REFERENCES dim_public_entity(id),
  contractor_ruc VARCHAR(11),
  contractor_name VARCHAR(500),
  object_contract TEXT,
  amount        NUMERIC(18,2),
  currency      VARCHAR(5) DEFAULT 'PEN',
  start_date    DATE,
  end_date      DATE,
  process_type  VARCHAR(100),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  raw_url       TEXT,
  UNIQUE(source, source_id)
);

CREATE INDEX IF NOT EXISTS idx_contract_ruc ON fact_contract(contractor_ruc);
CREATE INDEX IF NOT EXISTS idx_contract_entity ON fact_contract(entity_id);
CREATE INDEX IF NOT EXISTS idx_contract_dates ON fact_contract(start_date, end_date);

-- Presupuesto (MEF)
CREATE TABLE IF NOT EXISTS fact_budget (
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

CREATE INDEX IF NOT EXISTS idx_budget_entity_year ON fact_budget(entity_id, year);

-- Donaciones políticas (ONPE)
CREATE TABLE IF NOT EXISTS fact_political_donation (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL DEFAULT 'ONPE',
  source_id     VARCHAR(100) NOT NULL,
  donor_doc     VARCHAR(20),
  donor_name    VARCHAR(500),
  donor_type    VARCHAR(50),
  amount        NUMERIC(18,2),
  currency      VARCHAR(5) DEFAULT 'PEN',
  candidate_or_party VARCHAR(500),
  election_year SMALLINT,
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE(source, source_id)
);

CREATE INDEX IF NOT EXISTS idx_donation_doc ON fact_political_donation(donor_doc);
CREATE INDEX IF NOT EXISTS idx_donation_year ON fact_political_donation(election_year);

-- Funcionarios (Contraloría / declaraciones)
CREATE TABLE IF NOT EXISTS fact_official (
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

CREATE INDEX IF NOT EXISTS idx_official_person ON fact_official(person_id);
CREATE INDEX IF NOT EXISTS idx_official_entity ON fact_official(entity_id);

-- Resultados de análisis (scores y alertas)
CREATE TABLE IF NOT EXISTS analysis_risk_score (
  id            BIGSERIAL PRIMARY KEY,
  entity_type   VARCHAR(20) NOT NULL,   -- person, company, entity
  entity_id     VARCHAR(100) NOT NULL,  -- id interno o RUC/DNI
  score         NUMERIC(5,2),           -- 0-100
  factors       JSONB,
  computed_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE(entity_type, entity_id)
);

CREATE INDEX IF NOT EXISTS idx_risk_entity ON analysis_risk_score(entity_type, entity_id);

-- Patrones detectados (alertas)
CREATE TABLE IF NOT EXISTS analysis_pattern (
  id            BIGSERIAL PRIMARY KEY,
  pattern_type  VARCHAR(100) NOT NULL,
  description   TEXT,
  entity_ids    JSONB,                  -- IDs involucrados
  evidence_ids  JSONB,                  -- contratos, donaciones, etc.
  severity      VARCHAR(20),
  computed_at   TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_pattern_type ON analysis_pattern(pattern_type);

-- Metadata de ingesta
CREATE TABLE IF NOT EXISTS landing_metadata (
  id            BIGSERIAL PRIMARY KEY,
  source        VARCHAR(50) NOT NULL,
  file_or_job   VARCHAR(255),
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  row_count     BIGINT,
  checksum      VARCHAR(64)
);
