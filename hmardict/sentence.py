from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple

from .grammar import PhraseEntry, grammar_sections, phrases

if TYPE_CHECKING:
    from .core import BibleVerse, Entry, HmarDictionary, ProsePassage

GLOSSARY_OVERRIDES_PATH = Path(__file__).resolve().parent / "data" / "glossary_overrides.json"


def load_glossary_overrides(path: Path = GLOSSARY_OVERRIDES_PATH) -> Dict[str, dict]:
    """Load verified/preferred English->Hmar overrides from JSON."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

HMAR_DIACRITICS = set("ṭṬâêîôûÂÊÎÔÛ")

EN_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
        "by", "can", "could", "did", "do", "does", "for", "from", "had",
        "has", "have", "he", "her", "here", "him", "his", "how", "i", "if",
        "in", "into", "is", "it", "its", "may", "me", "might", "my", "no",
        "not", "of", "on", "or", "our", "shall", "she", "should", "so",
        "some", "than", "that", "the", "their", "them", "then", "there",
        "these", "they", "this", "those", "to", "us", "was", "we", "were",
        "what", "when", "where", "which", "who", "whom", "why", "will",
        "with", "would", "you", "your",
    }
)

HMR_STOP_WORDS = frozenset(
    {
        "a", "ah", "an", "chu", "chun", "ei", "hi", "hin", "i", "in",
        "ka", "kan", "le", "mi", "na", "nih", "ta", "tah",
    }
)

EN_IRREGULAR_LEMMAS: Dict[str, str] = {
    "am": "be", "are": "be", "is": "be", "was": "be", "were": "be",
    "been": "be", "being": "be",
    "has": "have", "had": "have", "having": "have",
    "does": "do", "did": "do", "done": "do", "doing": "do",
    "goes": "go", "went": "go", "gone": "go",
    "comes": "come", "came": "come",
    "gives": "give", "gave": "give", "given": "give",
    "forgive": "forgive", "forgave": "forgive", "forgiven": "forgive",
    "loves": "love", "loved": "love", "loving": "love",
    "sees": "see", "saw": "see", "seen": "see",
    "knows": "know", "knew": "know", "known": "know",
    "makes": "make", "made": "make", "making": "make",
    "says": "say", "said": "say",
    "speaks": "speak", "spoke": "speak", "spoken": "speak",
    "tells": "tell", "told": "tell",
    "finds": "find", "found": "find",
    "leads": "lead", "led": "lead",
    "prays": "pray", "prayed": "pray",
    "trusts": "trust", "trusted": "trust",
    "believes": "believe", "believed": "believe",
    "lives": "live", "lived": "live", "living": "live",
    "dies": "die", "died": "die", "dying": "die",
    "strengthens": "strengthen", "strengthened": "strengthen",
    "children": "child", "men": "man", "women": "woman", "people": "people",
}

HMR_SUFFIX_NOTES: Tuple[Tuple[str, str], ...] = (
    ("tuhai", "agent plural (-tu + -hai)"),
    ("hai", "plural (-hai)"),
    ("in", "ergative/instrumental (-in)"),
    ("ah", "locative (-ah)"),
    ("na", "nominalizer (-na)"),
    ("tu", "agentive (-tu)"),
    ("tak", "superlative/emphatic (-tak)"),
    ("a", "locative/clause particle (-a)"),
    ("n", "ergative/contracted (-n)"),
)

# CIIL Hmar Grammar (1996, Sec. 3.3.6 & 3.3.10) oblique & -k -> -ng future stems
HMR_OBLIQUE_STEMS: Dict[str, Tuple[str, str]] = {
    "hrie": ("hriet", "oblique stem of 'hriet' (CIIL Sec. 3.3.10)"),
    "hrien": ("hriet", "oblique future stem of 'hriet' (CIIL Sec. 3.3.10)"),
    "hré": ("hriet", "imperative oblique stem of 'hriet' (CIIL Sec. 3.3.10)"),
    "hre": ("hriet", "oblique stem of 'hriet' (CIIL Sec. 3.3.10)"),
    "vuo": ("vuok", "oblique stem of 'vuok' (CIIL Sec. 3.3.10)"),
    "vuon": ("vuok", "oblique future stem of 'vuok' (CIIL Sec. 3.3.10)"),
    "vaw": ("vuok", "imperative oblique stem of 'vuok' (CIIL Sec. 3.3.10)"),
    "bie": ("biek", "oblique stem of 'biek' (CIIL Sec. 3.3.10)"),
    "bien": ("biek", "oblique future stem of 'biek' (CIIL Sec. 3.3.10)"),
    "be": ("biek", "imperative oblique stem of 'biek' (CIIL Sec. 3.3.10)"),
    "fâng": ("fâk", "-k -> -ng future stem of 'fâk' (CIIL Sec. 3.3.6)"),
    "pêng": ("pêk", "-k -> -ng future stem of 'pêk' (CIIL Sec. 3.3.6)"),
    "lâng": ("lâk", "-k -> -ng future stem of 'lâk' (CIIL Sec. 3.3.6)"),
    "sieng": ("siek", "-k -> -ng future stem of 'siek' (CIIL Sec. 3.3.6)"),
    "zieng": ("ziek", "-k -> -ng future stem of 'ziek' (CIIL Sec. 3.3.6)"),
    "suong": ("suok", "-k -> -ng future stem of 'suok' (CIIL Sec. 3.3.6)"),
    "thawng": ("thaw", "assertive future -ng of 'thaw'"),
    "fêng": ("fe", "assertive future -ng of 'fe'"),
    "hmûng": ("hmu", "assertive future -ng of 'hmu'"),
    "thawn": ("thaw", "contracted 'thaw ding' (CIIL Sec. 3.3.6)"),
    "fên": ("fe", "contracted 'fe ding' (CIIL Sec. 3.3.6)"),
}

POS_MARKER_RE = re.compile(
    r"\((?:vt|vi|v|n|a|adj|adv|prep|conj|pron|interj|pl)\)"
    r"|\b(?:vt|vi|adj|adv|prep|conj|pron|n|v)\.",
    re.IGNORECASE,
)

# English gloss words inside dictionary definitions that are not Hmar lemmas.
EN_META_WORDS = frozenset(
    {
        "and", "or", "the", "a", "an", "to", "of", "in", "for", "with", "be",
        "god", "one", "person", "thing", "things", "something", "someone",
    }
)


@dataclass(frozen=True)
class BibleReference:
    """A Hmar Bible verse matched as a structural/contextual reference."""

    verse: "BibleVerse"
    matched_terms: Tuple[str, ...]
    score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "ref": self.verse.ref,
            "book_code": self.verse.book_code,
            "book_name": self.verse.book_name,
            "chapter": self.verse.chapter,
            "verse": self.verse.verse,
            "text": self.verse.text,
            "matched_terms": list(self.matched_terms),
        }


@dataclass(frozen=True)
class ProseReference:
    """A modern canonical Hmar prose passage matched from Ruongtui Reader."""

    passage: "ProsePassage"
    matched_terms: Tuple[str, ...]
    score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "ref": self.passage.ref,
            "source": self.passage.source,
            "doc_id": self.passage.doc_id,
            "title": self.passage.title,
            "author": self.passage.author,
            "section": self.passage.section,
            "paragraph_idx": self.passage.paragraph_idx,
            "text": self.passage.text,
            "matched_terms": list(self.matched_terms),
        }


def tokenize(text: str) -> List[str]:
    """Split text into word tokens preserving Hmar diacritics."""
    return re.findall(r"[A-Za-zṭṬâêîôûÂÊÎÔÛ']+", text)


def fold_hmar(text: str) -> str:
    """Fold Hmar diacritics and retroflex ṭ to ASCII lowercase for matching."""
    mapped = text.replace("ṭ", "t").replace("Ṭ", "T")
    nfkd = unicodedata.normalize("NFKD", mapped)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def english_stem_candidates(word: str) -> List[str]:
    """Generate candidate base lemmas for an inflected English word."""
    low = word.strip().lower().strip("'")
    if not low:
        return []
    candidates = [low]
    if low in EN_IRREGULAR_LEMMAS:
        candidates.append(EN_IRREGULAR_LEMMAS[low])
    if low.endswith("'s") and len(low) > 2:
        candidates.append(low[:-2])
    if low.endswith("ies") and len(low) > 4:
        candidates.append(low[:-3] + "y")
    if low.endswith("es") and len(low) > 3:
        candidates.append(low[:-2])
        candidates.append(low[:-1])
    if low.endswith("s") and not low.endswith("ss") and len(low) > 2:
        candidates.append(low[:-1])
    if low.endswith("ied") and len(low) > 4:
        candidates.append(low[:-3] + "y")
    if low.endswith("ed") and len(low) > 3:
        stem = low[:-2]
        candidates.append(stem)
        candidates.append(low[:-1])
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            candidates.append(stem[:-1])
    if low.endswith("ing") and len(low) > 4:
        stem = low[:-3]
        candidates.append(stem)
        candidates.append(stem + "e")
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            candidates.append(stem[:-1])
    seen = set()
    ordered: List[str] = []
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            ordered.append(c)
    return ordered


def hmar_stem_candidates(word: str) -> List[Tuple[str, Optional[str]]]:
    """Generate candidate root forms and affix notes for an inflected Hmar word."""
    low = word.strip().lower().strip("'")
    if not low:
        return []
    out: List[Tuple[str, Optional[str]]] = [(low, None)]
    if low in HMR_OBLIQUE_STEMS:
        out.append(HMR_OBLIQUE_STEMS[low])

    # Coalesced singular causative prefix (kân/în/ân < ka/i/a + in-, CIIL Sec. 3.3.2)
    for pref in ("kân", "în", "ân"):
        if low.startswith(pref) and len(low) - len(pref) >= 2:
            rest = low[len(pref) :]
            out.append((f"in{rest}", f"coalesced prefix '{pref}' (< {pref[0]} + in-)"))
            if rest.endswith("tir") and len(rest) > 4:
                out.append((rest[:-3], f"causative '{pref}-...-tir'"))

    for suffix, note in HMR_SUFFIX_NOTES:
        if low.endswith(suffix) and len(low) - len(suffix) >= 2:
            out.append((low[: -len(suffix)], note))

    # General -ng future stem fallback (V + -ng / -k -> -ng)
    if low.endswith("ng") and len(low) >= 4:
        base = low[:-2]
        out.append((base, "assertive future (-ng)"))
        out.append((base + "k", "-k -> -ng future stem"))

    # Handle double-affixed forms such as -tuhai / -hai + -in/-ah
    for outer, outer_note in (("-in", "ergative/instrumental (-in)"), ("-ah", "locative (-ah)")):
        raw_outer = outer[1:]
        if low.endswith(raw_outer) and len(low) - len(raw_outer) >= 4:
            inner = low[: -len(raw_outer)]
            if inner.endswith("hai") and len(inner) > 5:
                out.append((inner[:-3], f"plural (-hai) + {outer_note}"))
    return out


def lookup_word_with_fallback(
    dictionary: "HmarDictionary",
    token: str,
    direction: str,
) -> Tuple[Optional[str], Optional[str], List["Entry"]]:
    """Look up a token with glossary override, inflection/affix, and reverse-definition fallback.

    Returns (matched_lemma, affix_note, entries).
    """
    from .core import Entry

    if direction == "en-to-hmr":
        overrides = load_glossary_overrides()
        stems = english_stem_candidates(token)
        for cand in stems:
            ov = overrides.get(cand)
            entries = list(dictionary.en_to_hmr(cand))
            if ov:
                ov_entry = Entry(
                    word=cand.capitalize(),
                    definition=", ".join(ov.get("hmar", [])),
                    pos=ov.get("pos"),
                    dict_type="en-hmr",
                    source=f"glossary ({ov.get('status', 'verified')})",
                )
                entries.insert(0, ov_entry)
            if entries:
                note = None if cand == token.lower() else f"inflected form of '{cand}'"
                return cand, note, entries
        for cand in stems:
            if cand in EN_STOP_WORDS:
                continue
            rev_hits = dictionary.search_definitions(cand, lang="hmr", limit=3)
            if rev_hits:
                synth = [
                    Entry(
                        word=cand,
                        definition=f"{e.word} ({e.definition})",
                        pos=e.pos,
                        pronunciation=e.pronunciation,
                        dict_type="reverse-hmr",
                        source=f"reverse: {e.source}",
                        bible_freq=e.bible_freq,
                    )
                    for e in rev_hits
                ]
                return cand, "reverse definition match", synth
        return None, None, []

    for cand, note in hmar_stem_candidates(token):
        entries = dictionary.hmr_to_en(cand)
        if entries:
            return cand, note, entries
    # Diacritic-insensitive fallback via prefix search when SQLite/lexicon lacks exact diacritics
    folded = fold_hmar(token)
    if folded and folded != token.lower():
        entries = dictionary.hmr_to_en(folded)
        if entries:
            return folded, "ASCII-folded match", entries
    return None, None, []


def detect_direction(dictionary: "HmarDictionary", text: str) -> str:
    """Detect whether `text` is primarily English or Hmar."""
    if any(ch in HMAR_DIACRITICS for ch in text):
        return "hmr-to-en"
    tokens = tokenize(text)
    if not tokens:
        return "en-to-hmr"

    en_hits = 0
    hmr_hits = 0
    for tok in tokens:
        low = tok.lower()
        if low in EN_STOP_WORDS:
            en_hits += 1
        if low in HMR_STOP_WORDS:
            hmr_hits += 1
        if any(dictionary.en_to_hmr(c) for c in english_stem_candidates(tok)):
            en_hits += 1
        if any(dictionary.hmr_to_en(c) for c, _ in hmar_stem_candidates(tok)):
            hmr_hits += 1

    return "hmr-to-en" if hmr_hits > en_hits else "en-to-hmr"


def _clean_definition_terms(definition: str) -> List[str]:
    """Extract clean single-word Hmar lemmas from an English->Hmar definition string."""
    cleaned = POS_MARKER_RE.sub(" ", definition)
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    terms: List[str] = []
    for chunk in re.split(r"[,;/]+", cleaned):
        words = tokenize(chunk.strip())
        if len(words) == 1:
            w = words[0].lower()
            if len(w) >= 2 and w not in EN_META_WORDS:
                terms.append(w)
    return terms


def _curated_hmr_by_en() -> Dict[str, List[str]]:
    """Map lowercased English cue words in Section 8 phrases to attested Hmar lemmas."""
    mapping: Dict[str, List[str]] = {}
    for p in phrases():
        # Focus on concise vocabulary entries (categories A-D), not full long sentences
        if p.category and p.category.startswith("E."):
            continue
        en_parts = [part.strip().lower() for part in p.english.split("/")]
        hmr_parts = [
            tok.lower()
            for part in p.hmar.split("/")
            for tok in tokenize(part)
            if len(tok) >= 2
        ]
        for ep in en_parts:
            for e_tok in tokenize(ep):
                if e_tok not in EN_STOP_WORDS and len(e_tok) >= 2:
                    mapping.setdefault(e_tok, []).extend(hmr_parts)
    return mapping


def extract_hmar_search_terms(
    dictionary: "HmarDictionary",
    en_token: str,
    max_terms: int = 3,
) -> List[str]:
    """Return top Hmar Bible search stems corresponding to an English content token."""
    overrides = load_glossary_overrides()
    curated = _curated_hmr_by_en()
    stems = english_stem_candidates(en_token)
    ranked: List[Tuple[int, str]] = []
    seen = set()

    for s in stems:
        ov = overrides.get(s)
        if ov:
            for idx, hw in enumerate(ov.get("hmar", [])):
                for tok in tokenize(hw):
                    tl = tok.lower()
                    if len(tl) >= 2 and tl not in seen:
                        seen.add(tl)
                        ranked.append((200000 - idx * 100, tl))

    for s in stems:
        curated_hits = curated.get(s, [])
        for idx, cw in enumerate(curated_hits):
            if cw not in seen:
                seen.add(cw)
                # Preserve curated order strongly; if word is exact Hmar match in lexicon add freq
                hmr_entries = dictionary.hmr_to_en(cw)
                freq = max((e.bible_freq or 0) for e in hmr_entries) if hmr_entries else 0
                ranked.append((100000 - idx * 100 + freq, cw))

    for s in stems:
        for entry in dictionary.en_to_hmr(s):
            for cand in _clean_definition_terms(entry.definition):
                cand_l = cand.lower()
                if len(cand_l) < 2 or cand_l in seen:
                    continue
                seen.add(cand_l)
                hmr_entries = dictionary.hmr_to_en(cand_l)
                freq = max((e.bible_freq or 0) for e in hmr_entries) if hmr_entries else 0
                ranked.append((freq, cand_l))

    if not ranked:
        for s in stems:
            for rev in dictionary.search_definitions(s, lang="hmr", limit=3):
                rl = rev.word.lower()
                if len(rl) >= 2 and rl not in seen:
                    seen.add(rl)
                    ranked.append((rev.bible_freq or 0, rl))

    ranked.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    return [term for _, term in ranked[:max_terms]]


def _sanitize_fts_term(term: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9ṭṬâêîôûÂÊÎÔÛ]", "", term)
    return cleaned


def _fts_clause_for_group(terms: Sequence[str]) -> Optional[str]:
    cleaned = [_sanitize_fts_term(t) for t in terms]
    cleaned = [t for t in cleaned if len(t) >= 2]
    if not cleaned:
        return None
    if len(cleaned) == 1:
        return f"{cleaned[0]}*"
    return "(" + " OR ".join(f"{t}*" for t in cleaned) + ")"


def _prepare_active_groups(
    concept_groups: Sequence[Tuple[str, Sequence[str]]],
) -> List[Tuple[str, List[str]]]:
    active_groups: List[Tuple[str, List[str]]] = []
    for label, terms in concept_groups:
        valid = [t for t in terms if len(_sanitize_fts_term(t)) >= 2]
        if valid:
            active_groups.append((label, valid))
    return active_groups[:4]


def _collect_fts_progressive(
    valid_clauses: Sequence[str],
    limit: int,
    query_fn,
    key_fn,
) -> dict:
    """Run progressive FTS5 queries (all-AND -> pairwise-AND -> single-term)."""
    candidates: dict = {}

    def _collect(expr: str, fetch_limit: int) -> None:
        for item in query_fn(expr, fetch_limit):
            candidates.setdefault(key_fn(item), item)

    pool_size = max(limit * 10, 40)
    if len(valid_clauses) >= 2:
        _collect(" AND ".join(valid_clauses), pool_size)
    if len(candidates) < limit and len(valid_clauses) >= 3:
        for i in range(len(valid_clauses)):
            for j in range(i + 1, len(valid_clauses)):
                _collect(f"{valid_clauses[i]} AND {valid_clauses[j]}", max(limit * 3, 15))
    if len(candidates) < limit:
        for c in valid_clauses:
            _collect(c, max(limit * 3, 15))
    return candidates


def find_bible_references(
    dictionary: "HmarDictionary",
    concept_groups: Sequence[Tuple[str, Sequence[str]]],
    limit: int = 5,
) -> List[BibleReference]:
    """Find Hmar Bible verses matching the greatest overlap of sentence concepts."""
    active_groups = _prepare_active_groups(concept_groups)
    if not active_groups:
        return []

    if dictionary.use_sqlite:
        return _find_bible_refs_sqlite(dictionary, active_groups, limit=limit)
    return _find_bible_refs_fallback(dictionary, active_groups, limit=limit)


def find_prose_references(
    dictionary: "HmarDictionary",
    concept_groups: Sequence[Tuple[str, Sequence[str]]],
    limit: int = 4,
) -> List[ProseReference]:
    """Find modern canonical Hmar prose passages (Ruongtui Reader) matching sentence concepts."""
    active_groups = _prepare_active_groups(concept_groups)
    if not active_groups:
        return []

    if dictionary.use_sqlite and dictionary._has_table("prose_fts"):
        clauses = [_fts_clause_for_group(terms) for _, terms in active_groups]
        valid_clauses = [c for c in clauses if c is not None]
        if not valid_clauses:
            return []
        candidates = _collect_fts_progressive(
            valid_clauses,
            limit,
            lambda expr, lim: _query_prose_fts(dictionary, expr, lim),
            lambda p: p.ref,
        )
        iter_items = candidates.values()
    else:
        iter_items = dictionary._load_prose()

    scored: List[ProseReference] = []
    for passage in iter_items:
        matched, term_bonus = _matched_labels_in_verse(passage.text, active_groups)
        if not matched:
            continue
        # Slightly prefer Main Text over Wordnotes/Questions when scores tie
        section_bonus = 2.0 if passage.section == "Main Text" else 0.0
        score = len(matched) * 100.0 + term_bonus + section_bonus - min(len(passage.text), 600) * 0.02
        scored.append(ProseReference(passage=passage, matched_terms=matched, score=score))

    scored.sort(key=lambda r: (-r.score, r.passage.doc_id, r.passage.paragraph_idx))
    return scored[:limit]


def _query_prose_fts(
    dictionary: "HmarDictionary",
    fts_expr: str,
    limit: int,
) -> List["ProsePassage"]:
    from .core import ProsePassage

    conn = dictionary._get_conn()
    cur = conn.execute(
        """
        SELECT p.*
        FROM prose_fts f
        JOIN prose_passages p ON p.id = f.rowid
        WHERE prose_fts MATCH ?
        ORDER BY bm25(prose_fts), length(p.text) ASC
        LIMIT ?
        """,
        (fts_expr, limit),
    )
    return [ProsePassage.from_row(r) for r in cur.fetchall()]


def _query_verses_fts(
    dictionary: "HmarDictionary",
    fts_expr: str,
    limit: int,
) -> List["BibleVerse"]:
    from .core import BibleVerse

    conn = dictionary._get_conn()
    cur = conn.execute(
        """
        SELECT v.*
        FROM verses_fts f
        JOIN verses v ON v.id = f.rowid
        WHERE verses_fts MATCH ?
        ORDER BY bm25(verses_fts), length(v.text) ASC
        LIMIT ?
        """,
        (fts_expr, limit),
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


def _matched_labels_in_verse(
    verse_text: str,
    active_groups: Sequence[Tuple[str, Sequence[str]]],
) -> Tuple[Tuple[str, ...], float]:
    folded_verse = fold_hmar(verse_text)
    verse_tokens = [fold_hmar(t) for t in tokenize(verse_text)]
    matched: List[str] = []
    term_bonus = 0.0
    for label, terms in active_groups:
        hit_term = None
        hit_rank = 0
        exact_hit = False
        for idx, t in enumerate(terms):
            ft = fold_hmar(t)
            if len(ft) < 2:
                continue
            if ft in verse_tokens:
                hit_term = t
                hit_rank = idx
                exact_hit = True
                break
            if any(vt.startswith(ft) for vt in verse_tokens) or (ft in folded_verse and len(ft) >= 4):
                hit_term = t
                hit_rank = idx
                break
        if hit_term is not None:
            matched.append(f"{label} ({hit_term})")
            # Reward primary (rank-0) and exact-lemma hits over secondary/derived forms
            term_bonus += max(0.0, 10.0 - hit_rank * 4.0) + (3.0 if exact_hit else 0.0)
    return tuple(matched), term_bonus


def _find_bible_refs_sqlite(
    dictionary: "HmarDictionary",
    active_groups: Sequence[Tuple[str, Sequence[str]]],
    limit: int,
) -> List[BibleReference]:
    clauses = [_fts_clause_for_group(terms) for _, terms in active_groups]
    valid_clauses = [c for c in clauses if c is not None]
    if not valid_clauses:
        return []

    candidates_by_ref = _collect_fts_progressive(
        valid_clauses,
        limit,
        lambda expr, lim: _query_verses_fts(dictionary, expr, limit=lim),
        lambda v: v.ref,
    )

    scored: List[BibleReference] = []
    for verse in candidates_by_ref.values():
        matched, term_bonus = _matched_labels_in_verse(verse.text, active_groups)
        if not matched:
            continue
        score = len(matched) * 100.0 + term_bonus - min(len(verse.text), 400) * 0.05
        scored.append(BibleReference(verse=verse, matched_terms=matched, score=score))

    scored.sort(key=lambda r: (-r.score, r.verse.book_code, r.verse.chapter))
    return scored[:limit]


def _find_bible_refs_fallback(
    dictionary: "HmarDictionary",
    active_groups: Sequence[Tuple[str, Sequence[str]]],
    limit: int,
) -> List[BibleReference]:
    from .core import BibleVerse

    bible = dictionary._load_bible()
    scored: List[BibleReference] = []

    if "books" in bible:
        iter_verses = (
            BibleVerse(
                book_code=book["code"],
                book_name=book["name"],
                chapter=ch["chapter"],
                verse=str(vk),
                text=vt,
            )
            for book in bible.get("books", [])
            for ch in book.get("chapters", [])
            for vk, vt in ch.get("verses", {}).items()
        )
    else:
        iter_verses = (
            BibleVerse(
                book_code=ex["book_code"],
                book_name=ex["book_name"],
                chapter=int(ex["chapter"]),
                verse=str(ex["verse"]),
                text=ex["text"],
            )
            for ex in bible.get("excerpts", [])
        )

    for v in iter_verses:
        matched, term_bonus = _matched_labels_in_verse(v.text, active_groups)
        if matched:
            score = len(matched) * 100.0 + term_bonus - min(len(v.text), 400) * 0.05
            scored.append(BibleReference(verse=v, matched_terms=matched, score=score))

    scored.sort(key=lambda r: (-r.score, r.verse.book_code, r.verse.chapter))
    return scored[:limit]


def match_curated_phrases(text: str, limit: int = 5) -> List[PhraseEntry]:
    """Match curated phrases using exact substring plus content-token overlap."""
    q = text.strip().lower()
    if not q:
        return []
    q_tokens = {
        c
        for tok in tokenize(q)
        if tok.lower() not in EN_STOP_WORDS and tok.lower() not in HMR_STOP_WORDS
        for c in english_stem_candidates(tok)
    }

    scored: List[Tuple[int, PhraseEntry]] = []
    for p in phrases():
        en_low = p.english.lower()
        hmr_low = p.hmar.lower()
        if q in en_low or q in hmr_low:
            scored.append((1000, p))
            continue
        if not q_tokens:
            continue
        p_tokens = {t.lower() for t in tokenize(en_low + " " + hmr_low)}
        overlap = len(q_tokens & p_tokens)
        if overlap > 0:
            # Prefer full parallel phrases (Section E) on equal overlap
            bonus = 2 if (p.category and p.category.startswith("E.")) else 0
            scored.append((overlap * 10 + bonus, p))

    scored.sort(key=lambda item: (-item[0], len(item[1].english)))
    return [p for _, p in scored[:limit]]


def relevant_grammar_hints(text: str, direction: str) -> List[Dict[str, str]]:
    """Select grammar sections relevant to translating `text`."""
    low_tokens = {t.lower() for t in tokenize(text)}
    sections = grammar_sections()
    selected_keys: List[str] = []

    def _pick(substr: str) -> None:
        for title in sections:
            if substr in title.lower() and title not in selected_keys:
                selected_keys.append(title)
                break

    _pick("word order")

    pronoun_cues = {
        "i", "me", "my", "you", "your", "he", "him", "his", "she", "her",
        "we", "us", "our", "they", "them", "their",
        "kei", "keima", "nang", "nangma", "ama", "eini", "keini", "nangni", "anni",
        "ka", "i", "a", "ei", "kan", "in", "an", "mi", "che",
    }
    if low_tokens & pronoun_cues:
        _pick("pronouns")

    postpos_cues = {
        "in", "at", "on", "to", "for", "because", "through", "with", "under", "over",
        "kuomah", "kuoma", "dingin", "dinga", "leiin", "zâra", "chunga", "hnuoiah",
    }
    if low_tokens & postpos_cues:
        _pick("postpositions")

    verb_cues = {
        "not", "never", "no", "don't", "do", "will", "shall", "already", "always", "still",
        "naw", "nawh", "lo", "tah", "zing", "hlak", "ding", "tih", "ro", "rawh",
    }
    if low_tokens & verb_cues or direction == "en-to-hmr":
        _pick("verbs")

    question_cues = {"what", "who", "where", "how", "ieng", "tu", "khâwlai", "am", "and", "but", "therefore"}
    if "?" in text or (low_tokens & question_cues):
        _pick("questions")

    discourse_cues = {
        "while", "after", "when", "because", "since", "although", "though", "however",
        "therefore", "thus", "instead", "without", "not", "so", "that",
        "chuonga", "chuleiin", "nisienlakhawm", "amiruokchu", "sienkhawm", "leiin", "dingin",
    }
    if direction == "en-to-hmr" or (low_tokens & discourse_cues):
        _pick("modern prose")
        _pick("genre & register")

    hints: List[Dict[str, str]] = []
    for title in selected_keys:
        body = sections[title]
        excerpt_lines = [ln for ln in body.splitlines() if ln.strip()][:14]
        hints.append({"section": title, "summary": "\n".join(excerpt_lines)})
    return hints


def translate_sentence(
    dictionary: "HmarDictionary",
    text: str,
    direction: str = "auto",
    bible_limit: int = 5,
    phrase_limit: int = 5,
    prose_limit: int = 4,
) -> dict:
    """Translate/analyze a full sentence using the Hmar Bible, lexicon, and grammar as reference."""
    resolved_dir = detect_direction(dictionary, text) if direction == "auto" else direction
    tokens = tokenize(text)
    word_translations = []
    concept_groups: List[Tuple[str, List[str]]] = []

    for tok in tokens:
        low = tok.lower()
        matched_lemma, affix_note, entries = lookup_word_with_fallback(
            dictionary, tok, resolved_dir
        )
        word_translations.append(
            {
                "token": tok,
                "matched_lemma": matched_lemma,
                "affix_note": affix_note,
                "entries": [
                    {
                        "word": e.word,
                        "definition": e.definition,
                        "pos": e.pos,
                        "pronunciation": e.pronunciation,
                        "source": e.source,
                        "bible_freq": e.bible_freq,
                    }
                    for e in entries
                ],
            }
        )

        if resolved_dir == "en-to-hmr":
            if low not in EN_STOP_WORDS and len(low) >= 2:
                hmr_cands = extract_hmar_search_terms(dictionary, tok)
                if hmr_cands:
                    concept_groups.append((tok, hmr_cands))
        else:
            if low not in HMR_STOP_WORDS and len(low) >= 2:
                stems = [matched_lemma] if matched_lemma else []
                if low not in stems:
                    stems.insert(0, low)
                concept_groups.append((tok, stems))

    # Fallback if sentence contained only stop words (e.g., "Who are you?")
    if not concept_groups and tokens:
        for tok in tokens:
            low = tok.lower()
            if len(low) >= 2:
                if resolved_dir == "en-to-hmr":
                    cands = extract_hmar_search_terms(dictionary, tok, max_terms=2)
                    if cands:
                        concept_groups.append((tok, cands))
                else:
                    concept_groups.append((tok, [low]))

    bible_refs = find_bible_references(dictionary, concept_groups, limit=bible_limit)
    prose_refs = find_prose_references(dictionary, concept_groups, limit=prose_limit)

    return {
        "input": text,
        "direction": resolved_dir,
        "bible_references": [r.to_dict() for r in bible_refs],
        "prose_references": [r.to_dict() for r in prose_refs],
        "phrase_matches": match_curated_phrases(text, limit=phrase_limit),
        "word_translations": word_translations,
        "grammar_hints": relevant_grammar_hints(text, resolved_dir),
    }
