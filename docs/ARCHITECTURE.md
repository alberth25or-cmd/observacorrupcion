# Arquitectura del Sistema Observa Corrupción

## Visión general

Plataforma de análisis de datos públicos con IA para detectar posibles irregularidades en la gestión pública del Perú. El sistema recolecta, normaliza, cruza y analiza datos de múltiples fuentes públicas para identificar patrones de riesgo.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           CAPA DE PRESENTACIÓN                                    │
│  Next.js + D3.js/Cytoscape.js → Dashboards, Grafos interactivos, Reportes PDF   │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           CAPA DE API (FastAPI)                                   │
│  REST + WebSockets → Consultas, exportación CSV/JSON, generación reportes         │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        │
          ┌────────────────────────────┼────────────────────────────┐
          ▼                            ▼                            ▼
┌──────────────────┐    ┌──────────────────────┐    ┌──────────────────────────┐
│   PostgreSQL     │    │       Neo4j           │    │   Servicios de IA (LLM)   │
│  Datos crudos,   │    │  Grafo de relaciones  │    │  Generación de reportes   │
│  entidades       │    │  Personas-Empresas-   │    │  Resúmenes ejecutivos     │
│  normalizadas    │    │  Contratos-Donaciones │    │                           │
└──────────────────┘    └──────────────────────┘    └──────────────────────────┘
          ▲                            ▲                            ▲
          │                            │                            │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    CAPA DE PROCESAMIENTO (Prefect + Workers)                     │
│  ETL → Normalización → Enriquecimiento grafo → Detección patrones → Scoring      │
└─────────────────────────────────────────────────────────────────────────────────┘
          ▲
          │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    CAPA DE INGESTA (Colectores)                                  │
│  SEACE | MEF/SIAF | SUNAT | Contraloría | ONPE | Congreso                       │
└─────────────────────────────────────────────────────────────────────────────────┘
```

## Fuentes de datos

| Fuente | Tipo | Datos clave | Estrategia ingesta |
|--------|------|-------------|---------------------|
| **SEACE (OSCE)** | Contratos públicos | Proveedor, monto, objeto, entidad | API/Scraping catálogo |
| **MEF (Consulta Amigable/SIAF)** | Presupuesto | Ejecución, PIA, PIM por entidad/pliego | API o descarga masiva |
| **SUNAT** | Empresas | RUC, representantes legales, domicilio | Consulta RUC / dataset abierto |
| **Contraloría** | Declaraciones juradas | Bienes, ingresos, funcionarios | Publicaciones oficiales |
| **ONPE** | Financiamiento político | Donantes, montos, candidatos | Datos abiertos / reportes |
| **Congreso** | Congresistas y asesores | Nombres, remuneraciones, asesores | Web scraping / PDF |

## Flujo de datos

1. **Recolección**: Prefect orquesta DAGs que ejecutan colectores por fuente (incremental cuando hay API con fechas).
2. **Landing**: Datos crudos se guardan en formato estructurado (Parquet/CSV) en un bucket o carpeta de landing.
3. **Normalización**: Pipeline de identidades (DNI, RUC, nombres) con reglas y opcionalmente fuzzy matching.
4. **Carga analítica**: Datos normalizados → PostgreSQL (tablas analíticas). Entidades y relaciones → Neo4j.
5. **Análisis**: Jobs que calculan scores de riesgo, detectan patrones y actualizan el grafo.
6. **Salida**: API sirve consultas; jobs generan PDF, CSV, JSON de grafos; frontend consume API y visualiza.

## Escalado a nivel nacional

- **Partición por año y fuente**: Tablas particionadas en PostgreSQL por año y/o fuente.
- **Procesamiento por lotes**: Colectores y ETL por rangos de fechas o chunks de RUC/DNI.
- **Cola de tareas**: Prefect/Celery para paralelizar colectores y análisis.
- **Cache**: Redis para consultas frecuentes (ej. score de una persona/empresa).
- **Neo4j**: Sharding no trivial; enfoque práctico: un clúster Neo4j con réplicas y índices bien definidos; para volumen muy alto considerar múltiples grafos por dominio (contratos, político) y federar consultas.

## Despliegue en la nube (resumen)

- **Contenedores**: Docker para API, workers, colectores. Docker Compose para desarrollo; Kubernetes (EKS/GKE/AKS) para producción.
- **Bases de datos**: PostgreSQL y Neo4j gestionados (RDS/Cloud SQL + Neo4j Aura o self-hosted en VMs/K8s).
- **Orquestación**: Prefect Cloud o self-hosted en un clúster.
- **Storage**: S3/GCS para landing de archivos y reportes generados.
- **Seguridad**: VPC, secrets en gestor de secretos (AWS Secrets Manager, Vault), sin credenciales en código.
- **CI/CD**: Pipelines para tests, build de imágenes y despliegue a staging/producción.

## Buenas prácticas de datos públicos

- **Trazabilidad**: Cada registro debe tener `fuente`, `fecha_descarga`, `url_origen` cuando aplique.
- **Idempotencia**: Re-ejecutar un job con los mismos parámetros no duplica datos (upsert por clave natural).
- **No modificar crudos**: Los datos de landing son inmutables; las correcciones se hacen en capas superiores.
- **Licencias y términos de uso**: Respetar condiciones de cada fuente y documentar en el repositorio.
- **Privacidad**: Solo usar datos que las fuentes publican como abiertos; no combinar con datos no públicos sin marco legal.
- **Reproducibilidad**: Versión de scripts y de datos (por fecha de ingesta) documentada para que análisis sean reproducibles.
