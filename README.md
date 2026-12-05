# hmardict

An offline, zero-dependency Python library for **Hmar ↔ English** dictionary lookup, pronunciation lookup, and **Pathien Lekhabu Inthieng (`HMARCLBSI`)** corpus examples.

## Quick Start

```python
import hmardict

# Look up English -> Hmar
for entry in hmardict.en_to_hmr("love"):
    print(entry.word, "->", entry.definition, f"[{entry.source}]")

# Look up Hmar -> English (with IPA pronunciation and Bible frequency)
for entry in hmardict.hmr_to_en("hmangai"):
    print(entry.word, entry.pronunciation, "->", entry.definition)

# Search partial headwords
print(hmardict.search("hring", lang="hmr", limit=10))

# Search real usage examples in the Hmar Bible
for v in hmardict.search_bible("sukhrât", limit=3):
    print(v.ref, v.text)

# Fetch a specific verse
print(hmardict.get_verse("JHN", 3, 16))

# Translate/analyze a full sentence using the Hmar Bible, lexicon, and grammar as reference
res = hmardict.translate_sentence("God loves the world")
for ref in res["bible_references"]:
    print(ref["ref"], "->", ref["text"])
```

## CLI Usage

```bash
# Single word lookup
hmardict hmangai

# Full sentence translation with Hmar Bible references
hmardict translate "God loves the world"
hmardict translate --json "Pathienin hnuoi le vân a siem a"

# Search the Hmar Bible and grammar guide
hmardict bible "hmangai khawvêl"
hmardict grammar "word order"

# Machine-enforceable register, morphology, and Mizo-bleed checks (.md, .txt, .jsonl)
hmardict lint --register formal --strict chapter.md
hmardict lint --register poetry lyrics.lrc
hmardict lint --register casual dataset.jsonl

# AI Agent 6-layer RAG grounding & draft verification
hmardict rag --register formal "God loves the world"
hmardict verify --register formal draft.md
```

## AI Agent RAG & MCP Server

`hmardict` includes a zero-dependency stdio **MCP (Model Context Protocol)** server (`hmardict mcp` or `hmardict-mcp`) exposing 4 tools (`hmar_rag_ground`, `hmar_lookup`, `hmar_search_corpora`, `hmar_verify_draft`) and 2 resources (`hmar://grammar/full`, `hmar://glossary/overrides`):

```json
{
  "mcpServers": {
    "hmardict": {
      "command": "hmardict",
      "args": ["mcp"]
    }
  }
}
```
