"""Búsqueda local en el corpus completo RV1865; no llama a ningún modelo."""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATABASE_PATH = DATA_DIR / "rv1865.sqlite"
TOPICS_PATH = DATA_DIR / "bible_topics.json"
VERSION_ID = "rv1865"
VERSION_NAME = "Reina-Valera 1865"
BOOK_ALIASES = {
    "genesis": "Génesis", "exodo": "Éxodo", "levitico": "Levítico", "numeros": "Números",
    "deuteronomio": "Deuteronomio", "josue": "Josué", "jueces": "Jueces", "rut": "Rut",
    "1 samuel": "1 Samuel", "2 samuel": "2 Samuel", "1 reyes": "1 Reyes", "2 reyes": "2 Reyes",
    "1 cronicas": "1 Crónicas", "2 cronicas": "2 Crónicas", "esdras": "Esdras", "nehemias": "Nehemías",
    "ester": "Ester", "job": "Job", "salmo": "Salmos", "salmos": "Salmos",
    "proverbio": "Proverbios", "proverbios": "Proverbios", "eclesiastes": "Eclesiastés",
    "cantares": "Cantares", "cantar de los cantares": "Cantares", "isaias": "Isaías",
    "jeremias": "Jeremías", "lamentaciones": "Lamentaciones", "ezequiel": "Ezequiel", "daniel": "Daniel",
    "oseas": "Oseas", "joel": "Joel", "amos": "Amós", "abdias": "Abdías", "jonas": "Jonás",
    "miqueas": "Miqueas", "nahum": "Nahum", "habacuc": "Habacuc", "sofonias": "Sofonías",
    "hageo": "Hageo", "aggeo": "Hageo", "zacarias": "Zacarías", "malaquias": "Malaquías",
    "mateo": "Mateo", "san mateo": "Mateo", "marcos": "Marcos", "san marcos": "Marcos",
    "lucas": "Lucas", "san lucas": "Lucas", "juan": "Juan", "san juan": "Juan",
    "hechos": "Hechos", "los actos": "Hechos", "romanos": "Romanos",
    "1 corintios": "1 Corintios", "2 corintios": "2 Corintios", "galatas": "Gálatas", "efesios": "Efesios",
    "filipenses": "Filipenses", "colosenses": "Colosenses", "1 tesalonicenses": "1 Tesalonicenses",
    "2 tesalonicenses": "2 Tesalonicenses", "1 timoteo": "1 Timoteo", "2 timoteo": "2 Timoteo",
    "tito": "Tito", "filemon": "Filemón", "hebreos": "Hebreos", "santiago": "Santiago",
    "1 pedro": "1 Pedro", "1 san pedro": "1 Pedro", "2 pedro": "2 Pedro", "2 san pedro": "2 Pedro",
    "1 juan": "1 Juan", "1 san juan": "1 Juan", "2 juan": "2 Juan", "2 san juan": "2 Juan",
    "3 juan": "3 Juan", "3 san juan": "3 Juan", "judas": "Judas", "san judas": "Judas",
    "apocalipsis": "Apocalipsis", "revelacion": "Apocalipsis",
}
STOP_WORDS = set("a al algo algunos algun alguna ante bajo cada como con contra cual cuando de del desde donde dos el ella ellas ellos en entre era es esa ese eso esta este esto fue ha hace hay la las le les lo los mas me mi mis muy ni no nos o os otra para pero por porque que quien se sin sobre su sus te tiene tu un una uno y ya versiculo versiculos biblia libro dice dicen habla habla de trata trata sobre".split())


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.casefold())
    texto = "".join(char for char in texto if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", texto).strip()


def _database() -> sqlite3.Connection:
    if not DATABASE_PATH.is_file():
        raise OSError("No se encontró el índice RV1865. Ejecuta: python scripts/import_rv1865.py")
    connection = sqlite3.connect(f"{DATABASE_PATH.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def versiones_disponibles() -> list[dict[str, str]]:
    return [{"id": VERSION_ID, "name": VERSION_NAME,
             "translation_status": "Revisión indicada por la fuente del corpus; por verificar independientemente",
             "license_status": "Licencia del repositorio MIT; derechos del texto en revisión"}]


def _parse_reference(consulta: str) -> tuple[str, int, int | None, int | None] | None:
    match = re.fullmatch(
        r"\s*(.+?)\s+(\d+)(?:(?:\s*[:.]\s*|\s+)(\d+)(?:\s*[-–]\s*(\d+))?)?\s*",
        consulta,
    )
    if not match:
        return None
    raw_book, chapter, start, end = match.groups()
    key = normalizar(raw_book)
    book = BOOK_ALIASES.get(key)
    if book is None:
        return None
    return book, int(chapter), int(start) if start else None, int(end) if end else None


def _as_verse(row: sqlite3.Row) -> dict[str, Any]:
    return {"book": row["book"], "chapter": row["chapter"], "verse": row["verse"], "text": row["text"]}


def _find_reference(parsed: tuple[str, int, int | None, int | None]) -> list[dict[str, Any]]:
    book, chapter, start, end = parsed
    query = "SELECT book, chapter, verse, text FROM verses WHERE book=? AND chapter=?"
    values: list[Any] = [book, chapter]
    if start is not None:
        query += " AND verse BETWEEN ? AND ?"
        values.extend([start, end if end is not None else start])
    query += " ORDER BY verse LIMIT 180"
    with _database() as connection:
        rows = connection.execute(query, values).fetchall()
    return [_as_verse(row) for row in rows]


def buscar_referencia(referencia: str, version: str | None = None) -> list[dict[str, Any]]:
    if version and version != VERSION_ID:
        raise ValueError(f"Versión desconocida: {version}")
    parsed = _parse_reference(referencia)
    return _find_reference(parsed) if parsed else []


@lru_cache(maxsize=1)
def _all_verses() -> tuple[dict[str, Any], ...]:
    with _database() as connection:
        rows = connection.execute("SELECT book, chapter, verse, text FROM verses ORDER BY book_order, chapter, verse").fetchall()
    return tuple(_as_verse(row) for row in rows)


@lru_cache(maxsize=1)
def _search_index() -> tuple[tuple[dict[str, Any], frozenset[str]], ...]:
    return tuple((item, frozenset(normalizar(item["text"]).split())) for item in _all_verses())


def _book_filter(query: str) -> tuple[str | None, str]:
    padded = f" {normalizar(query)} "
    for alias in sorted(BOOK_ALIASES, key=len, reverse=True):
        phrase = f" {alias} "
        if phrase in padded:
            return BOOK_ALIASES[alias], padded.replace(phrase, " ", 1).strip()
    return None, padded.strip()


@lru_cache(maxsize=1)
def _topic_catalog() -> list[dict[str, Any]]:
    with TOPICS_PATH.open(encoding="utf-8") as file:
        data = json.load(file)
    return data.get("topics", [])


def _matched_topics(query: str) -> list[dict[str, Any]]:
    normalized = f" {normalizar(query)} "
    matches: list[tuple[int, dict[str, Any]]] = []
    for topic in _topic_catalog():
        for alias in topic.get("aliases", []):
            phrase = f" {normalizar(alias)} "
            if phrase in normalized:
                matches.append((len(phrase.split()), topic))
    if not matches:
        return []
    # Gana la expresión más específica. La búsqueda ambigua «plagas» conserva ambos temas.
    specificity = max(score for score, _ in matches)
    selected: dict[str, dict[str, Any]] = {}
    for score, topic in matches:
        if score == specificity:
            selected[topic["id"]] = topic
    return list(selected.values())


def _topic_evidence(topics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evidence: dict[tuple[str, int, int], dict[str, Any]] = {}
    for topic in topics:
        for passage in topic.get("passages", []):
            book = BOOK_ALIASES.get(normalizar(passage["book"]))
            if not book:
                continue
            verses = _find_reference((
                book, int(passage["chapter"]), int(passage["start"]), int(passage["end"]),
            ))
            for verse in verses:
                key = (verse["book"], verse["chapter"], verse["verse"])
                evidence[key] = verse
    order = {verse["book"]: index for index, verse in enumerate(_all_verses())}
    return [evidence[key] for key in sorted(evidence, key=lambda k: (order.get(k[0], 0), k[1], k[2]))]


def buscar_contexto(consulta: str, version: str | None = None, limite: int = 5) -> list[dict[str, Any]]:
    """Búsqueda lexical local con filtro opcional de libro; cero llamadas a IA."""
    if version and version != VERSION_ID:
        raise ValueError(f"Versión desconocida: {version}")
    book_filter, query = _book_filter(consulta)
    terms = {term for term in query.split() if len(term) > 2 and term not in STOP_WORDS}
    if not terms:
        return []
    if len(terms) == 1 and not book_filter:
        term = next(iter(terms))
        matches = [item for item, tokens in _search_index() if term in tokens]
        # Las palabras específicas (por ejemplo, «nazareo») sirven como búsqueda solitaria;
        # los términos muy frecuentes necesitan más contexto para no devolver resultados al azar.
        return matches[:max(0, limite)] if 0 < len(matches) <= 120 else []
    full_phrase = normalizar(consulta)
    scored = []
    for item, text_terms in _search_index():
        if book_filter and item["book"] != book_filter:
            continue
        matched = terms & text_terms
        phrase_match = len(terms) > 1 and full_phrase in normalizar(item["text"])
        if not matched and not phrase_match:
            continue
        # Una sola palabra de contenido basta si el usuario indicó el libro.
        if len(matched) < (1 if book_filter else 2) and not phrase_match:
            continue
        scored.append((len(matched) + (4 if phrase_match else 0), item))
    book_order = {verse["book"]: index for index, verse in enumerate(_all_verses())}
    scored.sort(key=lambda pair: (-pair[0], book_order.get(pair[1]["book"], 0),
                                  pair[1]["chapter"], pair[1]["verse"]))
    return [item for _, item in scored[:max(0, limite)]]


def _with_nearby(verses: list[dict[str, Any]], radius: int = 1) -> list[dict[str, Any]]:
    if not verses:
        return []
    keys = {(v["book"], v["chapter"], v["verse"]) for v in verses}
    for verse in verses:
        start = max(1, verse["verse"] - radius)
        end = verse["verse"] + radius
        for adjacent in _find_reference((verse["book"], verse["chapter"], start, end)):
            keys.add((adjacent["book"], adjacent["chapter"], adjacent["verse"]))
    by_key = {(v["book"], v["chapter"], v["verse"]): v for v in _all_verses()}
    order = {verse["book"]: index for index, verse in enumerate(_all_verses())}
    return [by_key[key] for key in sorted(keys, key=lambda k: (order.get(k[0], 0), k[1], k[2])) if key in by_key]


def preparar_pregunta(consulta: str, version: str | None = None) -> dict[str, Any]:
    version = version or VERSION_ID
    if version != VERSION_ID:
        raise ValueError(f"Versión desconocida: {version}")
    parsed = _parse_reference(consulta)
    topics = [] if parsed else _matched_topics(consulta)
    hits = _find_reference(parsed) if parsed else (
        _topic_evidence(topics) if topics else buscar_contexto(consulta, version)
    )
    evidence = hits if parsed or topics else _with_nearby(hits[:3])
    context_evidence = (hits if topics else
                        _with_nearby(hits[:24] if parsed and len(hits) > 1 else hits[:3]))
    return {
        "question": consulta,
        "version": VERSION_ID,
        "version_name": VERSION_NAME,
        "source_status": "Corpus importado desde aruljohn/Reina-Valera; edición 1865 indicada por el proyecto, pendiente de verificación independiente",
        "license_status": "El repositorio incluye licencia MIT; derechos del texto bíblico deben verificarse antes de uso comercial",
        "match_type": "reference" if parsed else "topic" if topics else "description",
        "matched_topics": [topic["label"] for topic in topics],
        "evidence": evidence,
        "context_evidence": context_evidence,
        "needs_agent": bool(evidence) and not bool(parsed),
    }
