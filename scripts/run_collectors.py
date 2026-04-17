#!/usr/bin/env python3
"""
Ejecuta colectores desde la raíz del proyecto.
Uso: python scripts/run_collectors.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "collectors"))

from collectors.seace_collector import SeaceCollector
from collectors.onpe_collector import OnpeCollector


def main():
    landing = ROOT / "data" / "landing"
    print("Recolectando SEACE (contratos)...")
    seace = SeaceCollector(landing_dir=landing)
    df_contracts = seace.run(year=2024, limit=50)
    print(f"  Contratos: {len(df_contracts)}")
    print("Recolectando ONPE (donaciones)...")
    onpe = OnpeCollector(landing_dir=landing)
    df_donations = onpe.run(election_year=2024, limit=30)
    print(f"  Donaciones: {len(df_donations)}")
    print("Listo. Archivos en data/landing/")


if __name__ == "__main__":
    main()
