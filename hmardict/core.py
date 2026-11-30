from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Union

from .grammar import (
    PhraseEntry,
    get_grammar_section,
    grammar_markdown,
    grammar_sections,
    phrases,
    search_phrases,
)

DEFAULT_LEXICON_PATH = Path("/home/joshua/Documents/Hmar_Unified_Lexicon.json")
DEFAULT_BIBLE_PATH = Path("/home/joshua/Documents/Pathien_Lekhabu_Inthieng_HMARCLBSI.json")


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
    """Offline Hmar <-> English dictionary and Bible corpus interface."""

    def __init__(
        self,
        lexicon_path: Union[str, Path] = DEFAULT_LEXICON_PATH,
        bible_path: Union[str, Path] = DEFAULT_BIBLE_PATH,
    ) -> None:
        self.lexicon_path = Path(lexicon_path)
        self.bible_path = Path(bible_path)
        self._lexicon: Optional[dict] = None
        self._bible: Optional[dict] = None
        self._book_index: Optional[Dict[str, dict]] = None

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
        lex = self._load_lexicon()
        rows = lex.get("hmr_to_en", {}).get(word.strip().lower(), [])
        return [Entry.from_dict(r) for r in rows]

    def en_to_hmr(self, word: str) -> List[Entry]:
        """Look up an English word and return Hmar translations."""
        lex = self._load_lexicon()
        rows = lex.get("en_to_hmr", {}).get(word.strip().lower(), [])
        return [Entry.from_dict(r) for r in rows]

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
        lex = self._load_lexicon()
        results: Dict[str, List[str]] = {}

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
        """Search inside definitions across Hmar and/or English entries."""
        q = query.strip().lower()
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
                    if q in (r.get("definition") or "").lower():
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
        self._load_bible()
        book = (self._book_index or {}).get(book_code.upper())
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
        """Search Pathien Lekhabu Inthieng for verses containing `query`."""
        q = query.strip().lower()
        bible = self._load_bible()
        hits: List[BibleVerse] = []
        for book in bible.get("books", []):
            for ch in book.get("chapters", []):
                for vk, vt in ch.get("verses", {}).items():
                    if q in vt.lower():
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
    """Look up matching curated phrases and word-by-word translations for `text`.

    Returns a structured dict with `phrase_matches` and per-token `word_translations`.
    """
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
        print("Usage: hmardict <word>")
        sys.exit(1)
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
