"""Búsqueda de referencias y pasajes candidatos desde el corpus local."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "public" / "data"
CATALOG_PATH = DATA_DIR / "catalog.json"
STOP_WORDS = {
    "algo", "algunos", "alguno", "como", "con", "cual", "cuando", "de", "del",
    "dice", "dicen", "dijo", "el", "ella", "ellas", "ellos", "en", "era", "es",
    "esa", "ese", "eso", "esta", "este", "esto", "fue", "hace", "hay", "la",
    "las", "lo", "los", "me", "mi", "mis", "no", "nos", "o", "para", "pero",
    "por", "que", "se", "ser", "si", "sobre", "su", "sus", "te", "tiene", "un",
    "una", "uno", "versiculo", "versiculos", "y", "dios", "nada",
}
BOOK_ALIASES = {"salmo": "salmos", "salmos": "salmos"}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.casefold())
    texto = "".join(char for char in texto if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", texto)


def cargar_catalogo() -> dict[str, Any]:
    with CATALOG_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def _versiones() -> dict[str, dict[str, Any]]:
    catalog = cargar_catalogo()
    return {item["id"]: {**item, "path": DATA_DIR / item["file"]}
            for item in catalog.get("versions", [])}


def _version_info(version: str) -> dict[str, Any]:
    info = _versiones().get(version)
    if info is None:
        raise ValueError(f"Versión desconocida: {version}")
    return info


def versiones_disponibles() -> list[dict[str, str]]:
    """Lista solo colecciones que tengan un corpus JSON válido y no vacío."""
    disponibles = []
    for version, info in _versiones().items():
        try:
            with info["path"].open(encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, list) and data:
                disponibles.append({
                    "id": version,
                    "name": info["name"],
                    "translation_status": info.get("translation_status", "Por verificar"),
                    "license_status": info.get("license_status", "Por verificar"),
                })
        except (OSError, json.JSONDecodeError):
            continue
    return disponibles


def cargar_versiculos(version: str | None = None) -> list[dict[str, Any]]:
    catalog = cargar_catalogo()
    version = version or catalog.get("default_version")
    info = _version_info(version)
    with info["path"].open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list) or not data:
        raise ValueError(f"La colección {version} todavía no tiene pasajes.")
    return data


def _clave_libro(libro: str) -> str:
    clave = normalizar(libro).strip()
    return BOOK_ALIASES.get(clave, clave)


def buscar_referencia(referencia: str, version: str | None = None) -> list[dict[str, Any]]:
    """Busca una cita exacta como 'Santiago 1:5', con o sin tildes."""
    match = re.fullmatch(r"\s*(.+?)\s+(\d+)\s*[:.]\s*(\d+)\s*", referencia)
    if not match:
        return []
    libro, capitulo, versiculo = match.group(1), int(match.group(2)), int(match.group(3))
    libro_key = _clave_libro(libro)
    return [item for item in cargar_versiculos(version)
            if _clave_libro(str(item.get("book", ""))) == libro_key
            and item.get("chapter") == capitulo and item.get("verse") == versiculo]


def buscar_contexto(consulta: str, version: str | None = None, limite: int = 5) -> list[dict[str, Any]]:
    """Busca candidatos por palabras del texto y temas editoriales del corpus."""
    normalized_query = normalizar(consulta).strip()
    terms = {term for term in normalized_query.split()
             if len(term) > 2 and term not in STOP_WORDS}
    if not terms:
        return []

    scored = []
    for item in cargar_versiculos(version):
        text = normalizar(f"{item.get('book', '')} {item.get('text', '')}")
        topics = [normalizar(topic) for topic in item.get("topics", [])]
        text_terms = set(text.split())
        topic_terms = {term for topic in topics for term in topic.split()}
        text_score = sum(1 for term in terms if term in text_terms)
        topic_score = 2 * sum(1 for term in terms if term in topic_terms)
        phrase_score = 3 * sum(1 for topic in topics if len(topic.split()) > 1 and topic in normalized_query)
        score = text_score + topic_score + phrase_score
        # Exige dos puntos de relevancia: evita candidatos por una sola palabra amplia.
        if score >= 2:
            scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], pair[1].get("book", ""),
                                  pair[1].get("chapter", 0), pair[1].get("verse", 0)))
    return [item for _, item in scored[:max(0, limite)]]


def preparar_pregunta(consulta: str, version: str | None = None) -> dict[str, Any]:
    """Clasifica la petición y prepara evidencia para la interfaz o el agente."""
    catalog = cargar_catalogo()
    version = version or catalog.get("default_version")
    info = _version_info(version)
    exactos = buscar_referencia(consulta, version)
    pasajes = exactos or buscar_contexto(consulta, version)
    return {
        "question": consulta,
        "version": version,
        "version_name": info["name"],
        "source_status": info.get("source_status", "Por verificar"),
        "license_status": info.get("license_status", "Por verificar"),
        "match_type": "reference" if exactos else "description",
        "evidence": pasajes,
        "needs_agent": bool(pasajes) and not bool(exactos),
    }
