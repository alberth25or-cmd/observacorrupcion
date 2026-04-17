"""
Normalización de identidades: DNI, RUC, nombres.
Objetivo: unificar variantes para cruce entre fuentes y carga al grafo.
Buenas prácticas: reglas deterministas primero; fuzzy matching opcional y auditable.
"""
import re
from typing import Optional


def normalize_doc_number(doc: Optional[str], doc_type: str = "DNI") -> Optional[str]:
    """
    Limpia y valida número de documento.
    - Elimina espacios, guiones, puntos.
    - DNI: 8 dígitos (Perú).
    - RUC: 11 dígitos (Perú).
    """
    if not doc or not isinstance(doc, str):
        return None
    cleaned = re.sub(r"[\s\-\.]", "", doc.strip())
    if not cleaned.isdigit():
        return None
    if doc_type.upper() == "DNI" and len(cleaned) == 8:
        return cleaned
    if doc_type.upper() in ("RUC", "CE") or (doc_type.upper() == "RUC" and len(cleaned) == 11):
        return cleaned[:11] if len(cleaned) >= 11 else (cleaned if len(cleaned) == 8 else None)
    # RUC 11 dígitos
    if len(cleaned) == 11:
        return cleaned
    if len(cleaned) == 8:
        return cleaned  # DNI
    return None


def normalize_name(name: Optional[str]) -> Optional[str]:
    """
    Normaliza nombre para matching: mayúsculas, elimina acentos (básico),
    colapsa espacios múltiples, elimina caracteres no alfabéticos excepto espacios.
    """
    if not name or not isinstance(name, str):
        return None
    # Normalizar espacios y mayúsculas
    s = " ".join(name.upper().split())
    # Reemplazo básico de acentos (expandir según necesidad)
    replacements = {
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
        "Ñ": "N",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    # Solo letras y espacios
    s = re.sub(r"[^A-Z\s]", "", s)
    return " ".join(s.split()).strip() or None


def infer_doc_type(doc: Optional[str]) -> str:
    """Infiere tipo de documento por longitud. DNI 8, RUC 11."""
    n = normalize_doc_number(doc, "RUC")
    if not n:
        return "UNKNOWN"
    if len(n) == 11:
        return "RUC"
    if len(n) == 8:
        return "DNI"
    return "UNKNOWN"


def person_identity_key(doc_type: str, doc_number: Optional[str]) -> Optional[tuple[str, str]]:
    """Clave canónica para persona: (doc_type, doc_number) normalizado."""
    doc = normalize_doc_number(doc_number, doc_type)
    if not doc:
        return None
    if len(doc) == 11:
        return ("RUC", doc)
    if len(doc) == 8:
        return ("DNI", doc)
    return (doc_type.upper(), doc)
