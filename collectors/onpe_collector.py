"""
Colector de financiamiento político - ONPE.
Estructura preparada para integrar datos abiertos de donaciones y gastos de campaña.
"""
from typing import Any

import pandas as pd
import polars as pl

from .base_collector import BaseCollector


class OnpeCollector(BaseCollector):
    """Recolecta datos de donaciones y financiamiento de campañas (ONPE)."""

    source_name = "ONPE"

    def fetch(
        self,
        election_year: int | None = None,
        limit: int | None = None,
        **kwargs: Any,
    ) -> pd.DataFrame:
        """Obtiene donaciones. En producción: dataset ONPE o API."""
        data = self._fetch_mock(
            election_year=election_year or 2024,
            limit=limit or 500,
        )
        return self._normalize(data)

    def _fetch_mock(self, election_year: int, limit: int) -> list[dict]:
        """Datos de ejemplo. Sustituir por descarga real ONPE."""
        import uuid
        rows = []
        for i in range(min(limit, 30)):
            # Alternar persona / empresa
            if i % 2 == 0:
                donor_doc = f"4{10000000 + i}"
                donor_name = f"DONANTE PERSONA {i}"
                donor_type = "persona"
            else:
                donor_doc = f"20{10000000 + i}"
                donor_name = f"EMPRESA DONANTE S.A.C. {i}"
                donor_type = "empresa"
            rows.append({
                "source_id": str(uuid.uuid4())[:12],
                "donor_doc": donor_doc,
                "donor_name": donor_name,
                "donor_type": donor_type,
                "amount": 5000.0 + i * 1000,
                "currency": "PEN",
                "candidate_or_party": "PARTIDO EJEMPLO" if i % 3 == 0 else "CANDIDATO EJEMPLO",
                "election_year": election_year,
            })
        return rows

    def _normalize(self, data: list[dict]) -> pd.DataFrame:
        if not data:
            return pd.DataFrame()
        df = pl.DataFrame(data)
        df = df.with_columns(pl.lit("ONPE").alias("source"))
        return df.to_pandas()


if __name__ == "__main__":
    c = OnpeCollector()
    df = c.run(election_year=2024, limit=20)
    print(df.head())
