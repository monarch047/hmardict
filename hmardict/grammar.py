from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

BUNDLED_GRAMMAR_PATH = Path(__file__).resolve().parent / "data" / "Hmar_Grammar_and_Phrase_Dictionary.md"
DOCS_GRAMMAR_PATH = Path("/home/joshua/Documents/Hmar_Grammar_and_Phrase_Dictionary.md")


@dataclass(frozen=True)
class PhraseEntry:
    english: str
    hmar: str
    ipa: Optional[str] = None
    reference: Optional[str] = None
    category: Optional[str] = None


def _resolve_grammar_path() -> Path:
    if DOCS_GRAMMAR_PATH.exists():
        return DOCS_GRAMMAR_PATH
    return BUNDLED_GRAMMAR_PATH


def grammar_markdown() -> str:
    """Return the full English-Hmar Grammar & Phrase Dictionary Markdown."""
    return _resolve_grammar_path().read_text(encoding="utf-8")


def grammar_sections() -> Dict[str, str]:
    """Return a dict mapping each `## Section` heading to its Markdown content."""
    text = grammar_markdown()
    parts = re.split(r"(?m)^## ", text)
    sections: Dict[str, str] = {}
    for part in parts[1:]:
        lines = part.splitlines()
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        sections[title] = body
    return sections


def get_grammar_section(query: str) -> Optional[str]:
    """Find the first grammar section whose title matches `query` (case-insensitive)."""
    q = query.strip().lower()
    for title, body in grammar_sections().items():
        if q in title.lower():
            return f"## {title}\n\n{body}"
    return None


def phrases() -> List[PhraseEntry]:
    """Parse all vocabulary & parallel phrase tables from Section 8 of the grammar guide."""
    text = grammar_markdown()
    entries: List[PhraseEntry] = []
    current_cat: Optional[str] = None
    in_sec8 = False

    for ln in text.splitlines():
        if ln.startswith("## 8."):
            in_sec8 = True
            continue
        if in_sec8 and ln.startswith("## ") and not ln.startswith("## 8."):
            break
        if not in_sec8:
            continue
        if ln.startswith("### "):
            current_cat = ln[4:].strip()
            continue
        if ln.startswith("|") and not ln.startswith("|---") and not ln.startswith("| English"):
            cols = [c.strip() for c in ln.strip("|").split("|")]
            if len(cols) == 4:
                eng, hmar, ipa, ref = cols
                entries.append(
                    PhraseEntry(
                        english=eng,
                        hmar=hmar.replace("**", ""),
                        ipa=None if ipa == "—" else ipa,
                        reference=None if ref == "—" else ref,
                        category=current_cat,
                    )
                )
            elif len(cols) == 3:
                eng, hmar, ref = cols
                entries.append(
                    PhraseEntry(
                        english=eng,
                        hmar=hmar.replace("**", ""),
                        ipa=None,
                        reference=None if ref == "—" else ref,
                        category=current_cat,
                    )
                )
    return entries


def search_phrases(query: str, limit: int = 20) -> List[PhraseEntry]:
    """Search curated phrases and core vocabulary by English or Hmar text."""
    q = query.strip().lower()
    hits = [
        p
        for p in phrases()
        if q in p.english.lower() or q in p.hmar.lower()
    ]
    return hits[:limit]
