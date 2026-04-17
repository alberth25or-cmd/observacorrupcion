# Despliegue en la nube y escalado

## Opciones de despliegue

### 1. Docker Compose (desarrollo / staging)

Servicios: API (FastAPI), Frontend (Next.js), PostgreSQL, Neo4j, Prefect (opcional).

```yaml
# infrastructure/docker-compose.yml (resumen)
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: observacorrupcion
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ${PG_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  neo4j:
    image: neo4j:5
    environment:
      NEO4J_AUTH: neo4j/${NEO4J_PASSWORD}
    ports:
      - "7474:7474"
      - "7687:7687"
    volumes:
      - neo4jdata:/data

  api:
    build: ../backend
    environment:
      DATABASE_URL: postgresql://app:${PG_PASSWORD}@postgres:5432/observacorrupcion
      NEO4J_URI: bolt://neo4j:7687
      NEO4J_PASSWORD: ${NEO4J_PASSWORD}
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - neo4j

  frontend:
    build: ../frontend
    ports:
      - "3000:3000"
    environment:
      NEXT_PUBLIC_API_URL: http://api:8000
```

### 2. Kubernetes (producción)

- **Namespaces**: `observa-prod` para app; opcional `observa-etl` para jobs Prefect/K8s CronJobs.
- **Secrets**: credenciales de PostgreSQL, Neo4j y LLM en Kubernetes Secrets o proveedor (e.g. AWS Secrets Manager).
- **Ingress**: TLS para frontend y API (ej. `/api/*` → backend).
- **Escalado**: HPA para la API (CPU/memoria); workers de Prefect o Jobs para ETL programado.
- **Storage**: PersistentVolume para Neo4j y PostgreSQL; S3/GCS para landing y reportes si se usa objeto.

### 3. Servicios gestionados

| Componente   | Opción en cloud        |
|-------------|-------------------------|
| PostgreSQL  | AWS RDS, Cloud SQL, Azure DB |
| Neo4j       | Neo4j Aura (AWS/GCP) o EC2/VM con Neo4j |
| API         | ECS/EKS, Cloud Run, App Service |
| Frontend    | Vercel, S3+CloudFront, Netlify |
| Pipeline    | Prefect Cloud, K8s CronJobs, Airflow (GCP Composer, etc.) |
| Storage     | S3, GCS, Azure Blob para landing y reportes |

## Escalar a nivel nacional

1. **Datos**: particionar tablas por año y fuente; índices en columnas de filtro (fecha, RUC, entity_code).
2. **Ingesta**: ejecutar colectores en paralelo por fuente; colas (Redis/SQS) para jobs pesados; ventanas de fechas para incremental.
3. **Neo4j**: un clúster con réplicas; índices en propiedades usadas en MATCH (doc_number, ruc, code, source_id).
4. **API**: cache (Redis) para consultas frecuentes (ej. risk-scores, patrones por entidad); paginación en listados.
5. **Reportes**: generación asíncrona (cola + worker); almacenar PDF/CSV en objeto y devolver URL.

## Buenas prácticas de datos públicos

- **Trazabilidad**: cada registro con `source`, `ingested_at` y, si aplica, `raw_url`.
- **Idempotencia**: upsert por (source, source_id) para no duplicar al re-ejecutar.
- **No modificar crudos**: landing inmutable; correcciones en capa analítica.
- **Términos de uso**: documentar y respetar condiciones de cada fuente (SEACE, ONPE, MEF, etc.).
- **Reproducibilidad**: versionar scripts y documentar fecha de ingesta para análisis reproducibles.
