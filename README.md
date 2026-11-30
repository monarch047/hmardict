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
```
