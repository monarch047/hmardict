from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

HMAR_DIACRITIC_RE = re.compile(r"[ṭṬâêîôûÂÊÎÔÛ]")
WORD_RE = re.compile(r"[A-Za-zṭṬâêîôûÂÊÎÔÛ'’-]+")

# High-confidence Mizo-isms / non-Hmar forms documented in 06_TRANSLATION_TECHNIQUES.md
MIZO_REPLACEMENTS: Dict[str, str] = {
    "chuan": "chun",
    "tawh": "tah",
    "tur": "ding",
    "turin": "dingin",
    "turah": "dingah",
    "insawrbing": "thlûrbîk",
    "insâwrbing": "thlûrbîk",
    "thawmhnaw": "thuomhnaw",
    "pelsan": "mâksan / pumpel",
    "pêlsan": "mâksan / pumpel",
    "kawngbo": "invâi / lampui hre lo",
    "kâwngbo": "invâi / lampui hre lo",
    "tuifinriet": "tuisuoriet",
    "hriat": "hriet",
    "hriatna": "hrietna",
    "hmuh": "hmu",
    "hnathawh": "sinthaw",
    "tiat": "tiet",
    "chutiang": "chuong ang / chutieng",
    "khawia": "khawlai / khawlaia",
    "khawiah": "khawlaia",
    "khawilai": "khawlai",
    "mizia": "mizie",
    "thiam": "thiem",
    "puithiam": "puithiem / thiempu",
    "lian": "lien",
    "ziah": "zing / hlak",
    "pianhmang": "piengzie",
    "duh": "dit / nuom",
    "deuh": "deu",
    "teuh": "teu",
    "chauh": "chau",
    "chauhva": "chauva",
    "chauhvin": "chauvin",
    "hmanhmaw": "inhmaw",
    "hmanhmawh": "inhmaw",
    "zawhte": "mengte",
    "khandaih": "kawlhnam / chemsei",
    "thatchhe": "thabo",
    "hrehawm": "rinum",
    "chhung": "sûng",
    "chhûng": "sûng",
    "tumruh": "tumru",
    "tumruhna": "tumruna",
    "tualchhung": "tuolsung",
    "khelmual": "khelmuol",
    "rual": "ruol",
    "ruala": "ruola",
    "rualin": "ruolin",
    "rualna": "ruolna",
    "rualpui": "ruolpui",
    "rualpuihai": "ruolpuihai",
    "rualpawl": "ruolpawl",
    "hrual": "hruol",
    "insual": "insuol",
    "hual": "huol",
    "tuar": "tuor",
    "luan": "luon",
    "chanpual": "chanpuol",
    "pualin": "puolin",
    "puan": "puon",
    "kual": "kuol",
    "huan": "huon",
    "kuai": "kuoi",
    "kûai": "kuoi",
    "mual": "muol",
    "khawmualpui": "khawmuolpui",
    "khuar": "khuor",
    "pakua": "pakuo",
    "zakua": "zakuo",
    "sawmkua": "sawmkuo",
    "tubauh": "tubo",
    "fiamthu": "fiemthu",
    "ṭhelh": "ṭhel",
    "thinrim": "lungsen",
    "sukthinrim": "suklungsen",
    "thawsual": "thawsuol / suksuol",
    "tihsual": "suksuol / thawsuol",
    "chhanna": "dawnna",
}

# Context-dependent terms worth flagging for human/agent verification
CONTEXT_WATCH: Dict[str, str] = {
    "ṭhin": "Verify sense: Hmar 'ṭhin' = demand/collect; if habitual ('usually'), use 'hlak'.",
    "zir": "Verify sense: Hmar 'zir' = fit/suit; if 'learn/study', use 'inchûk'.",
    "zîr": "Verify sense: if 'learn/study', use Hmar 'inchûk'.",
    "inbûktâwk": "Verify sense: prefer visual action ('tlu loin ngîr nghet') for physical balance.",
    "ngawi": "Verify sense: in Hmar 'ngawi' = fish-trap/numb; for 'silent', use 'to / to ṭâwk ṭâwk'.",
    "trawng": "Verify sense: 'trawng' = weak; if 'language/speech', use 'ṭawng'.",
    "tûr": "Verify sense: canonical Hmar 'tûr' = poison/venom or pungent spirits; if casual contraction of 'tuor' ('suffer', e.g. 'ka tûr pui che'), use formal 'tuor' / 'tuorpui' (or 'ding' if Mizo future marker).",
    "tûrpui": "Colloquial contraction of 'tuorpui'; prefer formal Hmar 'tuorpui' ('suffer with / sympathize').",
}

INFORMAL_TR_RE = re.compile(r"\b(?:thra|thre|thri|thru|truo)[a-zṭâêîôû]*\b", re.IGNORECASE)

DIACRITIC_DROPS: Dict[str, str] = {
    "khawvel": "khawvêl",
    "khovel": "khawvêl",
    "popo": "po po",
    "tul": "ṭûl",
}


@dataclass(frozen=True)
class LintIssue:
    severity: str  # "warning" | "info"
    code: str
    line: int
    token: str
    message: str
    suggestion: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


def _strip_markdown_wrappers(line: str) -> str:
    """Strip markdown heading/list markers and backticked English identifiers."""
    s = re.sub(r"`[^`]+`", " ", line)
    s = re.sub(r"^\s*(?:#+|>|\*|-|\d+\.)\s*", "", s)
    return s


def lint_hmar_text(
    text: str,
    max_sentence_words: int = 55,
    skip_english_lines: bool = True,
) -> dict:
    """Audit Hmar prose for Mizo-isms, informal 'tr'/diacritic drops, and SOV clause issues."""
    issues: List[LintIssue] = []
    total_words = 0
    diacritic_words = 0
    long_sentences = 0

    lines = text.splitlines()
    for line_no, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped == "---" or stripped.startswith("!["):
            continue
        # Skip Markdown metadata / pure English glossary headings if requested
        if skip_english_lines and (
            stripped.startswith("*Source:")
            or stripped.startswith("*Domain:")
            or stripped.startswith("| English")
            or stripped.startswith("|---")
        ):
            continue

        clean = _strip_markdown_wrappers(stripped)
        words = WORD_RE.findall(clean)
        if not words:
            continue

        total_words += len(words)
        diacritic_words += sum(1 for w in words if HMAR_DIACRITIC_RE.search(w))

        for w in words:
            low = w.strip("’'-").lower()
            if not low:
                continue
            if low in MIZO_REPLACEMENTS:
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="mizo-leak",
                        line=line_no,
                        token=w,
                        message=f"Likely Mizo form '{w}'; use Hmar '{MIZO_REPLACEMENTS[low]}'.",
                        suggestion=MIZO_REPLACEMENTS[low],
                    )
                )
            elif low in CONTEXT_WATCH:
                issues.append(
                    LintIssue(
                        severity="info",
                        code="context-check",
                        line=line_no,
                        token=w,
                        message=CONTEXT_WATCH[low],
                    )
                )
            elif low in DIACRITIC_DROPS:
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="diacritic-drop",
                        line=line_no,
                        token=w,
                        message=f"Canonical Hmar spelling is '{DIACRITIC_DROPS[low]}'.",
                        suggestion=DIACRITIC_DROPS[low],
                    )
                )

        for m in INFORMAL_TR_RE.finditer(clean):
            tok = m.group(0)
            issues.append(
                LintIssue(
                    severity="warning",
                    code="informal-tr",
                    line=line_no,
                    token=tok,
                    message=f"Informal 'tr' cluster in '{tok}'; use canonical 'ṭ'.",
                )
            )

        # Quote balance per paragraph/line
        if clean.count("“") != clean.count("”") or (clean.count('"') % 2 != 0):
            issues.append(
                LintIssue(
                    severity="warning",
                    code="unbalanced-quotes",
                    line=line_no,
                    token='"',
                    message="Unbalanced quotation marks on this line/paragraph.",
                )
            )

        # Sentence length check (split by . ? !)
        for sent in re.split(r"[.!?]+", clean):
            s_words = WORD_RE.findall(sent)
            if len(s_words) > max_sentence_words:
                long_sentences += 1
                preview = " ".join(s_words[:6]) + "..."
                issues.append(
                    LintIssue(
                        severity="info",
                        code="long-sentence",
                        line=line_no,
                        token=preview,
                        message=f"Sentence has {len(s_words)} words (> {max_sentence_words}); consider splitting into shorter SOV clauses.",
                    )
                )

    warnings = sum(1 for i in issues if i.severity == "warning")
    infos = sum(1 for i in issues if i.severity == "info")
    diacritic_pct = round((diacritic_words / total_words) * 100.0, 2) if total_words else 0.0

    return {
        "stats": {
            "total_words": total_words,
            "diacritic_words": diacritic_words,
            "diacritic_pct": diacritic_pct,
            "long_sentences": long_sentences,
            "warnings": warnings,
            "infos": infos,
        },
        "issues": [i.to_dict() for i in issues],
    }


def lint_file(path: Path, max_sentence_words: int = 55) -> dict:
    """Run `lint_hmar_text` on a Markdown or plain-text Hmar file."""
    text = path.read_text(encoding="utf-8")
    res = lint_hmar_text(text, max_sentence_words=max_sentence_words)
    res["file"] = str(path)
    return res
