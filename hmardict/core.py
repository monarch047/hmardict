from __future__ import annotations

import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Union

from .db import DEFAULT_BIBLE_PATH, DEFAULT_DB_PATH, DEFAULT_LEXICON_PATH, build_database
from .grammar import (
    PhraseEntry,
    get_grammar_section,
    grammar_markdown,
    grammar_sections,
    phrases,
    search_phrases,
)


@dataclass(frozen=True)
class Entry:
    """A single dictionary entry from the unified Hmar-English lexicon."""

    word: str
    definition: str
    pos: Optional[str] = None
    pronunciation: Optional[str] = None
    dict_type: Optional[str] = None
    source: Optional[str] = None
    bible_freq: Optional[int] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Entry":
        return cls(
            word=data.get("word", ""),
            definition=data.get("definition", ""),
            pos=data.get("pos"),
            pronunciation=data.get("pronunciation"),
            dict_type=data.get("dict_type"),
            source=data.get("source"),
            bible_freq=data.get("bible_freq"),
        )

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Entry":
        return cls(
            word=row["word"],
            definition=row["definition"],
            pos=row["pos"],
            pronunciation=row["pronunciation"],
            dict_type=row["dict_type"],
            source=row["source"],
            bible_freq=row["bible_freq"],
        )


@dataclass(frozen=True)
class BibleVerse:
    """A verse from Pathien Lekhabu Inthieng (HMARCLBSI)."""

    book_code: str
    book_name: str
    chapter: int
    verse: str
    text: str

    @property
    def ref(self) -> str:
        return f"{self.book_code} {self.chapter}:{self.verse}"


class HmarDictionary:
    """Offline Hmar <-> English dictionary and Bible corpus interface (SQLite + JSON fallback)."""

    def __init__(
        self,
        db_path: Union[str, Path] = DEFAULT_DB_PATH,
        lexicon_path: Union[str, Path] = DEFAULT_LEXICON_PATH,
        bible_path: Union[str, Path] = DEFAULT_BIBLE_PATH,
        use_sqlite: bool = True,
    ) -> None:
        self.db_path = Path(db_path)
        self.lexicon_path = Path(lexicon_path)
        self.bible_path = Path(bible_path)
        self.use_sqlite = use_sqlite and self.db_path.exists()
        self._conn: Optional[sqlite3.Connection] = None
        self._lexicon: Optional[dict] = None
        self._bible: Optional[dict] = None
        self._book_index: Optional[Dict[str, dict]] = None

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _load_lexicon(self) -> dict:
        if self._lexicon is None:
            self._lexicon = json.loads(self.lexicon_path.read_text(encoding="utf-8"))
        return self._lexicon

    def _load_bible(self) -> dict:
        if self._bible is None:
            self._bible = json.loads(self.bible_path.read_text(encoding="utf-8"))
            self._book_index = {b["code"]: b for b in self._bible.get("books", [])}
        return self._bible

    def hmr_to_en(self, word: str) -> List[Entry]:
        """Look up a Hmar word and return English/Hmar definitions."""
        key = word.strip().lower()
        if self.use_sqlite:
            cur = self._get_conn().execute(
                "SELECT * FROM lexicon WHERE word_lang = 'hmr' AND word_lower = ?",
                (key,),
            )
            return [Entry.from_row(r) for r in cur.fetchall()]
        lex = self._load_lexicon()
        return [Entry.from_dict(r) for r in lex.get("hmr_to_en", {}).get(key, [])]

    def en_to_hmr(self, word: str) -> List[Entry]:
        """Look up an English word and return Hmar translations."""
        key = word.strip().lower()
        if self.use_sqlite:
            cur = self._get_conn().execute(
                "SELECT * FROM lexicon WHERE word_lang = 'en' AND word_lower = ?",
                (key,),
            )
            return [Entry.from_row(r) for r in cur.fetchall()]
        lex = self._load_lexicon()
        return [Entry.from_dict(r) for r in lex.get("en_to_hmr", {}).get(key, [])]

    def lookup(self, word: str) -> Dict[str, List[Entry]]:
        """Look up a word in both Hmar->English and English->Hmar."""
        return {
            "hmr_to_en": self.hmr_to_en(word),
            "en_to_hmr": self.en_to_hmr(word),
        }

    def search(
        self,
        query: str,
        lang: str = "both",
        limit: int = 20,
    ) -> Dict[str, List[str]]:
        """Find headwords containing `query` (prefix matches ranked first)."""
        q = query.strip().lower()
        results: Dict[str, List[str]] = {}

        if self.use_sqlite:
            conn = self._get_conn()
            for wlang in (("hmr", "en") if lang == "both" else (lang,)):
                cur = conn.execute(
                    """
                    SELECT DISTINCT word_lower
                    FROM lexicon
                    WHERE word_lang = ? AND word_lower LIKE ?
                    ORDER BY (word_lower LIKE ?) DESC, word_lower ASC
                    LIMIT ?
                    """,
                    (wlang, f"%{q}%", f"{q}%", limit),
                )
                results[wlang] = [r["word_lower"] for r in cur.fetchall()]
            return results

        lex = self._load_lexicon()

        def _match(bucket: dict) -> List[str]:
            prefixes = [k for k in bucket if k.startswith(q)]
            substrs = [k for k in bucket if q in k and not k.startswith(q)]
            return (sorted(prefixes) + sorted(substrs))[:limit]

        if lang in ("hmr", "both"):
            results["hmr"] = _match(lex.get("hmr_to_en", {}))
        if lang in ("en", "both"):
            results["en"] = _match(lex.get("en_to_hmr", {}))
        return results

    def search_definitions(
        self,
        query: str,
        lang: str = "both",
        limit: int = 20,
    ) -> List[Entry]:
        """Search inside definitions (uses SQLite FTS5 when available)."""
        q = query.strip()
        if self.use_sqlite:
            conn = self._get_conn()
            fts_q = '"' + q.replace('"', '""') + '"'
            if lang in ("hmr", "en"):
                cur = conn.execute(
                    """
                    SELECT l.*
                    FROM lexicon_fts f
                    JOIN lexicon l ON l.id = f.rowid
                    WHERE lexicon_fts MATCH ? AND l.word_lang = ?
                    LIMIT ?
                    """,
                    (fts_q, lang, limit),
                )
            else:
                cur = conn.execute(
                    """
                    SELECT l.*
                    FROM lexicon_fts f
                    JOIN lexicon l ON l.id = f.rowid
                    WHERE lexicon_fts MATCH ?
                    LIMIT ?
                    """,
                    (fts_q, limit),
                )
            return [Entry.from_row(r) for r in cur.fetchall()]

        q_low = q.lower()
        lex = self._load_lexicon()
        hits: List[Entry] = []
        buckets = []
        if lang in ("hmr", "both"):
            buckets.append(lex.get("hmr_to_en", {}))
        if lang in ("en", "both"):
            buckets.append(lex.get("en_to_hmr", {}))

        for bucket in buckets:
            for rows in bucket.values():
                for r in rows:
                    if q_low in (r.get("definition") or "").lower():
                        hits.append(Entry.from_dict(r))
                        if len(hits) >= limit:
                            return hits
        return hits

    def get_verse(
        self,
        book_code: str,
        chapter: int,
        verse: Optional[Union[int, str]] = None,
    ) -> Union[Optional[BibleVerse], List[BibleVerse]]:
        """Retrieve a specific verse or all verses in a chapter (e.g., 'JHN', 3, 16)."""
        code = book_code.upper()
        if self.use_sqlite:
            conn = self._get_conn()
            if verse is not None:
                row = conn.execute(
                    "SELECT * FROM verses WHERE book_code = ? AND chapter = ? AND verse = ?",
                    (code, int(chapter), str(verse)),
                ).fetchone()
                if not row:
                    return None
                return BibleVerse(
                    book_code=row["book_code"],
                    book_name=row["book_name"],
                    chapter=row["chapter"],
                    verse=row["verse"],
                    text=row["text"],
                )
            rows = conn.execute(
                "SELECT * FROM verses WHERE book_code = ? AND chapter = ? ORDER BY id ASC",
                (code, int(chapter)),
            ).fetchall()
            return [
                BibleVerse(
                    book_code=r["book_code"],
                    book_name=r["book_name"],
                    chapter=r["chapter"],
                    verse=r["verse"],
                    text=r["text"],
                )
                for r in rows
            ]

        self._load_bible()
        book = (self._book_index or {}).get(code)
        if not book:
            return None if verse is not None else []

        for ch in book.get("chapters", []):
            if ch.get("chapter") == int(chapter):
                verses_map = ch.get("verses", {})
                if verse is not None:
                    v_str = str(verse)
                    if v_str not in verses_map:
                        return None
                    return BibleVerse(
                        book_code=book["code"],
                        book_name=book["name"],
                        chapter=ch["chapter"],
                        verse=v_str,
                        text=verses_map[v_str],
                    )
                return [
                    BibleVerse(
                        book_code=book["code"],
                        book_name=book["name"],
                        chapter=ch["chapter"],
                        verse=vk,
                        text=vt,
                    )
                    for vk, vt in verses_map.items()
                ]
        return None if verse is not None else []

    def search_bible(self, query: str, limit: int = 20) -> List[BibleVerse]:
        """Search Pathien Lekhabu Inthieng for verses containing `query` (FTS5 when SQLite is active)."""
        q = query.strip()
        if self.use_sqlite:
            fts_q = '"' + q.replace('"', '""') + '"'
            cur = self._get_conn().execute(
                """
                SELECT v.*
                FROM verses_fts f
                JOIN verses v ON v.id = f.rowid
                WHERE verses_fts MATCH ?
                LIMIT ?
                """,
                (fts_q, limit),
            )
            return [
                BibleVerse(
                    book_code=r["book_code"],
                    book_name=r["book_name"],
                    chapter=r["chapter"],
                    verse=r["verse"],
                    text=r["text"],
                )
                for r in cur.fetchall()
            ]

        q_low = q.lower()
        bible = self._load_bible()
        hits: List[BibleVerse] = []
        for book in bible.get("books", []):
            for ch in book.get("chapters", []):
                for vk, vt in ch.get("verses", {}).items():
                    if q_low in vt.lower():
                        hits.append(
                            BibleVerse(
                                book_code=book["code"],
                                book_name=book["name"],
                                chapter=ch["chapter"],
                                verse=vk,
                                text=vt,
                            )
                        )
                        if len(hits) >= limit:
                            return hits
        return hits

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None


_DEFAULT_INSTANCE: Optional[HmarDictionary] = None


def get_default_dict() -> HmarDictionary:
    global _DEFAULT_INSTANCE
    if _DEFAULT_INSTANCE is None:
        _DEFAULT_INSTANCE = HmarDictionary()
    return _DEFAULT_INSTANCE


def hmr_to_en(word: str) -> List[Entry]:
    return get_default_dict().hmr_to_en(word)


def en_to_hmr(word: str) -> List[Entry]:
    return get_default_dict().en_to_hmr(word)


def lookup(word: str) -> Dict[str, List[Entry]]:
    return get_default_dict().lookup(word)


def search(query: str, lang: str = "both", limit: int = 20) -> Dict[str, List[str]]:
    return get_default_dict().search(query, lang=lang, limit=limit)


def search_definitions(query: str, lang: str = "both", limit: int = 20) -> List[Entry]:
    return get_default_dict().search_definitions(query, lang=lang, limit=limit)


def get_verse(
    book_code: str,
    chapter: int,
    verse: Optional[Union[int, str]] = None,
) -> Union[Optional[BibleVerse], List[BibleVerse]]:
    return get_default_dict().get_verse(book_code, chapter, verse)


def search_bible(query: str, limit: int = 20) -> List[BibleVerse]:
    return get_default_dict().search_bible(query, limit=limit)


def translate_word(word: str, direction: str = "auto") -> Dict[str, List[Entry]]:
    """Translate a single word ('en', 'hmr', or 'auto' for both directions)."""
    d = get_default_dict()
    if direction == "hmr":
        return {"hmr_to_en": d.hmr_to_en(word)}
    if direction == "en":
        return {"en_to_hmr": d.en_to_hmr(word)}
    return d.lookup(word)


def translate_text(text: str, direction: str = "en-to-hmr") -> dict:
    """Look up matching curated phrases and word-by-word translations for `text`."""
    d = get_default_dict()
    tokens = re.findall(r"[A-Za-zṭṬâêîôûÂÊÎÔÛ']+", text)
    word_translations = []
    for tok in tokens:
        key = tok.lower()
        entries = d.en_to_hmr(key) if direction == "en-to-hmr" else d.hmr_to_en(key)
        word_translations.append(
            {
                "token": tok,
                "entries": [
                    {
                        "word": e.word,
                        "definition": e.definition,
                        "pos": e.pos,
                        "pronunciation": e.pronunciation,
                        "source": e.source,
                    }
                    for e in entries
                ],
            }
        )
    return {
        "input": text,
        "direction": direction,
        "phrase_matches": search_phrases(text, limit=5),
        "word_translations": word_translations,
    }


def main_cli() -> None:
    if len(sys.argv) < 2:
        print("Usage: hmardict <word> | hmardict build-db")
        sys.exit(1)
    if sys.argv[1] == "build-db":
        stats = build_database()
        print("Built SQLite database:", json.dumps(stats, indent=2))
        return
    query = " ".join(sys.argv[1:]).strip()
    res = lookup(query)
    if not res["hmr_to_en"] and not res["en_to_hmr"]:
        partial = search(query, limit=10)
        print(f"No exact match for '{query}'.")
        if partial.get("hmr"):
            print("  Hmar matches:", ", ".join(partial["hmr"]))
        if partial.get("en"):
            print("  English matches:", ", ".join(partial["en"]))
        return
    if res["hmr_to_en"]:
        print(f"=== Hmar -> English ({query}) ===")
        for e in res["hmr_to_en"]:
            ipa = f" {e.pronunciation}" if e.pronunciation else ""
            pos = f" ({e.pos})" if e.pos else ""
            print(f"- {e.word}{ipa}{pos}: {e.definition} [{e.source}; Bible freq: {e.bible_freq or 0}]")
    if res["en_to_hmr"]:
        print(f"=== English -> Hmar ({query}) ===")
        for e in res["en_to_hmr"]:
            pos = f" ({e.pos})" if e.pos else ""
            print(f"- {e.word}{pos}: {e.definition} [{e.source}]")
