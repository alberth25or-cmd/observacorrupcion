"""Configuración centralizada. Variables desde entorno."""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Observa Corrupción API"
    debug: bool = False

    # PostgreSQL
    database_url: str = "postgresql://localhost:5432/observacorrupcion"

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""

    # LLM (opcional, para reportes)
    openai_api_key: str | None = None
    report_llm_model: str = "gpt-4o-mini"

    # Landing y storage
    landing_dir: str = "data/landing"
    reports_dir: str = "data/reports"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
