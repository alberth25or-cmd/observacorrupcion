"""
Generación automática de reportes: PDF ejecutivo y resumen con LLM.
Usa ReportLab para PDF y opcionalmente OpenAI para redacción.
"""
from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def generate_executive_report_pdf(
    output_path: Path,
    title: str = "Reporte Ejecutivo - Observa Corrupción",
    sections: list[dict[str, Any]] | None = None,
    patterns_summary: dict | None = None,
) -> Path:
    """
    Genera un PDF de reporte ejecutivo con ReportLab.
    sections: lista de { "heading": str, "body": str }
    patterns_summary: { "total": int, "by_type": { "pattern_type": count } }
    """
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    story = []

    # Título
    story.append(Paragraph(title, styles["Title"]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(f"Fecha de generación: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    story.append(Spacer(1, 1 * cm))

    if sections:
        for sec in sections:
            story.append(Paragraph(sec.get("heading", ""), styles["Heading2"]))
            story.append(Paragraph(sec.get("body", "").replace("\n", "<br/>"), styles["Normal"]))
            story.append(Spacer(1, 0.5 * cm))

    if patterns_summary:
        story.append(Paragraph("Resumen de patrones detectados", styles["Heading2"]))
        total = patterns_summary.get("total", 0)
        story.append(Paragraph(f"Total de hallazgos: <b>{total}</b>", styles["Normal"]))
        by_type = patterns_summary.get("by_type", {})
        if by_type:
            data = [["Tipo de patrón", "Cantidad"]]
            for k, v in by_type.items():
                data.append([k, str(v)])
            t = Table(data)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ]))
            story.append(t)
        story.append(Spacer(1, 1 * cm))

    story.append(Paragraph(
        "Este reporte fue generado automáticamente por la plataforma Observa Corrupción. "
        "Los hallazgos constituyen indicios que requieren verificación.",
        styles["Normal"],
    ))
    doc.build(story)
    return output_path


def build_report_from_patterns(patterns: list[Any], output_dir: Path) -> Path:
    """Construye resumen de patrones y genera PDF."""
    from collections import Counter
    by_type = Counter(p.pattern_type for p in patterns)
    patterns_summary = {"total": len(patterns), "by_type": dict(by_type)}
    sections = [
        {
            "heading": "Objetivo",
            "body": "Este reporte presenta un resumen de los patrones de posible irregularidad "
                    "detectados mediante el análisis de datos públicos (contratos, donaciones, funcionarios).",
        },
        {
            "heading": "Metodología",
            "body": "Se utilizan grafos de relaciones (Neo4j) para cruzar entidades y detectar "
                    "vínculos como funcionario-empresa contratista, donantes que reciben contratos, "
                    "y personas en múltiples entidades.",
        },
    ]
    output_path = output_dir / f"reporte_ejecutivo_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.pdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return generate_executive_report_pdf(
        output_path,
        sections=sections,
        patterns_summary=patterns_summary,
    )
