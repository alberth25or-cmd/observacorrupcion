"""
Sistema de scoring de riesgo de corrupción.
Combina factores: patrones detectados, volumen de contratos, donaciones, multi-entidad.
Score 0-100; mayor = mayor riesgo.
"""
from dataclasses import dataclass
from typing import Any

from pattern_detection import PatternDetector, PatternMatch


@dataclass
class RiskScore:
    entity_type: str  # person, company, public_entity
    entity_id: str
    score: float
    factors: dict[str, Any]
    pattern_count: int


class RiskScorer:
    """Calcula score de riesgo a partir de patrones detectados y opcionalmente datos de volumen."""

    def __init__(self, pattern_detector: PatternDetector | None = None):
        self.detector = pattern_detector or PatternDetector()

    def _severity_weight(self, severity: str) -> float:
        w = {"low": 10, "medium": 25, "high": 45, "critical": 70}
        return w.get(severity, 20)

    def score_from_patterns(self, patterns: list[PatternMatch] | None = None) -> list[RiskScore]:
        """
        Agrega por entidad (person/company) y calcula score.
        Score base por cada patrón según severidad; cap 100.
        """
        if patterns is None:
            patterns = self.detector.run_all(limit_per_pattern=200)
        agg: dict[tuple[str, str], list[PatternMatch]] = {}
        for p in patterns:
            for key, eid in p.entity_ids.items():
                if not eid:
                    continue
                if "person" in key or "doc" in key or "rep_doc" in key:
                    entity_type = "person"
                elif "company" in key or "ruc" in key:
                    entity_type = "company"
                elif "entity_code" in key:
                    entity_type = "public_entity"
                else:
                    entity_type = "unknown"
                k = (entity_type, str(eid))
                agg.setdefault(k, []).append(p)
        results = []
        for (entity_type, entity_id), matches in agg.items():
            total = sum(self._severity_weight(m.severity) for m in matches)
            # Normalizar a 0-100 (máximo ~70 por patrón crítico; 2-3 patrones pueden llegar a 100)
            score = min(100.0, total * 0.5 + min(len(matches) * 5, 30))
            factors = {
                "pattern_types": list({m.pattern_type for m in matches}),
                "count": len(matches),
                "severities": [m.severity for m in matches],
            }
            results.append(
                RiskScore(
                    entity_type=entity_type,
                    entity_id=entity_id,
                    score=round(score, 2),
                    factors=factors,
                    pattern_count=len(matches),
                )
            )
        return sorted(results, key=lambda x: -x.score)
