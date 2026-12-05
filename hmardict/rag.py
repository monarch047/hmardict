from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Dict, List, Optional

from .lint import VALID_REGISTERS, lint_file, lint_hmar_text
from .sentence import EN_STOP_WORDS, english_stem_candidates, tokenize

if TYPE_CHECKING:
    from .core import HmarDictionary

REGISTER_PROFILES: Dict[str, Dict[str, object]] = {
    "formal": {
        "target_sentence_words": "18-25 (max 55)",
        "use": [
            "[Time/Place/Cause] -> [Subject + -in] -> [Object] -> [Verb] (SOV)",
            "Analytical copula 'a ni nawh', negative imperative 'naw rawh', intentional future 'ding a nih', 'ta nawh', 'amanih'",
            "Causatives: 'suk-' for adjectives/states, 'in-...-tir' for verbs",
            "Section 9 connectors: 'Chuonga ... lai chun', '... zo hnungin', '... leiin', '... lei ni loin, ... lei chau a nih'",
        ],
        "avoid": [
            "Left-to-right English relative clause calques",
            "Sentence-final casual 'naw' / 'raw' or colloquial 'tûr pui'",
            "Biblical prophetic '-ng + Subj + tih' in ordinary prose",
            "Plural '-hai' after numerals or multitude nouns ('engine sie pahni')",
            "Mizo bleeds ('chuan', 'tawh', 'tur', 'zirtir', 'rilru', 'lo neih', 'tumruh', 'tih-' causatives)",
        ],
    },
    "narrative": {
        "target_sentence_words": "15-22 (max 45)",
        "use": [
            "Storytelling flow: 'Tienlai ... hlak an ni a', 'Chu zo chun', '[Clause] phing leh', '... hlak a nih', '... el ta a'",
            "Ideophones & reduplicatives ('buon buon', 'zat zat', 'vung vung', 'thên thên', 'chêl chûl', 'duol duol')",
            "Direct speech: '\"...\" tiin a dawn a' / 'a ti a'; nominalizers 'a + [Adj/Verb] + -zie', '[Verb] + dân'",
        ],
        "avoid": [
            "Overuse of dry essay connectors ('chuleiin', 'nisienlakhawm')",
            "Flattening literary reduplicatives into bare verbs",
            "Mizo leaks & informal 'tr'/'o' clusters",
        ],
    },
    "poetry": {
        "target_sentence_words": "Verse/meter lines (no run-on limit)",
        "use": [
            "Poetic endings & vows: 'ing e', 'ini e', '-ng + ka che / nawng ka che / naw ni che'",
            "Contracted 'di'n', 'Aw ...' vocatives, 'ang' similes, 2-line I-Thou parallelism",
            "Compact temporal/conditional frames: '... huna', '... hma chu', '... sienkhawm'",
        ],
        "avoid": [
            "Dry essay connectors ('amiruokchu', 'chuleiin', 'nisienlakhawm', 'chuongchun')",
            "Analytical prose copulas ('ding a nih', 'a ni nawh') inside verse lines",
            "Raw unassimilated English jargon",
        ],
    },
    "casual": {
        "target_sentence_words": "5-15 (conversational turns)",
        "use": [
            "Inclusive 'ei' vs exclusive 'kan', softer 'naw'/'raw', 'am' questions, 'hih'/'khah', 'dam', 'leh'",
            "Natural English code-switching with Hmar suffixes ('train-a')",
        ],
        "avoid": [
            "Stiff biblical/sermon syntax ('chuongchun', 'nisienlakhawm', '-ng + tih')",
            "Pure Mizo forwards/leaks ('chuan', 'tawh', 'tur' future, 'em?' question, 'rilru', 'zirtir')",
        ],
    },
    "auto": {
        "target_sentence_words": "Match target domain (15-25)",
        "use": [
            "SOV word order, inclusive 'ei' vs exclusive 'kan', ergative '-in', pre-verbal 'mi' vs post-verbal 'che/cheu'",
            "Preserve valid shared Hmar-Mizo words ('ringawt', 'zawk' briefly, 'ngawi ngawi', 'inchaw', 'hlauh' happily by chance, 'êm')",
        ],
        "avoid": [
            "Mizo-only forms ('chuan', 'tawh', 'tur', 'zirtir', 'rilru', 'lo neih', 'tih-' causatives)",
            "Informal 'tr'/'o' spelling and dropped diacritics",
        ],
    },
}


def _extract_query_terms(text: str) -> List[str]:
    terms: List[str] = []
    seen = set()
    for tok in tokenize(text):
        low = tok.lower()
        if len(low) < 2 or low in EN_STOP_WORDS:
            continue
        for cand in english_stem_candidates(low):
            if cand not in EN_STOP_WORDS and cand not in seen:
                seen.add(cand)
                terms.append(cand)
                break
        else:
            if low not in seen:
                seen.add(low)
                terms.append(low)
    return terms[:8]


def _format_prompt_context(payload: dict) -> str:
    """Render a compact, token-efficient Markdown RAG block for LLM system/tool injection."""
    reg = payload["register"]
    lines: List[str] = [
        f"### Hmar Grounding Context (`direction={payload['direction']}`, `register={reg}`)",
    ]
    prof = payload.get("register_profile", {})
    if prof:
        lines.append(f"- **Target Length:** {prof.get('target_sentence_words')}")
        lines.append("- **Use:** " + " | ".join(prof.get("use", [])[:3]))
        lines.append("- **Avoid:** " + " | ".join(prof.get("avoid", [])[:3]))

    wt = payload.get("word_translations", [])
    lex_bits: List[str] = []
    for item in wt:
        entries = item.get("entries") or []
        if not entries:
            continue
        top = entries[0]
        ipa = f" {top['pronunciation']}" if top.get("pronunciation") else ""
        lex_bits.append(f"`{item['token']}` -> **{top['definition']}**{ipa} [{top.get('source', '')}]")
    if lex_bits:
        lines.append("\n**Verified Lexicon:**\n- " + "\n- ".join(lex_bits[:10]))

    if payload.get("phrase_matches"):
        pbits = [f"{p['english']} -> **{p['hmar']}**" for p in payload["phrase_matches"][:4]]
        lines.append("\n**Curated Phrases:**\n- " + "\n- ".join(pbits))

    if payload.get("prose_references"):
        rbits = [f"[{r['title']}] {r['text'][:200]}" for r in payload["prose_references"][:3]]
        lines.append("\n**Modern Prose References (Ruongtui Reader):**\n- " + "\n- ".join(rbits))

    if payload.get("bible_references"):
        bbits = [f"[{r['ref']}] {r['text']}" for r in payload["bible_references"][:3]]
        lines.append("\n**Bible References (HMARCLBSI):**\n- " + "\n- ".join(bbits))

    if payload.get("grammar_examples"):
        gex = [
            f"`{g['hmar_orthography']}` ({g['hmar_ipa']}) = {g['english']} [{g['section']}]"
            for g in payload["grammar_examples"][:4]
        ]
        lines.append("\n**CIIL 1996 Grammar Examples:**\n- " + "\n- ".join(gex))

    if payload.get("grammar_reference"):
        gref = [f"[{g['section']} {g['heading']}] {g['text'][:200]}" for g in payload["grammar_reference"][:2]]
        lines.append("\n**CIIL 1996 Grammar Rules:**\n- " + "\n- ".join(gref))

    return "\n".join(lines)


def agent_rag(
    dictionary: "HmarDictionary",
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
    reg = register.strip().lower()
    if reg not in VALID_REGISTERS:
        raise ValueError(f"Unsupported register '{register}'; expected one of {VALID_REGISTERS}.")

    sent = dictionary.translate_sentence(
        query,
        direction=direction,
        bible_limit=bible_limit,
        phrase_limit=phrase_limit,
        prose_limit=prose_limit,
    )

    search_terms = _extract_query_terms(query)
    # Also include top Hmar gloss words when translating English -> Hmar so CIIL FTS matches Hmar forms
    for item in sent.get("word_translations", []):
        for e in (item.get("entries") or [])[:1]:
            for w in tokenize(e.get("definition", ""))[:2]:
                wl = w.lower()
                if len(wl) >= 3 and wl not in EN_STOP_WORDS and wl not in search_terms:
                    search_terms.append(wl)

    fts_query = " OR ".join(search_terms[:8]) if search_terms else query
    g_refs = dictionary.search_grammar_reference(fts_query, limit=grammar_ref_limit)
    g_exs = dictionary.search_grammar_examples(fts_query, limit=grammar_ex_limit)

    payload = {
        "input": sent["input"],
        "direction": sent["direction"],
        "register": reg,
        "register_profile": REGISTER_PROFILES.get(reg, REGISTER_PROFILES["auto"]),
        "word_translations": sent["word_translations"],
        "phrase_matches": [asdict(p) for p in sent.get("phrase_matches", [])],
        "bible_references": sent["bible_references"],
        "prose_references": sent["prose_references"],
        "grammar_reference": [asdict(g) for g in g_refs],
        "grammar_examples": [asdict(g) for g in g_exs],
        "grammar_hints": sent.get("grammar_hints", []),
    }
    payload["prompt_context"] = _format_prompt_context(payload)
    return payload


def verify_draft(
    text: str,
    register: str = "formal",
    max_sentence_words: Optional[int] = None,
    is_file: bool = False,
) -> dict:
    """Run machine-enforceable Hmar verification and return pass/fail + actionable fixes."""
    res = (
        lint_file(text, max_sentence_words=max_sentence_words, register=register)
        if is_file
        else lint_hmar_text(text, max_sentence_words=max_sentence_words, register=register)
    )
    warnings = res["stats"]["warnings"]
    actionable_fixes = [
        {
            "line": iss["line"],
            "code": iss["code"],
            "token": iss["token"],
            "suggestion": iss.get("suggestion"),
            "message": iss["message"],
        }
        for iss in res["issues"]
        if iss["severity"] == "warning"
    ]
    return {
        "passed": warnings == 0,
        "register": res["register"],
        "stats": res["stats"],
        "actionable_fixes": actionable_fixes,
        "issues": res["issues"],
    }
