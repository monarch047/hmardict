from __future__ import annotations

import json
import re
import sqlite3
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union

from .db import (
    DEFAULT_BIBLE_PATH,
    DEFAULT_DB_PATH,
    DEFAULT_LEXICON_PATH,
    DEFAULT_PROSE_DIR,
    build_database,
    load_prose_passages,
)
from .grammar import (
    PhraseEntry,
    get_grammar_section,
    grammar_markdown,
    grammar_sections,
    phrases,
    search_phrases,
)
from .lint import VALID_REGISTERS, lint_file, lint_hmar_text, lint_jsonl_file
from .rag import agent_rag as _agent_rag, verify_draft
from .sentence import (
    BibleReference,
    ProseReference,
    find_bible_references,
    find_prose_references,
    tokenize as _tokenize_sentence,
    translate_sentence as _translate_sentence,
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


@dataclass(frozen=True)
class ProsePassage:
    """A modern canonical Hmar prose passage from Ruongtui Reader."""

    source: str
    doc_id: str
    title: str
    author: str
    section: str
    paragraph_idx: int
    text: str

    @property
    def ref(self) -> str:
        return f"{self.doc_id}:{self.paragraph_idx}"

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ProsePassage":
        return cls(
            source=row["source"],
            doc_id=row["doc_id"],
            title=row["title"],
            author=row["author"] or "",
            section=row["section"],
            paragraph_idx=int(row["paragraph_idx"]),
            text=row["text"],
        )


@dataclass(frozen=True)
class GrammarReference:
    """A CIIL 1996 Hmar Grammar descriptive reference section."""

    source: str
    chapter: str
    section: str
    heading: str
    text: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "GrammarReference":
        return cls(
            source=row["source"],
            chapter=row["chapter"],
            section=row["section"],
            heading=row["heading"],
            text=row["text"],
        )


@dataclass(frozen=True)
class GrammarExample:
    """An aligned IPA + Hmar orthography + English example from CIIL 1996 Hmar Grammar."""

    source: str
    section: str
    pair_type: str
    hmar_ipa: str
    hmar_orthography: str
    english: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "GrammarExample":
        return cls(
            source=row["source"],
            section=row["section"],
            pair_type=row["pair_type"],
            hmar_ipa=row["hmar_ipa"],
            hmar_orthography=row["hmar_orthography"],
            english=row["english"],
        )


def _safe_fts_or_query(raw: str) -> str:
    """Convert raw query or 'A OR B' terms into safe FTS5 prefix expressions."""
    tokens = _tokenize_sentence(raw.replace(" OR ", " "))
    cleaned = [t for t in tokens if len(t) >= 2]
    if not cleaned:
        return ""
    return " OR ".join(f'"{t}"*' for t in cleaned[:10])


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
        self.prose_dir = Path(DEFAULT_PROSE_DIR)
        self.use_sqlite = use_sqlite and self.db_path.exists()
        self._conn: Optional[sqlite3.Connection] = None
        self._lexicon: Optional[dict] = None
        self._bible: Optional[dict] = None
        self._book_index: Optional[Dict[str, dict]] = None
        self._prose: Optional[List[ProsePassage]] = None

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _has_table(self, name: str) -> bool:
        if not self.use_sqlite:
            return False
        row = self._get_conn().execute(
            "SELECT 1 FROM sqlite_master WHERE name = ? LIMIT 1",
            (name,),
        ).fetchone()
        return row is not None

    def _load_prose(self) -> List[ProsePassage]:
        if self._prose is None:
            self._prose = [
                ProsePassage(
                    source=src,
                    doc_id=doc_id,
                    title=title,
                    author=author,
                    section=section,
                    paragraph_idx=p_idx,
                    text=text,
                )
                for src, doc_id, title, author, section, p_idx, text in load_prose_passages(self.prose_dir)
            ]
        return self._prose

    def _load_lexicon(self) -> dict:
        if self._lexicon is None:
            self._lexicon = json.loads(self.lexicon_path.read_text(encoding="utf-8"))
        return self._lexicon

    def _load_bible(self) -> dict:
        if self._bible is None:
            path = self.bible_path
            if not path.exists():
                path = Path(__file__).resolve().parent / "data" / "hmar_reference_extract.json"
            self._bible = json.loads(path.read_text(encoding="utf-8"))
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
        """Search Pathien Lekhabu Inthieng for verses matching `query` (exact phrase, then multi-term)."""
        q = query.strip()
        if not q:
            return []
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
            hits = [
                BibleVerse(
                    book_code=r["book_code"],
                    book_name=r["book_name"],
                    chapter=r["chapter"],
                    verse=r["verse"],
                    text=r["text"],
                )
                for r in cur.fetchall()
            ]
            if hits:
                return hits
            tokens = _tokenize_sentence(q)
            if len(tokens) > 1:
                return [r.verse for r in find_bible_references(self, [(t, [t]) for t in tokens], limit=limit)]
            return []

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
        for ex in bible.get("excerpts", []):
            if q_low in ex.get("text", "").lower():
                hits.append(
                    BibleVerse(
                        book_code=ex["book_code"],
                        book_name=ex["book_name"],
                        chapter=int(ex["chapter"]),
                        verse=str(ex["verse"]),
                        text=ex["text"],
                    )
                )
                if len(hits) >= limit:
                    return hits
        if not hits:
            tokens = _tokenize_sentence(q)
            if len(tokens) > 1:
                return [r.verse for r in find_bible_references(self, [(t, [t]) for t in tokens], limit=limit)]
        return hits

    def search_bible_terms(
        self,
        terms: Sequence[str],
        limit: int = 10,
    ) -> List[BibleReference]:
        """Search the Hmar Bible for verses matching a list of Hmar terms."""
        groups = [(t, [t]) for t in terms if t.strip()]
        return find_bible_references(self, groups, limit=limit)

    def search_prose(self, query: str, limit: int = 10) -> List[ProsePassage]:
        """Search modern canonical Hmar prose passages (Ruongtui Reader)."""
        q = query.strip()
        if not q:
            return []
        if self.use_sqlite and self._has_table("prose_fts"):
            fts_q = '"' + q.replace('"', '""') + '"'
            cur = self._get_conn().execute(
                """
                SELECT p.*
                FROM prose_fts f
                JOIN prose_passages p ON p.id = f.rowid
                WHERE prose_fts MATCH ?
                LIMIT ?
                """,
                (fts_q, limit),
            )
            hits = [ProsePassage.from_row(r) for r in cur.fetchall()]
            if hits:
                return hits
            tokens = _tokenize_sentence(q)
            if len(tokens) > 1:
                return [r.passage for r in find_prose_references(self, [(t, [t]) for t in tokens], limit=limit)]
            return []

        q_low = q.lower()
        hits = [p for p in self._load_prose() if q_low in p.text.lower()][:limit]
        if not hits:
            tokens = _tokenize_sentence(q)
            if len(tokens) > 1:
                return [r.passage for r in find_prose_references(self, [(t, [t]) for t in tokens], limit=limit)]
        return hits

    def search_prose_terms(
        self,
        terms: Sequence[str],
        limit: int = 10,
    ) -> List[ProseReference]:
        """Search modern canonical Hmar prose for passages matching Hmar terms."""
        groups = [(t, [t]) for t in terms if t.strip()]
        return find_prose_references(self, groups, limit=limit)

    def search_grammar_reference(self, query: str, limit: int = 5) -> List[GrammarReference]:
        """Search CIIL 1996 Hmar Grammar reference sections via FTS5."""
        if not self.use_sqlite or not self._has_table("grammar_reference_fts"):
            return []
        fts_q = _safe_fts_or_query(query)
        if not fts_q:
            return []
        cur = self._get_conn().execute(
            """
            SELECT g.*
            FROM grammar_reference_fts f
            JOIN grammar_reference g ON g.id = f.rowid
            WHERE grammar_reference_fts MATCH ?
            LIMIT ?
            """,
            (fts_q, limit),
        )
        return [GrammarReference.from_row(r) for r in cur.fetchall()]

    def search_grammar_examples(self, query: str, limit: int = 8) -> List[GrammarExample]:
        """Search CIIL 1996 aligned IPA/Hmar/English grammar examples via FTS5."""
        if not self.use_sqlite or not self._has_table("grammar_examples_fts"):
            return []
        fts_q = _safe_fts_or_query(query)
        if not fts_q:
            return []
        cur = self._get_conn().execute(
            """
            SELECT g.*
            FROM grammar_examples_fts f
            JOIN grammar_examples g ON g.id = f.rowid
            WHERE grammar_examples_fts MATCH ?
            LIMIT ?
            """,
            (fts_q, limit),
        )
        return [GrammarExample.from_row(r) for r in cur.fetchall()]

    def agent_rag(
        self,
        query: str,
        direction: str = "auto",
        register: str = "formal",
        bible_limit: int = 4,
        prose_limit: int = 4,
        phrase_limit: int = 4,
        grammar_ref_limit: int = 3,
        grammar_ex_limit: int = 5,
    ) -> dict:
        """Assemble full 6-layer Hmar RAG grounding + register/morphology guardrails for AI agents."""
        return _agent_rag(
            self,
            query=query,
            direction=direction,
            register=register,
            bible_limit=bible_limit,
            prose_limit=prose_limit,
            phrase_limit=phrase_limit,
            grammar_ref_limit=grammar_ref_limit,
            grammar_ex_limit=grammar_ex_limit,
        )

    def translate_sentence(
        self,
        text: str,
        direction: str = "auto",
        bible_limit: int = 5,
        phrase_limit: int = 5,
        prose_limit: int = 4,
    ) -> dict:
        """Analyze and translate a full sentence using the Hmar Bible, modern prose, lexicon, and grammar."""
        return _translate_sentence(
            self,
            text,
            direction=direction,
            bible_limit=bible_limit,
            phrase_limit=phrase_limit,
            prose_limit=prose_limit,
        )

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


def search_bible_terms(terms: Sequence[str], limit: int = 10) -> List[BibleReference]:
    return get_default_dict().search_bible_terms(terms, limit=limit)


def search_prose(query: str, limit: int = 10) -> List[ProsePassage]:
    return get_default_dict().search_prose(query, limit=limit)


def search_prose_terms(terms: Sequence[str], limit: int = 10) -> List[ProseReference]:
    return get_default_dict().search_prose_terms(terms, limit=limit)


def search_grammar_reference(query: str, limit: int = 5) -> List[GrammarReference]:
    return get_default_dict().search_grammar_reference(query, limit=limit)


def search_grammar_examples(query: str, limit: int = 8) -> List[GrammarExample]:
    return get_default_dict().search_grammar_examples(query, limit=limit)


def agent_rag(
    query: str,
    direction: str = "auto",
    register: str = "formal",
    bible_limit: int = 4,
    prose_limit: int = 4,
    phrase_limit: int = 4,
    grammar_ref_limit: int = 3,
    grammar_ex_limit: int = 5,
) -> dict:
    """Assemble full 6-layer Hmar RAG grounding + register/morphology guardrails for AI agents."""
    return get_default_dict().agent_rag(
        query=query,
        direction=direction,
        register=register,
        bible_limit=bible_limit,
        prose_limit=prose_limit,
        phrase_limit=phrase_limit,
        grammar_ref_limit=grammar_ref_limit,
        grammar_ex_limit=grammar_ex_limit,
    )


def translate_word(word: str, direction: str = "auto") -> Dict[str, List[Entry]]:
    """Translate a single word ('en', 'hmr', or 'auto' for both directions)."""
    d = get_default_dict()
    if direction == "hmr":
        return {"hmr_to_en": d.hmr_to_en(word)}
    if direction == "en":
        return {"en_to_hmr": d.en_to_hmr(word)}
    return d.lookup(word)


def translate_sentence(
    text: str,
    direction: str = "auto",
    bible_limit: int = 5,
    phrase_limit: int = 5,
    prose_limit: int = 4,
) -> dict:
    """Analyze a full sentence with Bible/modern-prose references, phrase matches, word glosses, and grammar hints."""
    return get_default_dict().translate_sentence(
        text,
        direction=direction,
        bible_limit=bible_limit,
        phrase_limit=phrase_limit,
        prose_limit=prose_limit,
    )


def translate_text(
    text: str,
    direction: str = "en-to-hmr",
    bible_limit: int = 5,
) -> dict:
    """Translate `text` with phrase matches, word-by-word translations, and Bible references."""
    return translate_sentence(text, direction=direction, bible_limit=bible_limit)


def _json_ready(payload: dict) -> dict:
    out = dict(payload)
    out["phrase_matches"] = [asdict(p) for p in payload.get("phrase_matches", [])]
    return out


def _print_sentence_result(res: dict) -> None:
    print(f"=== Sentence Analysis ({res['direction']}) ===")
    print(f"Input: {res['input']}")
    if res["bible_references"]:
        print("\n-- Hmar Bible References (Pathien Lekhabu Inthieng) --")
        for ref in res["bible_references"]:
            matched = ", ".join(ref["matched_terms"])
            print(f"  [{ref['ref']}] {ref['text']}")
            if matched:
                print(f"    matched: {matched}")
    if res.get("prose_references"):
        print("\n-- Modern Hmar Prose References (Ruongtui Reader) --")
        for ref in res["prose_references"]:
            matched = ", ".join(ref["matched_terms"])
            snippet = ref["text"] if len(ref["text"]) <= 220 else ref["text"][:217] + "..."
            print(f"  [{ref['title']} | {ref['ref']}] {snippet}")
            if matched:
                print(f"    matched: {matched}")
    if res["phrase_matches"]:
        print("\n-- Curated Phrases --")
        for p in res["phrase_matches"]:
            ref = f" ({p.reference})" if p.reference else ""
            print(f"  - {p.english} -> {p.hmar}{ref}")
    print("\n-- Word-by-Word Lexicon --")
    for item in res["word_translations"]:
        tok = item["token"]
        note = f" [{item['affix_note']}]" if item.get("affix_note") else ""
        if not item["entries"]:
            print(f"  - {tok}{note}: (no direct lexicon entry)")
            continue
        top = item["entries"][0]
        ipa = f" {top['pronunciation']}" if top.get("pronunciation") else ""
        print(f"  - {tok}{note} -> {top['definition']}{ipa}")
    if res.get("grammar_hints"):
        print("\n-- Relevant Grammar Sections --")
        for g in res["grammar_hints"]:
            print(f"  * {g['section']}")


def main_cli() -> None:
    args = sys.argv[1:]
    if not args:
        print(
            "Usage:\n"
            "  hmardict <word>\n"
            "  hmardict translate [--en|--hmr|--json] <sentence...>\n"
            "  hmardict bible <query...>\n"
            "  hmardict prose <query...>\n"
            "  hmardict grammar [section]\n"
            "  hmardict lint [--register auto|formal|narrative|poetry|casual] [--strict] [--json] <file-or-text>\n"
            "  hmardict rag [--en|--hmr|--register ...|--json] <query...>\n"
            "  hmardict verify [--register ...|--json] <file-or-text>\n"
            "  hmardict mcp\n"
            "  hmardict build-db"
        )
        sys.exit(1)

    cmd = args[0]
    if cmd == "mcp":
        from .mcp_server import main as mcp_main

        mcp_main()
        return

    if cmd == "rag":
        direction = "auto"
        register = "formal"
        as_json = False
        rest: List[str] = []
        i = 1
        while i < len(args):
            a = args[i]
            if a == "--en":
                direction = "en-to-hmr"
            elif a == "--hmr":
                direction = "hmr-to-en"
            elif a == "--json":
                as_json = True
            elif a == "--register" and i + 1 < len(args):
                register = args[i + 1]
                i += 1
            elif a.startswith("--register="):
                register = a.split("=", 1)[1]
            else:
                rest.append(a)
            i += 1
        query = " ".join(rest).strip()
        if not query:
            print("Usage: hmardict rag [--en|--hmr|--register ...|--json] <query...>")
            sys.exit(1)
        res = agent_rag(query, direction=direction, register=register)
        if as_json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res["prompt_context"])
        return

    if cmd == "verify":
        as_json = False
        register = "formal"
        rest: List[str] = []
        i = 1
        while i < len(args):
            a = args[i]
            if a == "--json":
                as_json = True
            elif a == "--register" and i + 1 < len(args):
                register = args[i + 1]
                i += 1
            elif a.startswith("--register="):
                register = a.split("=", 1)[1]
            else:
                rest.append(a)
            i += 1
        target = " ".join(rest).strip()
        if not target:
            print("Usage: hmardict verify [--register ...|--json] <file-or-text>")
            sys.exit(1)
        p = Path(target)
        res = verify_draft(target, register=register, is_file=p.exists() and p.is_file())
        if as_json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            status = "PASSED" if res["passed"] else "FAILED"
            st = res["stats"]
            print(f"[{status}] register={res['register']} | {st['total_words']} words | {st['warnings']} warnings | {st['infos']} infos")
            for fix in res["actionable_fixes"]:
                sug = f" -> '{fix['suggestion']}'" if fix.get("suggestion") else ""
                print(f"  - L{fix['line']} ({fix['code']}) {fix['token']}{sug}: {fix['message']}")
        if not res["passed"]:
            sys.exit(2)
        return

    if cmd == "build-db":
        stats = build_database()
        print("Built SQLite database:", json.dumps(stats, indent=2))
        return

    if cmd in ("translate", "sentence"):
        direction = "auto"
        as_json = False
        rest: List[str] = []
        for a in args[1:]:
            if a == "--en":
                direction = "en-to-hmr"
            elif a == "--hmr":
                direction = "hmr-to-en"
            elif a == "--json":
                as_json = True
            else:
                rest.append(a)
        text = " ".join(rest).strip()
        if not text:
            print("Usage: hmardict translate [--en|--hmr|--json] <sentence...>")
            sys.exit(1)
        res = translate_sentence(text, direction=direction)
        if as_json:
            print(json.dumps(_json_ready(res), ensure_ascii=False, indent=2))
        else:
            _print_sentence_result(res)
        return

    if cmd == "bible":
        query = " ".join(args[1:]).strip()
        if not query:
            print("Usage: hmardict bible <query...>")
            sys.exit(1)
        hits = search_bible(query, limit=10)
        if not hits:
            print(f"No Bible verses found for '{query}'.")
            return
        for v in hits:
            print(f"[{v.ref}] {v.text}")
        return

    if cmd == "prose":
        query = " ".join(args[1:]).strip()
        if not query:
            print("Usage: hmardict prose <query...>")
            sys.exit(1)
        hits = search_prose(query, limit=8)
        if not hits:
            print(f"No modern prose passages found for '{query}'.")
            return
        for p in hits:
            print(f"[{p.title} | {p.ref}] {p.text}")
        return

    if cmd == "lint":
        as_json = False
        strict = False
        register = "auto"
        rest: List[str] = []
        i = 1
        while i < len(args):
            a = args[i]
            if a == "--json":
                as_json = True
            elif a == "--strict":
                strict = True
            elif a == "--register" and i + 1 < len(args):
                register = args[i + 1]
                i += 1
            elif a.startswith("--register="):
                register = a.split("=", 1)[1]
            else:
                rest.append(a)
            i += 1
        target = " ".join(rest).strip()
        if not target:
            print("Usage: hmardict lint [--register auto|formal|narrative|poetry|casual] [--strict] [--json] <file-or-text>")
            sys.exit(1)
        p = Path(target)
        res = (
            lint_file(p, register=register)
            if p.exists() and p.is_file()
            else lint_hmar_text(target, register=register)
        )
        if as_json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            st = res["stats"]
            rec_str = f"{st['records']} records | " if "records" in st else ""
            print(
                f"Hmar Lint ({res.get('register', register)}): {rec_str}{st['total_words']} words | "
                f"{st['diacritic_pct']}% diacritic words | "
                f"{st['warnings']} warnings | {st['infos']} info notes"
            )
            for iss in res["issues"]:
                print(f"  [{iss['severity'].upper()}] L{iss['line']} ({iss['code']}) {iss['token']}: {iss['message']}")
        if strict and res["stats"]["warnings"] > 0:
            sys.exit(2)
        return

    if cmd == "grammar":
        query = " ".join(args[1:]).strip()
        if not query:
            for title in grammar_sections():
                print(f"- {title}")
            return
        sec = get_grammar_section(query)
        print(sec if sec else f"No grammar section matching '{query}'.")
        return

    query = " ".join(args).strip()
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


if __name__ == "__main__":
    main_cli()
