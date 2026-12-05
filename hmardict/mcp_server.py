from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from . import __version__
from .core import (
    get_default_dict,
    grammar_markdown,
    lookup,
    search_bible,
    search_grammar_examples,
    search_grammar_reference,
    search_prose,
)
from .lint import VALID_REGISTERS
from .rag import agent_rag, verify_draft
from .sentence import load_glossary_overrides

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "hmar_rag_ground",
        "description": (
            "Retrieve 6-layer Hmar (hmr) RAG grounding before drafting or translating: "
            "verified glossary overrides, bidirectional lexicon+IPA, Pathien Lekhabu Inthieng Bible references, "
            "Ruongtui Reader modern prose, CIIL 1996 grammar rules & IPA examples, and register guardrails."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "English or Hmar sentence, phrase, or topic to ground."},
                "direction": {
                    "type": "string",
                    "enum": ["auto", "en-to-hmr", "hmr-to-en"],
                    "default": "auto",
                },
                "register": {
                    "type": "string",
                    "enum": list(VALID_REGISTERS),
                    "default": "formal",
                    "description": "Target Hmar register: formal, narrative, poetry, casual, or auto.",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "hmar_lookup",
        "description": "Look up a Hmar or English word in the 43,509-entry Hmar lexicon with IPA pronunciation and Bible frequency.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "word": {"type": "string", "description": "Word to look up in Hmar or English."},
            },
            "required": ["word"],
        },
    },
    {
        "name": "hmar_search_corpora",
        "description": "Search Hmar reference corpora (bible, prose, grammar_ref, grammar_ex) using FTS5.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms in Hmar or English."},
                "corpus": {
                    "type": "string",
                    "enum": ["bible", "prose", "grammar_ref", "grammar_ex"],
                    "default": "prose",
                },
                "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "hmar_verify_draft",
        "description": (
            "Run machine-enforceable Hmar verification on drafted text or a local file (.md, .txt, .jsonl) "
            "for Mizo bleeds, CIIL morphology rules, diacritic drops, and register compliance."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Hmar text to verify (or file path if is_file=true)."},
                "register": {
                    "type": "string",
                    "enum": list(VALID_REGISTERS),
                    "default": "formal",
                },
                "is_file": {"type": "boolean", "default": False},
            },
            "required": ["text"],
        },
    },
]

RESOURCES: List[Dict[str, str]] = [
    {
        "uri": "hmar://grammar/full",
        "name": "Hmar Grammar & Phrase Dictionary (Sections 1-10)",
        "description": "Complete English-Hmar grammar guide, IPA key, curated phrases, discourse connectors, and register rules.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "hmar://glossary/overrides",
        "name": "Verified English -> Hmar Glossary Overrides",
        "description": "Human-verified preferred Hmar lexical choices taking precedence over raw dictionary lookups.",
        "mimeType": "application/json",
    },
]


def _ok(msg_id: Any, result: Any) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _err(msg_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def _call_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    d = get_default_dict()
    if name == "hmar_rag_ground":
        res = agent_rag(
            d,
            query=str(args["query"]),
            direction=str(args.get("direction", "auto")),
            register=str(args.get("register", "formal")),
        )
        return res
    if name == "hmar_lookup":
        raw = lookup(str(args["word"]))
        return {
            "hmr_to_en": [asdict(e) for e in raw.get("hmr_to_en", [])],
            "en_to_hmr": [asdict(e) for e in raw.get("en_to_hmr", [])],
        }
    if name == "hmar_search_corpora":
        q = str(args["query"])
        corpus = str(args.get("corpus", "prose"))
        limit = int(args.get("limit", 5))
        if corpus == "bible":
            return {"corpus": corpus, "hits": [asdict(v) for v in search_bible(q, limit=limit)]}
        if corpus == "prose":
            return {"corpus": corpus, "hits": [asdict(p) for p in search_prose(q, limit=limit)]}
        if corpus == "grammar_ref":
            return {"corpus": corpus, "hits": [asdict(g) for g in search_grammar_reference(q, limit=limit)]}
        if corpus == "grammar_ex":
            return {"corpus": corpus, "hits": [asdict(g) for g in search_grammar_examples(q, limit=limit)]}
        raise ValueError(f"Unknown corpus '{corpus}'")
    if name == "hmar_verify_draft":
        return verify_draft(
            text=str(args["text"]),
            register=str(args.get("register", "formal")),
            is_file=bool(args.get("is_file", False)),
        )
    raise ValueError(f"Unknown tool '{name}'")


def handle_request(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Dispatch a single JSON-RPC 2.0 MCP request; returns None for notifications."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized" or msg_id is None:
        return None
    if method == "initialize":
        return _ok(
            msg_id,
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "hmardict-rag", "version": __version__},
            },
        )
    if method == "ping":
        return _ok(msg_id, {})
    if method == "tools/list":
        return _ok(msg_id, {"tools": TOOLS})
    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments") or {}
        try:
            payload = _call_tool(tool_name, tool_args)
            return _ok(
                msg_id,
                {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            )
        except Exception as exc:
            return _ok(
                msg_id,
                {
                    "content": [{"type": "text", "text": f"Error in {tool_name}: {exc}"}],
                    "isError": True,
                },
            )
    if method == "resources/list":
        return _ok(msg_id, {"resources": RESOURCES})
    if method == "resources/read":
        uri = params.get("uri", "")
        if uri == "hmar://grammar/full":
            return _ok(
                msg_id,
                {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": grammar_markdown()}]},
            )
        if uri == "hmar://glossary/overrides":
            return _ok(
                msg_id,
                {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": json.dumps(load_glossary_overrides(), ensure_ascii=False, indent=2),
                        }
                    ]
                },
            )
        return _err(msg_id, -32602, f"Unknown resource URI: {uri}")

    return _err(msg_id, -32601, f"Method not found: {method}")


def main() -> None:
    """Run newline-delimited JSON-RPC 2.0 MCP server over stdio."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps(_err(None, -32700, f"Parse error: {exc}")) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
