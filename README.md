# Observa Corrupción

Plataforma de análisis de datos públicos con IA para detectar posibles irregularidades en la gestión pública del Perú.

## Estructura del repositorio

```
observacorrupcion/
├── docs/                    # Documentación de arquitectura y diseño
├── backend/                 # API y lógica de negocio (Python/FastAPI)
├── collectors/              # Colectores de datos por fuente (SEACE, MEF, etc.)
├── pipelines/               # Flujos Prefect (ETL, análisis, reportes)
├── graph_engine/            # Motor de grafos (Neo4j) y detección de patrones
├── frontend/                # Aplicación Next.js y visualización
├── infrastructure/          # Docker, K8s, Terraform (opcional)
├── tests/                   # Tests unitarios e integración
├── data/                    # Schemas, seeds y ejemplos (no datos reales)
└── scripts/                 # Utilidades y one-off scripts
```

## Requisitos

- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Neo4j 5+
- Docker (opcional, para desarrollo local)

## Desarrollo local

1. **Entorno virtual y dependencias**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r backend/requirements.txt
   pip install -r collectors/requirements.txt
   pip install -r pipelines/requirements.txt
   pip install -r graph_engine/requirements.txt
   ```

2. **Variables de entorno**

   Copiar `backend/.env.example` a `backend/.env` y configurar:

   - `DATABASE_URL` (PostgreSQL)
   - `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
   - Opcional: API keys para LLM, URLs de fuentes

3. **Bases de datos**

   - Crear base PostgreSQL y ejecutar migraciones en `backend/alembic/`.
   - Iniciar Neo4j y ejecutar scripts en `graph_engine/cypher/`.

4. **Ejecutar servicios**

   - API: `uvicorn backend.app.main:app --reload`
   - Frontend: `cd frontend && npm run dev`
   - Prefect: `prefect server start` (en otra terminal) y ejecutar flows desde `pipelines/`.

## Licencia y uso de datos

Este proyecto utiliza únicamente datos públicos. El uso de cada fuente debe respetar sus términos y condiciones. Solo para fines de investigación y transparencia.
