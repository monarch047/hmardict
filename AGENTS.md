# `hmardict` — Repository Understanding & Rules

- Full Hmar translation theory, RAG framework, and human-reviewed techniques live in [/home/joshua/Documents/Hmar_AI_Language_Project/docs/06_TRANSLATION_TECHNIQUES.md](/home/joshua/Documents/Hmar_AI_Language_Project/docs/06_TRANSLATION_TECHNIQUES.md).
- Keep `Hmar_Grammar_and_Phrase_Dictionary.md` in `/home/joshua/Documents/` and `hmardict/data/` synced when adding verified rules or phrases, and update `hmardict/data/glossary_overrides.json` for confirmed English → Hmar word preferences.
- After any code, grammar, or glossary edit, rebuild/verify with:
  ```bash
  hmardict build-db
  python3 -m unittest discover -s /home/joshua/Documents/hmar_dict/tests -v
  ```
