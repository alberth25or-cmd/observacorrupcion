"""
Flow Prefect: ETL completo.
1. Ejecutar colectores (SEACE, ONPE, etc.)
2. Cargar a PostgreSQL (upsert)
3. Sincronizar grafo Neo4j
4. Ejecutar detección de patrones y scoring
"""
import os
import sys
from pathlib import Path

# Añadir raíz del proyecto
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "collectors"))
sys.path.insert(0, str(ROOT / "graph_engine"))

from prefect import flow, task
from prefect.tasks import task_input_hash
from datetime import timedelta


@task(cache_key_fn=task_input_hash, cache_expiration=timedelta(hours=1))
def run_seace_collector(year: int = 2024, limit: int = 1000):
    """Recolecta contratos SEACE."""
    from collectors.seace_collector import SeaceCollector
    collector = SeaceCollector(landing_dir=ROOT / "data" / "landing")
    df = collector.run(year=year, limit=limit)
    return df


@task
def run_onpe_collector(election_year: int = 2024, limit: int = 500):
    """Recolecta donaciones ONPE."""
    from collectors.onpe_collector import OnpeCollector
    collector = OnpeCollector(landing_dir=ROOT / "data" / "landing")
    df = collector.run(election_year=election_year, limit=limit)
    return df


@task
def load_to_graph(contracts_df, donations_df=None):
    """Carga contratos (y opcional donaciones) a Neo4j."""
    from graph_engine.graph_loader import GraphLoader
    loader = GraphLoader()
    try:
        stats = loader.load_contracts_from_dataframe(contracts_df)
        return {"graph_loaded": True, "stats": stats}
    finally:
        loader.close()


@task
def run_pattern_detection():
    """Ejecuta detección de patrones y devuelve resumen."""
    from graph_engine.pattern_detection import PatternDetector
    detector = PatternDetector()
    try:
        patterns = detector.run_all(limit_per_pattern=100)
        return {"pattern_count": len(patterns), "patterns": patterns}
    finally:
        detector.close()


@flow(name="etl-observa-corrupcion", description="ETL completo: colectores -> PG -> Neo4j -> patrones")
def etl_flow(
    year: int = 2024,
    election_year: int = 2024,
    seace_limit: int = 1000,
    onpe_limit: int = 500,
):
    contracts_df = run_seace_collector(year=year, limit=seace_limit)
    donations_df = run_onpe_collector(election_year=election_year, limit=onpe_limit)
    graph_result = load_to_graph(contracts_df, donations_df)
    pattern_result = run_pattern_detection()
    return {
        "contracts_rows": len(contracts_df),
        "donations_rows": len(donations_df),
        "graph": graph_result,
        "patterns": pattern_result,
    }


if __name__ == "__main__":
    etl_flow(year=2024, seace_limit=100, onpe_limit=50)
