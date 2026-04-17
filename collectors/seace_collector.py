"""
Colector de contratos públicos - SEACE (OSCE Perú).
En producción se conectaría al catálogo electrónico o API si está disponible.
Este ejemplo usa un mock y estructura de datos alineada al diseño.
Referencia: https://www.seace.gob.pe/
"""
from datetime import date
from typing import Any

import pandas as pd
import polars as pl

from .base_collector import BaseCollector


class SeaceCollector(BaseCollector):
    """Recolecta datos de contrataciones del Estado (SEACE)."""

    source_name = "SEACE"

    def fetch(
        self,
        year: int | None = None,
        entity_code: str | None = None,
        limit: int | None = None,
        **kwargs: Any,
    ) -> pd.DataFrame:
        """
        Obtiene contratos. En producción: API o scraping del catálogo.
        Parámetros:
          year: año de publicación
          entity_code: código de entidad (opcional)
          limit: máximo de registros (para pruebas)
        """
        # Ejemplo: datos de demostración. Reemplazar por llamada real a SEACE.
        data = self._fetch_mock(year=year or date.today().year, limit=limit or 1000)
        return self._normalize(data)

    def _fetch_mock(self, year: int, limit: int) -> list[dict]:
        """Genera datos de ejemplo. En producción sustituir por API/CSV real."""
        import uuid
        rows = []
        entities = [
            ("0001", "MINISTERIO DE EDUCACIÓN"),
            ("0002", "MINISTERIO DE SALUD"),
            ("0003", "MUNICIPALIDAD DE LIMA"),
        ]
        for i in range(min(limit, 50)):
            entity_code, entity_name = entities[i % len(entities)]
            ruc = f"20{10000000 + i}"
            rows.append({
                "source_id": str(uuid.uuid4())[:12],
                "entity_code": entity_code,
                "entity_name": entity_name,
                "contractor_ruc": ruc,
                "contractor_name": f"EMPRESA EJEMPLO S.A.C. {i}",
                "object_contract": f"Adquisición de bienes - Lote {i}",
                "amount": 100000.0 + i * 5000,
                "currency": "PEN",
                "start_date": f"{year}-01-01",
                "end_date": f"{year}-12-31",
                "process_type": "Adjudicación directa",
                "raw_url": f"https://www.seace.gob.pe/contratacion/ejemplo/{i}",
            })
        return rows

    def _normalize(self, data: list[dict]) -> pd.DataFrame:
        """Normaliza nombres de columnas y tipos para la tabla fact_contract."""
        if not data:
            return pd.DataFrame()
        df = pl.DataFrame(data)
        # Alinear con schema PostgreSQL
        df = df.rename({
            "source_id": "source_id",
            "entity_code": "entity_code",
            "contractor_ruc": "contractor_ruc",
            "contractor_name": "contractor_name",
            "object_contract": "object_contract",
            "amount": "amount",
            "currency": "currency",
            "start_date": "start_date",
            "end_date": "end_date",
            "process_type": "process_type",
            "raw_url": "raw_url",
        })
        df = df.with_columns(pl.lit("SEACE").alias("source"))
        if df["start_date"].dtype == pl.Utf8:
            df = df.with_columns(pl.col("start_date").str.to_date())
        if df["end_date"].dtype == pl.Utf8:
            df = df.with_columns(pl.col("end_date").str.to_date())
        return df.to_pandas()


if __name__ == "__main__":
    collector = SeaceCollector()
    df = collector.run(year=2024, limit=20)
    print(df.head())
    print(f"Registros: {len(df)}")
