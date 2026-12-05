from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

HMAR_DIACRITIC_RE = re.compile(r"[ṭṬâêîôûÂÊÎÔÛ]")
STR_MACRON_RE = re.compile(r"[āēīōūĀĒĪŌŪ]")
WORD_RE = re.compile(r"[A-Za-zṭṬâêîôûÂÊÎÔÛāēīōūĀĒĪŌŪ'’-]+")

VALID_REGISTERS = ("auto", "formal", "narrative", "poetry", "casual")

# High-confidence Mizo-isms / non-Hmar forms documented in 06_TRANSLATION_TECHNIQUES.md
# and 09_GENRE_SENTENCE_PATTERNS_AND_AUDIT.md. Shared valid Hmar words (ringawt, zawk,
# ngawi, hlauh, êm, lo, tih, bâwk, tlung, mak, lâwm, hlîm, thlang) are excluded here.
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
    "chhungkua": "sûngkuo",
    "chhungkaw": "sûngkuo",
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
    # Additional pure Mizo forms identified in corpus audit
    "zirtir": "inchûktir",
    "zirtirtu": "inchûktirtu",
    "rilru": "lungril",
    "neih": "nei",
    "theih": "thei",
    "ngaih": "ngai",
    "pawimawh": "pawimaw",
    "hmasawn": "hmasâwn",
    "chhuak": "suok",
    "chhuah": "suok / insuo",
    "hruai": "ṭhuoi",
    "theihnghilh": "innghil",
    "hriatthiam": "hrietthiem",
    "ngaihtuah": "ngaituo",
    "avangin": "leiin",
    "chuvangin": "chuleiin",
    "nimahsela": "amiruokchu / nisienlakhawm",
    "engmah": "iengkhawm",
    "tuman": "tûkhawm",
    # Mizo tih- causatives (Hmar uses suk- / thaw-)
    "tihchhiat": "suksiet",
    "tihdanglam": "sukdanglam",
    "tihhmasawn": "sukhmasâwn",
    "tihlan": "suklang",
    "tihfel": "sukfel",
    "tihpun": "sukpung",
    "tihbo": "sukbo",
    "tihchak": "sukhrât",
    "tihnat": "suknat",
    "tihlawm": "suklâwm",
    "tihdik": "sukdik",
    "tihtawp": "suktâwp",
    "tihtheih": "thawthei",
    "tihhlum": "sukhlum",
    "tihchian": "sukchieng",
}

# Shared or context-dependent terms worth flagging as info (never blindly banned)
CONTEXT_WATCH: Dict[str, str] = {
    "ṭhin": "Verify sense: Hmar 'ṭhin' = demand/collect; if habitual ('usually'), use 'hlak'.",
    "zir": "Verify sense: Hmar 'zir' = fit/suit; if 'learn/study', use 'inchûk'.",
    "zîr": "Verify sense: if 'learn/study', use Hmar 'inchûk'.",
    "inbûktâwk": "Verify sense: prefer visual action ('tlu loin ngîr nghet') for physical balance.",
    "ngawi": "Verify sense: Hmar 'ngawi ngawi' = deeply & 'ngawi' = fish-trap/numb; for 'silent', use 'to / to ṭâwk ṭâwk'.",
    "trawng": "Verify sense: 'trawng' = weak; if 'language/speech', use 'ṭawng'.",
    "tûr": "Verify sense: canonical Hmar 'tûr' = poison/venom or pungent spirits; if casual contraction of 'tuor' ('suffer', e.g. 'ka tûr pui che'), use formal 'tuor' / 'tuorpui' (or 'ding' if Mizo future marker).",
    "tûrpui": "Colloquial contraction of 'tuorpui'; prefer formal Hmar 'tuorpui' ('suffer with / sympathize').",
    "hlauh": "Verify sense: Hmar 'hlauh' = happily by chance; if Mizo 'unfortunately/accidentally', use 'palh / dêr' (or 'ṭi' for fear).",
    "zawk": "Verify sense: Hmar 'zawk' = briefly ('a en zawk a'); if Mizo comparative 'rather', use Hmar 'lem'.",
    "zâwk": "Verify sense: if Mizo comparative 'rather', use Hmar 'lem'.",
    "inbei": "Verify sense: Hmar 'inbei' = attack/fight; for sports competition/match, prefer 'inkhing'.",
    "dâwm": "Verify sense: Hmar 'dâwm' = support/hold up; for 'endure/tolerate', use 'tuor'.",
    "hriemhrei": "Verify sense: 'hriemhrei' = weapons/arms; for 'tool/instrument', use 'hmangruo' (EXO 30:27).",
    "amaah": "Stylistic note: prefer 'ama chungah' over bare 'amaah' (CIIL Sec. 3.4.2.4).",
}

INFORMAL_TR_RE = re.compile(r"\b(?:thra|thre|thri|thru|truo)[a-zṭâêîôû]*\b", re.IGNORECASE)
ENGLISH_TR_EXCLUSIONS = frozenset(
    {
        "three", "thread", "threads", "threaded", "threading", "thrice",
        "through", "throughout", "throw", "thrown", "throws", "throwing",
        "thrust", "thrusts", "threat", "threats", "threaten", "threatened",
        "throne", "thrones", "throng", "thrive", "thrived", "thriving",
        "threshold", "thresholds", "throat", "throats", "throb",
    }
)

DIACRITIC_DROPS: Dict[str, str] = {
    "khawvel": "khawvêl",
    "khovel": "khawvêl",
    "popo": "po po",
    "tul": "ṭûl",
}

# Machine-enforceable morphological & register regexes
IMPERATIVE_NEG_H_RE = re.compile(r"\bnawh\s+(?:rawh|ro|rêu)\b", re.IGNORECASE)
NUMERAL_PLURAL_RE = re.compile(
    r"\b([A-Za-zṭṬâêîôûÂÊÎÔÛ]+-?hai)\s+(?:pahni|pathum|pali|panga|paruk|pasari|pariet|pakuo|sâwm|sawm)\b",
    re.IGNORECASE,
)
DUPL_CAUSATIVE_TIR_RE = re.compile(r"\btir\s+thei\s+(?:lo|naw)\s+tir\b", re.IGNORECASE)
K_STEM_TIH_FUTURE_RE = re.compile(
    r"\b(fâk|pêk|lâk|siek|ziek|thlûk|bâwk|suok)\s+(?:ka|i|a|ei|kan|in|an)\s+tih\b",
    re.IGNORECASE,
)
FORMAL_FINAL_NAW_RE = re.compile(r"\bnaw(?=\s*(?:[.!?]+|[”\"]|\s*$))", re.IGNORECASE)
FORMAL_FINAL_RAW_RE = re.compile(r"\braw(?=\s*(?:[.!?]+|[”\"]|\s*$))", re.IGNORECASE)
FORMAL_CASUAL_TURPUI_RE = re.compile(r"\btûr\s*pui\b", re.IGNORECASE)
POETRY_PROSE_CONNECTORS = frozenset({"amiruokchu", "chuleiin", "nisienlakhawm", "chuongchun"})
POETRY_COPULA_RE = re.compile(r"\b(?:ding\s+a\s+nih|a\s+ni\s+nawh)\b", re.IGNORECASE)
WHATSAPP_ARTIFACT_RE = re.compile(r"waiting for this message", re.IGNORECASE)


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


def _validate_register(register: str) -> str:
    reg = register.strip().lower()
    if reg not in VALID_REGISTERS:
        raise ValueError(f"Unsupported register '{register}'; expected one of {VALID_REGISTERS}.")
    return reg


def lint_hmar_text(
    text: str,
    max_sentence_words: Optional[int] = None,
    skip_english_lines: bool = True,
    register: str = "auto",
) -> dict:
    """Audit Hmar prose for Mizo leaks, morphology rules, diacritic drops, and register fit."""
    reg = _validate_register(register)
    if max_sentence_words is None:
        if reg == "poetry":
            max_sentence_words = 0  # Disabled for verse/line-break poetry
        elif reg == "narrative":
            max_sentence_words = 45
        else:
            max_sentence_words = 55

    issues: List[LintIssue] = []
    total_words = 0
    diacritic_words = 0
    long_sentences = 0

    lines = text.splitlines()
    for line_no, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped == "---" or stripped.startswith("!["):
            continue
        if skip_english_lines and (
            stripped.startswith("*Source:")
            or stripped.startswith("*Domain:")
            or stripped.startswith("| English")
            or stripped.startswith("|---")
        ):
            continue

        clean = _strip_markdown_wrappers(stripped)

        # Chat artifact check (e.g. WhatsApp unencrypted placeholder)
        if WHATSAPP_ARTIFACT_RE.search(clean):
            issues.append(
                LintIssue(
                    severity="warning",
                    code="chat-artifact",
                    line=line_no,
                    token="Waiting for this message",
                    message="WhatsApp placeholder text found; filter before training.",
                )
            )

        words = WORD_RE.findall(clean)
        if not words:
            continue

        total_words += len(words)
        diacritic_words += sum(1 for w in words if HMAR_DIACRITIC_RE.search(w))

        has_question = "?" in clean
        for w in words:
            low = w.strip("’'-").lower()
            if not low:
                continue

            if STR_MACRON_RE.search(w):
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="stray-macron",
                        line=line_no,
                        token=w,
                        message=f"Stray macron in '{w}'; use standard Hmar circumflexes (âêîôû).",
                    )
                )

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
            elif low == "em" and has_question and "em em" not in clean.lower():
                issues.append(
                    LintIssue(
                        severity="info",
                        code="context-check",
                        line=line_no,
                        token=w,
                        message="Verify 'em': if yes/no question particle, use Hmar 'am'; if 'very', write 'êm'.",
                        suggestion="am / êm",
                    )
                )

            if reg == "poetry" and low in POETRY_PROSE_CONNECTORS:
                issues.append(
                    LintIssue(
                        severity="info",
                        code="register-prose-in-poetry",
                        line=line_no,
                        token=w,
                        message=f"Formal prose connector '{w}' is heavy for poetry/lyrics; consider 'sienkhawm' or compact verse clauses.",
                    )
                )

        # Informal ASCII 'tr' cluster (skipping common English words)
        for m in INFORMAL_TR_RE.finditer(clean):
            tok = m.group(0)
            if tok.lower() in ENGLISH_TR_EXCLUSIONS:
                continue
            issues.append(
                LintIssue(
                    severity="warning",
                    code="informal-tr",
                    line=line_no,
                    token=tok,
                    message=f"Informal 'tr' cluster in '{tok}'; use canonical 'ṭ'.",
                )
            )

        # CIIL 1996 / Range morphological checks
        for m in IMPERATIVE_NEG_H_RE.finditer(clean):
            issues.append(
                LintIssue(
                    severity="warning",
                    code="imperative-neg-h",
                    line=line_no,
                    token=m.group(0),
                    message="Drop final '-h' in negative imperatives: use 'naw rawh' / 'naw ro' (CIIL Sec. 4.5.1.3).",
                    suggestion=re.sub(r"\bnawh\b", "naw", m.group(0), flags=re.IGNORECASE),
                )
            )

        for m in NUMERAL_PLURAL_RE.finditer(clean):
            issues.append(
                LintIssue(
                    severity="warning",
                    code="numeral-plural-redundancy",
                    line=line_no,
                    token=m.group(0),
                    message="Suppress plural '-hai' directly before cardinal numerals (CIIL Sec. 3.2.1.3).",
                )
            )

        for m in DUPL_CAUSATIVE_TIR_RE.finditer(clean):
            issues.append(
                LintIssue(
                    severity="warning",
                    code="dupl-causative",
                    line=line_no,
                    token=m.group(0),
                    message="Duplicated causative 'tir' inside negated clause; rewrite cleanly (e.g. 'thei nawna dingin').",
                )
            )

        for m in K_STEM_TIH_FUTURE_RE.finditer(clean):
            issues.append(
                LintIssue(
                    severity="info",
                    code="k-stem-tih-future",
                    line=line_no,
                    token=m.group(0),
                    message="With assertive 'tih' future, '-k'-final stems replace '-k' with '-ng' (e.g., fâk -> fâng a tih; CIIL Sec. 3.3.6).",
                )
            )

        # Register-specific checks
        if reg == "formal":
            for m in FORMAL_FINAL_NAW_RE.finditer(clean):
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="register-casual-particle",
                        line=line_no,
                        token=m.group(0),
                        message="Sentence-final 'naw' is casual; formal prose uses 'nawh' (except negative imperative 'naw rawh').",
                        suggestion="nawh",
                    )
                )
            for m in FORMAL_FINAL_RAW_RE.finditer(clean):
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="register-casual-particle",
                        line=line_no,
                        token=m.group(0),
                        message="Sentence-final 'raw' is casual; formal prose uses 'rawh'.",
                        suggestion="rawh",
                    )
                )
            for m in FORMAL_CASUAL_TURPUI_RE.finditer(clean):
                issues.append(
                    LintIssue(
                        severity="warning",
                        code="register-casual-contraction",
                        line=line_no,
                        token=m.group(0),
                        message="Colloquial contraction 'tûr pui'; formal Hmar uses 'tuorpui'.",
                        suggestion="tuorpui",
                    )
                )
        elif reg == "poetry":
            for m in POETRY_COPULA_RE.finditer(clean):
                issues.append(
                    LintIssue(
                        severity="info",
                        code="register-prose-in-poetry",
                        line=line_no,
                        token=m.group(0),
                        message=f"Analytical prose copula '{m.group(0)}' weakens poetic meter; consider '-ng ka che' / 'ing e' / 'naw ni che'.",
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
        if max_sentence_words > 0:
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

    diacritic_pct = round((diacritic_words / total_words) * 100.0, 2) if total_words else 0.0
    if reg in ("formal", "narrative") and total_words >= 30:
        threshold = 6.0 if reg == "formal" else 5.0
        if diacritic_pct < threshold:
            issues.append(
                LintIssue(
                    severity="info",
                    code="register-diacritic-density",
                    line=1,
                    token=f"{diacritic_pct}%",
                    message=f"Low diacritic density ({diacritic_pct}% < {threshold}%) for {reg} Hmar; verify â/ê/î/ô/û and ṭ.",
                )
            )

    warnings = sum(1 for i in issues if i.severity == "warning")
    infos = sum(1 for i in issues if i.severity == "info")

    return {
        "register": reg,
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


def _extract_jsonl_texts(obj: dict) -> List[str]:
    """Extract Hmar text fields from common dataset JSONL schemas (incl. Google SMOL)."""
    texts: List[str] = []
    if isinstance(obj.get("hmar_orthography"), str):
        texts.append(obj["hmar_orthography"])
    if isinstance(obj.get("hmar"), str):
        texts.append(obj["hmar"])
    if isinstance(obj.get("trg"), str) and obj.get("trg"):
        texts.append(obj["trg"])
    if isinstance(obj.get("trgs"), list) and obj.get("is_source_orig", True) is True:
        texts.extend(t for t in obj["trgs"] if isinstance(t, str) and t)
    if obj.get("is_source_orig") is False and isinstance(obj.get("src"), str) and obj.get("src"):
        texts.append(obj["src"])
    if isinstance(obj.get("tl"), str) and obj.get("tl") != "hmr":
        texts.append(obj["tl"])
    if isinstance(obj.get("text"), str):
        texts.append(obj["text"])
    if isinstance(obj.get("turns"), list):
        for t in obj["turns"]:
            if isinstance(t, dict) and isinstance(t.get("text"), str):
                texts.append(t["text"])
    if isinstance(obj.get("messages"), list):
        for m in obj["messages"]:
            if isinstance(m, dict) and m.get("role") == "assistant" and isinstance(m.get("content"), str):
                texts.append(m["content"])
    return texts


def lint_jsonl_file(
    path: Union[str, Path],
    max_sentence_words: Optional[int] = None,
    register: str = "auto",
) -> dict:
    """Validate and lint a Hmar JSONL dataset (schema, JSON validity, artifacts, and Hmar rules)."""
    p = Path(path)
    reg = _validate_register(register)
    raw_lines = p.read_text(encoding="utf-8").splitlines()
    invalid_json = 0
    records = 0
    extracted_segments: List[str] = []
    issues: List[dict] = []

    for idx, ln in enumerate(raw_lines, start=1):
        if not ln.strip():
            continue
        records += 1
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError as exc:
            invalid_json += 1
            issues.append(
                LintIssue(
                    severity="warning",
                    code="invalid-json",
                    line=idx,
                    token=ln[:24],
                    message=f"Invalid JSON on record line {idx}: {exc}",
                ).to_dict()
            )
            continue
        if isinstance(obj, dict):
            extracted_segments.extend(_extract_jsonl_texts(obj))

    combined = "\n".join(extracted_segments)
    text_res = lint_hmar_text(
        combined,
        max_sentence_words=max_sentence_words,
        skip_english_lines=False,
        register=reg,
    )
    all_issues = issues + text_res["issues"]
    st = dict(text_res["stats"])
    st["records"] = records
    st["invalid_json"] = invalid_json
    st["warnings"] = sum(1 for i in all_issues if i["severity"] == "warning")
    st["infos"] = sum(1 for i in all_issues if i["severity"] == "info")
    return {
        "file": str(p),
        "register": reg,
        "stats": st,
        "issues": all_issues,
    }


def lint_file(
    path: Union[str, Path],
    max_sentence_words: Optional[int] = None,
    register: str = "auto",
) -> dict:
    """Run `lint_hmar_text` (or `lint_jsonl_file` for `.jsonl`) on a Hmar file."""
    p = Path(path)
    if p.suffix.lower() == ".jsonl":
        return lint_jsonl_file(p, max_sentence_words=max_sentence_words, register=register)
    text = p.read_text(encoding="utf-8")
    res = lint_hmar_text(text, max_sentence_words=max_sentence_words, register=register)
    res["file"] = str(p)
    return res
