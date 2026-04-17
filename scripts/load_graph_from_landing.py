#!/usr/bin/env python3
"""
Carga al grafo Neo4j los contratos desde un Parquet de landing (o desde el colector).
Requiere NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD en entorno.
Uso: python scripts/load_graph_from_landing.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "graph_engine"))

import pandas as pd
from graph_engine.graph_loader import GraphLoader


def main():
    # Opción 1: generar datos con el colector
    sys.path.insert(0, str(ROOT / "collectors"))
    from collectors.seace_collector import SeaceCollector
    collector = SeaceCollector(landing_dir=ROOT / "data" / "landing")
    df = collector.fetch(year=2024, limit=100)
    if df.empty:
        print("No hay datos. Revisa el colector.")
        return
    loader = GraphLoader()
    try:
        stats = loader.load_contracts_from_dataframe(df)
        print("Grafo cargado:", stats)
    finally:
        loader.close()


if __name__ == "__main__":
    main()
