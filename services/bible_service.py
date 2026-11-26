"""Búsqueda bíblica independiente del modelo de IA.

Cada archivo de versión debe ser una lista de objetos con book, chapter,
verse y text. Este módulo nunca genera ni completa el texto de un versículo.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    "rv1909": {"name": "Reina-Valera 1909", "path": ROOT / "public" / "data" / "bible_rv1909.json"},
    "default": {"name": "Reina-Valera (muestra)", "path": ROOT / "public" / "data" / "bible_demo.json"},
}


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.casefold())
    texto = "".join(char for char in texto if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", texto)


def versiones_disponibles() -> list[dict[str, str]]:
    """Devuelve únicamente las versiones con un archivo que contiene pasajes."""
    disponibles = []
    for key, info in VERSIONS.items():
        try:
            with info["path"].open(encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, list) and data:
                disponibles.append({"id": key, "name": info["name"]})
        except (OSError, json.JSONDecodeError):
            continue
    return disponibles


def cargar_versiculos(version: str = "default") -> list[dict[str, Any]]:
    """Carga una versión disponible; no sustituye silenciosamente una versión."""
    if version not in VERSIONS:
        raise ValueError(f"Versión desconocida: {version}")
    path = VERSIONS[version]["path"]
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list) or not data:
        raise ValueError(f"La versión {version} todavía no tiene datos.")
    return data


def buscar_referencia(referencia: str, version: str = "default") -> list[dict[str, Any]]:
    """Busca referencias como 'Juan 3:16' o '1 Juan 4:8'."""
    match = re.fullmatch(r"\s*(.+?)\s+(\d+)\s*[:.]\s*(\d+)\s*", referencia)
    if not match:
        return []
    book, chapter, verse = match.group(1), int(match.group(2)), int(match.group(3))
    book_key = _normalizar(book).strip()
    return [item for item in cargar_versiculos(version)
            if _normalizar(str(item.get("book", ""))).strip() == book_key
            and item.get("chapter") == chapter and item.get("verse") == verse]


def buscar_contexto(consulta: str, version: str = "default", limite: int = 5) -> list[dict[str, Any]]:
    """Recupera pasajes candidatos por coincidencia léxica para dar contexto a IA."""
    omitidas = {"porque", "como", "para", "pero", "sobre", "dice", "dicen", "esta", "este", "eso", "que", "los", "las", "una", "uno", "del", "con"}
    terms = {term for term in _normalizar(consulta).split() if len(term) > 2 and term not in omitidas}
    if not terms:
        return []
    scored = []
    for item in cargar_versiculos(version):
        haystack = _normalizar(f"{item.get('book', '')} {item.get('text', '')}")
        score = sum(1 for term in terms if term in haystack)
        if score:
            scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1].get("book", ""), pair[1].get("chapter", 0), pair[1].get("verse", 0)))
    return [item for _, item in scored[:max(0, limite)]]


def preparar_pregunta(consulta: str, version: str = "default") -> dict[str, Any]:
    """Devuelve evidencia recuperada e indica cuándo hace falta el agente IA.

    `needs_agent` es una señal para el orquestador, no una respuesta generada.
    El agente debe distinguir texto bíblico, interpretación e incertidumbre.
    """
    referencia = buscar_referencia(consulta, version)
    pasajes = referencia or buscar_contexto(consulta, version)
    return {
        "question": consulta,
        "version": version,
        "evidence": pasajes,
        "needs_agent": not bool(referencia),
        "reason": "pregunta de interpretación o búsqueda temática" if not referencia else None,
    }
