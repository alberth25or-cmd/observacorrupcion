"""
API principal - Observa Corrupción.
Endpoints: salud, exportación CSV, grafos JSON, reportes, análisis.
"""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
import json
import os

from app.config import get_settings


# Importar servicios cuando existan (evitar fallo si BD no está)
def _get_graph_loader():
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "graph_engine"))
        from graph_loader import GraphLoader
        return GraphLoader()
    except Exception:
        return None


def _get_pattern_detector():
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "graph_engine"))
        from pattern_detection import PatternDetector
        return PatternDetector()
    except Exception:
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # cleanup si hubiera conexiones globales


app = FastAPI(
    title="Observa Corrupción API",
    description="API de análisis de datos públicos para detección de posibles irregularidades",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/")
def root():
    return {"app": "Observa Corrupción", "version": "0.1.0", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/patterns")
def list_patterns(
    limit: int = Query(50, ge=1, le=500),
):
    """Devuelve patrones sospechosos detectados en el grafo."""
    detector = _get_pattern_detector()
    if not detector:
        return JSONResponse(
            status_code=503,
            content={"detail": "Pattern detection service not available (Neo4j?)."},
        )
    try:
        patterns = detector.run_all(limit_per_pattern=limit)
        return {
            "count": len(patterns),
            "patterns": [
                {
                    "pattern_type": p.pattern_type,
                    "description": p.description,
                    "entity_ids": p.entity_ids,
                    "evidence": p.evidence,
                    "severity": p.severity,
                }
                for p in patterns
            ],
        }
    finally:
        detector.close()


@app.get("/api/risk-scores")
def risk_scores(limit: int = Query(100, ge=1, le=500)):
    """Devuelve ranking de riesgo por entidad (persona/empresa)."""
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "graph_engine"))
        from pattern_detection import PatternDetector
        from risk_scoring import RiskScorer
        detector = PatternDetector()
        scorer = RiskScorer(detector)
        patterns = detector.run_all(limit_per_pattern=200)
        scores = scorer.score_from_patterns(patterns)[:limit]
        return {
            "scores": [
                {
                    "entity_type": s.entity_type,
                    "entity_id": s.entity_id,
                    "score": s.score,
                    "factors": s.factors,
                    "pattern_count": s.pattern_count,
                }
                for s in scores
            ]
        }
    except Exception as e:
        return JSONResponse(status_code=503, content={"detail": str(e)})


@app.get("/api/graph/export")
def export_graph(
    format: str = Query("json", description="json | nodes_edges"),
):
    """
    Exporta grafo para visualización.
    json: lista de nodos y aristas en formato { nodes: [], edges: [] }.
    """
    loader = _get_graph_loader()
    if not loader:
        return JSONResponse(status_code=503, content={"detail": "Neo4j not available."})
    try:
        with loader.driver.session() as session:
            # Nodos: id canónico desde propiedades
            r = session.run("MATCH (n) RETURN labels(n)[0] AS label, properties(n) AS props LIMIT 2000")
            nodes = []
            seen = set()
            for rec in r:
                label = rec["label"] or "Node"
                props = rec["props"] or {}
                node_id = props.get("ruc") or props.get("doc_number") or props.get("code") or props.get("source_id") or ""
                if not node_id:
                    node_id = f"{label}_{len(nodes)}"
                node_id = str(node_id)
                if node_id in seen:
                    continue
                seen.add(node_id)
                nodes.append({"id": node_id, "label": label, "properties": props})
            # Aristas con source/target (id del nodo)
            r2 = session.run("""
                MATCH (a)-[r]->(b)
                WITH properties(a) AS a_props, properties(b) AS b_props, type(r) AS type, properties(r) AS props
                LIMIT 3000
                RETURN a_props, b_props, type, props
            """)
            def id_from_props(p):
                return (p or {}).get("ruc") or (p or {}).get("doc_number") or (p or {}).get("code") or (p or {}).get("source_id") or ""
            edges = []
            for i, rec in enumerate(r2):
                a_props = rec.get("a_props") or {}
                b_props = rec.get("b_props") or {}
                src = id_from_props(a_props) or f"src_{i}"
                tgt = id_from_props(b_props) or f"tgt_{i}"
                edges.append({
                    "id": f"e{i}",
                    "source": str(src),
                    "target": str(tgt),
                    "type": rec.get("type", ""),
                    "properties": rec.get("props") or {},
                })
            return {"nodes": nodes, "edges": edges}
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})
    finally:
        loader.close()


@app.get("/api/reports/executive")
def report_executive():
    """Genera o devuelve enlace al reporte ejecutivo (PDF). Placeholder."""
    reports_dir = Path(get_settings().reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    # En producción aquí se llamaría al generador de reportes (LLM + ReportLab)
    path = reports_dir / "reporte_ejecutivo_placeholder.pdf"
    if not path.exists():
        return {"message": "Report not generated yet. Run pipeline to generate.", "path": str(path)}
    return FileResponse(path, media_type="application/pdf", filename=path.name)


@app.get("/api/export/csv")
def export_csv(
    dataset: str = Query("contracts", description="contracts | donations | patterns"),
):
    """Exportación CSV. Placeholder: en producción leería desde PostgreSQL."""
    return {"message": f"CSV export for '{dataset}' not implemented in this stub. Use DB export."}
