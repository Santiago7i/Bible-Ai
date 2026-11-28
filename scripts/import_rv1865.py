"""Importa los 66 JSON de aruljohn a un índice SQLite de solo lectura en runtime."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "sources"
DATABASE = ROOT / "data" / "rv1865.sqlite"
sys.path.insert(0, str(ROOT))
from services.bible_service import BOOK_ALIASES, normalizar  # noqa: E402


def import_corpus() -> tuple[int, int]:
    books_file = SOURCE / "Books.json"
    books = json.loads(books_file.read_text(encoding="utf-8"))
    if len(books) != 66:
        raise ValueError(f"Se esperaban 66 libros; el índice de origen contiene {len(books)}.")
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    if DATABASE.exists():
        DATABASE.unlink()
    connection = sqlite3.connect(DATABASE)
    try:
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("""CREATE TABLE verses (
          id INTEGER PRIMARY KEY, book TEXT NOT NULL, book_order INTEGER NOT NULL,
          chapter INTEGER NOT NULL, verse INTEGER NOT NULL, text TEXT NOT NULL,
          UNIQUE(book, chapter, verse)
        )""")
        total = 0
        for order, source_book in enumerate(books):
            path = SOURCE / f"{source_book}.json"
            if not path.is_file():
                raise FileNotFoundError(f"Falta el archivo fuente: {path.name}")
            data = json.loads(path.read_text(encoding="utf-8"))
            book = BOOK_ALIASES.get(normalizar(source_book), source_book)
            rows = []
            for chapter in data.get("chapters", []):
                for verse in chapter.get("verses", []):
                    text = verse.get("text")
                    if not isinstance(text, str) or not text.strip():
                        raise ValueError(f"Texto inválido: {source_book} {chapter.get('chapter')}:{verse.get('verse')}")
                    rows.append((book, order, int(chapter["chapter"]), int(verse["verse"]), text.strip()))
            if not rows:
                raise ValueError(f"El libro no contiene versículos: {source_book}")
            connection.executemany(
                "INSERT INTO verses(book, book_order, chapter, verse, text) VALUES (?, ?, ?, ?, ?)", rows
            )
            total += len(rows)
        connection.execute("CREATE INDEX idx_verses_reference ON verses(book, chapter, verse)")
        connection.execute("CREATE INDEX idx_verses_order ON verses(book_order, chapter, verse)")
        connection.commit()
    finally:
        connection.close()
    return len(books), total


if __name__ == "__main__":
    books_count, verses_count = import_corpus()
    print(f"Índice creado: {books_count} libros y {verses_count:,} versículos en {DATABASE.relative_to(ROOT)}")
