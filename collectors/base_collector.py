"""
Base para colectores de datos públicos.
Cada fuente (SEACE, MEF, ONPE, etc.) implementa un collector que hereda de BaseCollector.
Buenas prácticas: trazabilidad, idempotencia, manejo de errores y rate limiting.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential


class BaseCollector(ABC):
    """Clase base para todos los colectores de datos públicos."""

    source_name: str = "BASE"
    default_landing_dir: Path = Path("data/landing")

    def __init__(self, landing_dir: Path | None = None):
        self.landing_dir = Path(landing_dir or self.default_landing_dir)
        self.landing_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def fetch(self, **kwargs: Any) -> pd.DataFrame:
        """Obtiene datos de la fuente. Debe devolver un DataFrame normalizado."""
        pass

    def save_raw(self, df: pd.DataFrame, suffix: str = "") -> Path:
        """Guarda datos crudos en Parquet con timestamp para trazabilidad."""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        name = f"{self.source_name.lower()}{suffix}_{timestamp}.parquet"
        path = self.landing_dir / self.source_name / name
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path, index=False)
        return path

    def run(self, save: bool = True, **kwargs: Any) -> pd.DataFrame:
        """Ejecuta fetch y opcionalmente guarda en landing."""
        df = self.fetch(**kwargs)
        if save and not df.empty:
            self.save_raw(df, **kwargs)
        return df

    @staticmethod
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def http_get(url: str, **kwargs: Any) -> Any:
        """Petición HTTP con reintentos para evitar fallos transitorios."""
        import httpx
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url, **kwargs)
            resp.raise_for_status()
            return resp
