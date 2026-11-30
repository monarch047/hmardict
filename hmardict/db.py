from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Union

from .grammar import grammar_sections, phrases

DEFAULT_DB_PATH = Path("/home/joshua/Documents/Hmar_Unified.db")
_BUNDLED_LEXICON = Path(__file__).resolve().parent / "data" / "Hmar_Unified_Lexicon.json"
_DOCS_LEXICON = Path("/home/joshua/Documents/Hmar_Unified_Lexicon.json")
DEFAULT_LEXICON_PATH = _DOCS_LEXICON if _DOCS_LEXICON.exists() else _BUNDLED_LEXICON
DEFAULT_BIBLE_PATH = Path("/home/joshua/Documents/Pathien_Lekhabu_Inthieng_HMARCLBSI.json")

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

DROP TABLE IF EXISTS lexicon;
DROP TABLE IF EXISTS lexicon_fts;
DROP TABLE IF EXISTS verses;
DROP TABLE IF EXISTS verses_fts;
DROP TABLE IF EXISTS grammar_sections;
DROP TABLE IF EXISTS phrases;

CREATE TABLE lexicon (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT NOT NULL,
    word_lower TEXT NOT NULL,
    word_lang TEXT NOT NULL,
    definition TEXT NOT NULL,
    pos TEXT,
    pronunciation TEXT,
    dict_type TEXT,
    source TEXT,
    bible_freq INTEGER DEFAULT 0
);

CREATE INDEX idx_lexicon_lang_word ON lexicon(word_lang, word_lower);
CREATE INDEX idx_lexicon_word_lower ON lexicon(word_lower);

CREATE VIRTUAL TABLE lexicon_fts USING fts5(
    word,
    definition,
    word_lang UNINDEXED,
    content='lexicon',
    content_rowid='id'
);

CREATE TABLE verses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_code TEXT NOT NULL,
    book_name TEXT NOT NULL,
    testament TEXT NOT NULL,
    chapter INTEGER NOT NULL,
    verse TEXT NOT NULL,
    text TEXT NOT NULL
);

CREATE INDEX idx_verses_ref ON verses(book_code, chapter, verse);

CREATE VIRTUAL TABLE verses_fts USING fts5(
    text,
    book_code UNINDEXED,
    book_name UNINDEXED,
    chapter UNINDEXED,
    verse UNINDEXED,
    content='verses',
    content_rowid='id'
);

CREATE TABLE grammar_sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);

CREATE TABLE phrases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    english TEXT NOT NULL,
    hmar TEXT NOT NULL,
    ipa TEXT,
    reference TEXT
);
"""


def build_database(
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    lexicon_path: Union[str, Path] = DEFAULT_LEXICON_PATH,
    bible_path: Union[str, Path] = DEFAULT_BIBLE_PATH,
) -> dict:
    """Build a comprehensive SQLite + FTS5 database from the unified lexicon, grammar, and Bible corpus."""
    db_path = Path(db_path)
    lexicon_path = Path(lexicon_path)
    bible_path = Path(bible_path)

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(SCHEMA_SQL)

        # 1. Populate lexicon
        lex_count = 0
        if lexicon_path.exists():
            lex = json.loads(lexicon_path.read_text(encoding="utf-8"))
            rows = []
            for lang_key, wlang in (("hmr_to_en", "hmr"), ("en_to_hmr", "en")):
                for word_lower, entries in lex.get(lang_key, {}).items():
                    for e in entries:
                        rows.append(
                            (
                                e.get("word", ""),
                                word_lower,
                                wlang,
                                e.get("definition") or "",
                                e.get("pos"),
                                e.get("pronunciation"),
                                e.get("dict_type"),
                                e.get("source"),
                                e.get("bible_freq") or 0,
                            )
                        )
            conn.executemany(
                """
                INSERT INTO lexicon (
                    word, word_lower, word_lang, definition,
                    pos, pronunciation, dict_type, source, bible_freq
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.execute("INSERT INTO lexicon_fts(lexicon_fts) VALUES('rebuild')")
            lex_count = len(rows)

        # 2. Populate Bible verses
        verse_count = 0
        if bible_path.exists():
            bible = json.loads(bible_path.read_text(encoding="utf-8"))
            v_rows = []
            for book in bible.get("books", []):
                for ch in book.get("chapters", []):
                    for vk, vt in ch.get("verses", {}).items():
                        v_rows.append(
                            (
                                book["code"],
                                book["name"],
                                book.get("testament", ""),
                                ch["chapter"],
                                str(vk),
                                vt,
                            )
                        )
            conn.executemany(
                """
                INSERT INTO verses (
                    book_code, book_name, testament, chapter, verse, text
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                v_rows,
            )
            conn.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
            verse_count = len(v_rows)

        # 3. Populate grammar sections
        g_rows = [(title, body) for title, body in grammar_sections().items()]
        conn.executemany("INSERT INTO grammar_sections (title, body) VALUES (?, ?)", g_rows)

        # 4. Populate curated phrases
        p_rows = [
            (p.category, p.english, p.hmar, p.ipa, p.reference)
            for p in phrases()
        ]
        conn.executemany(
            "INSERT INTO phrases (category, english, hmar, ipa, reference) VALUES (?, ?, ?, ?, ?)",
            p_rows,
        )

        conn.commit()
        return {
            "db_path": str(db_path),
            "lexicon_entries": lex_count,
            "verses": verse_count,
            "grammar_sections": len(g_rows),
            "phrases": len(p_rows),
        }
    finally:
        conn.close()
