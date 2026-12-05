from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

from .grammar import grammar_sections, phrases

DEFAULT_DB_PATH = Path("/home/joshua/Documents/Hmar_Unified.db")
_BUNDLED_LEXICON = Path(__file__).resolve().parent / "data" / "Hmar_Unified_Lexicon.json"
_DOCS_LEXICON = Path("/home/joshua/Documents/Hmar_Unified_Lexicon.json")
DEFAULT_LEXICON_PATH = _DOCS_LEXICON if _DOCS_LEXICON.exists() else _BUNDLED_LEXICON
DEFAULT_BIBLE_PATH = Path("/home/joshua/Documents/Pathien_Lekhabu_Inthieng_HMARCLBSI.json")
DEFAULT_PROSE_DIR = Path("/home/joshua/Documents/Hmar_Datasets/narrative")
DEFAULT_GRAMMAR_DATASET_DIR = Path("/home/joshua/Documents/Hmar_Datasets/grammar")

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

DROP TABLE IF EXISTS lexicon;
DROP TABLE IF EXISTS lexicon_fts;
DROP TABLE IF EXISTS verses;
DROP TABLE IF EXISTS verses_fts;
DROP TABLE IF EXISTS grammar_sections;
DROP TABLE IF EXISTS phrases;
DROP TABLE IF EXISTS prose_passages;
DROP TABLE IF EXISTS prose_fts;
DROP TABLE IF EXISTS grammar_reference;
DROP TABLE IF EXISTS grammar_reference_fts;
DROP TABLE IF EXISTS grammar_examples;
DROP TABLE IF EXISTS grammar_examples_fts;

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

CREATE TABLE prose_passages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    title TEXT NOT NULL,
    author TEXT,
    section TEXT NOT NULL,
    paragraph_idx INTEGER NOT NULL,
    text TEXT NOT NULL
);

CREATE INDEX idx_prose_doc ON prose_passages(doc_id, paragraph_idx);

CREATE VIRTUAL TABLE prose_fts USING fts5(
    text,
    source UNINDEXED,
    doc_id UNINDEXED,
    title UNINDEXED,
    section UNINDEXED,
    content='prose_passages',
    content_rowid='id'
);

CREATE TABLE grammar_reference (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    chapter TEXT NOT NULL,
    section TEXT NOT NULL,
    heading TEXT NOT NULL,
    text TEXT NOT NULL
);

CREATE VIRTUAL TABLE grammar_reference_fts USING fts5(
    heading,
    text,
    chapter UNINDEXED,
    section UNINDEXED,
    content='grammar_reference',
    content_rowid='id'
);

CREATE TABLE grammar_examples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    section TEXT NOT NULL,
    pair_type TEXT NOT NULL,
    hmar_ipa TEXT NOT NULL,
    hmar_orthography TEXT NOT NULL,
    english TEXT NOT NULL
);

CREATE VIRTUAL TABLE grammar_examples_fts USING fts5(
    hmar_orthography,
    english,
    hmar_ipa UNINDEXED,
    section UNINDEXED,
    content='grammar_examples',
    content_rowid='id'
);
"""


def load_prose_passages(prose_dir: Path = DEFAULT_PROSE_DIR) -> List[Tuple[str, str, str, str, str, int, str]]:
    """Parse digitized canonical Hmar narrative/essay Markdown files into indexed passages."""
    if not prose_dir.exists():
        return []

    rows: List[Tuple[str, str, str, str, str, int, str]] = []
    for md_path in sorted(prose_dir.glob("*_ruongtui_reader.md")):
        raw = md_path.read_text(encoding="utf-8")
        lines = raw.splitlines()
        title = md_path.stem.replace("_ruongtui_reader", "").replace("_", " ").title()
        author = ""
        body_start = 0

        for idx, ln in enumerate(lines):
            s = ln.strip()
            if s.startswith("# "):
                title = s[2:].strip()
            elif "Author:" in s:
                m = re.search(r"Author:\s*([^*\n]+)", s)
                if m:
                    author = m.group(1).strip()
            elif s == "---":
                body_start = idx + 1
                break

        doc_id = md_path.stem.replace("_ruongtui_reader", "")
        section = "Main Text"
        para_idx = 0
        for ln in lines[body_start:]:
            s = ln.strip()
            if not s or s == "---":
                continue
            if s.startswith("### "):
                section = re.sub(r"\*+", "", s[4:].strip()).strip()
                continue
            if s.startswith("|"):
                continue
            clean = s.lstrip("> ").strip()
            clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean)
            clean = re.sub(r"\*([^*]+)\*", r"\1", clean)
            if not clean:
                continue
            para_idx += 1
            rows.append(("Ruongtui Reader", doc_id, title, author, section, para_idx, clean))

    return rows


def load_grammar_dataset(grammar_dir: Path = DEFAULT_GRAMMAR_DATASET_DIR) -> Tuple[List[Tuple[str, str, str, str, str]], List[Tuple[str, str, str, str, str, str]]]:
    """Load extracted CIIL 1996 Hmar Grammar sections and bilingual/IPA examples."""
    sec_rows: List[Tuple[str, str, str, str, str]] = []
    ex_rows: List[Tuple[str, str, str, str, str, str]] = []
    sec_path = grammar_dir / "hmar_grammar_1996_sections.jsonl"
    ex_path = grammar_dir / "hmar_grammar_1996_parallel.jsonl"

    if sec_path.exists():
        for ln in sec_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            sec_rows.append((r.get("source", ""), r.get("chapter", ""), r.get("section", ""), r.get("heading", ""), r.get("text", "")))

    if ex_path.exists():
        for ln in ex_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            ex_rows.append((
                r.get("source", ""),
                r.get("section", ""),
                r.get("pair_type", ""),
                r.get("hmar_ipa", ""),
                r.get("hmar_orthography", ""),
                r.get("english", ""),
            ))

    return sec_rows, ex_rows


def build_database(
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    lexicon_path: Union[str, Path] = DEFAULT_LEXICON_PATH,
    bible_path: Union[str, Path] = DEFAULT_BIBLE_PATH,
    prose_dir: Union[str, Path] = DEFAULT_PROSE_DIR,
    grammar_dir: Union[str, Path] = DEFAULT_GRAMMAR_DATASET_DIR,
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

        # 5. Populate modern prose passages (Ruongtui Reader)
        prose_rows = load_prose_passages(Path(prose_dir))
        if prose_rows:
            conn.executemany(
                """
                INSERT INTO prose_passages (
                    source, doc_id, title, author, section, paragraph_idx, text
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                prose_rows,
            )
            conn.execute("INSERT INTO prose_fts(prose_fts) VALUES('rebuild')")

        # 6. Populate CIIL 1996 Hmar Grammar reference sections & parallel examples
        g_ref_rows, g_ex_rows = load_grammar_dataset(Path(grammar_dir))
        if g_ref_rows:
            conn.executemany(
                "INSERT INTO grammar_reference (source, chapter, section, heading, text) VALUES (?, ?, ?, ?, ?)",
                g_ref_rows,
            )
            conn.execute("INSERT INTO grammar_reference_fts(grammar_reference_fts) VALUES('rebuild')")
        if g_ex_rows:
            conn.executemany(
                "INSERT INTO grammar_examples (source, section, pair_type, hmar_ipa, hmar_orthography, english) VALUES (?, ?, ?, ?, ?, ?)",
                g_ex_rows,
            )
            conn.execute("INSERT INTO grammar_examples_fts(grammar_examples_fts) VALUES('rebuild')")

        conn.commit()
        return {
            "db_path": str(db_path),
            "lexicon_entries": lex_count,
            "verses": verse_count,
            "grammar_sections": len(g_rows),
            "phrases": len(p_rows),
            "prose_passages": len(prose_rows),
            "grammar_reference": len(g_ref_rows),
            "grammar_examples": len(g_ex_rows),
        }
    finally:
        conn.close()
