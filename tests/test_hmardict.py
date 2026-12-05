import json
import subprocess
import sys
import unittest
import hmardict


class TestHmarDict(unittest.TestCase):
    def test_sqlite_active_and_lookups(self):
        d = hmardict.get_default_dict()
        self.assertTrue(d.use_sqlite)
        entries = d.hmr_to_en("hmangai")
        self.assertGreaterEqual(len(entries), 1)
        self.assertTrue(any(e.pronunciation == "/mha-ngai/" for e in entries))

        en_entries = d.en_to_hmr("love")
        self.assertGreaterEqual(len(en_entries), 1)
        self.assertTrue(any("Hmangai" in e.definition for e in en_entries))

    def test_json_fallback_parity(self):
        d_json = hmardict.HmarDictionary(use_sqlite=False)
        self.assertFalse(d_json.use_sqlite)
        self.assertEqual(len(d_json.hmr_to_en("hmangai")), len(hmardict.hmr_to_en("hmangai")))
        res = d_json.translate_sentence("God loves the world", direction="en-to-hmr", bible_limit=5)
        self.assertGreaterEqual(len(res["bible_references"]), 1)
        self.assertTrue(any(r["ref"] == "JHN 3:16" for r in res["bible_references"]))
        d_json.close()

    def test_search_and_fts(self):
        res = hmardict.search("hring", lang="hmr", limit=5)
        self.assertIn("hring", res["hmr"])
        self.assertLessEqual(len(res["hmr"]), 5)

        defs = hmardict.search_definitions("affection", lang="hmr", limit=5)
        self.assertGreaterEqual(len(defs), 1)

    def test_bible_and_fts(self):
        v = hmardict.get_verse("JHN", 3, 16)
        self.assertIsNotNone(v)
        self.assertIn("Pathienin", v.text)

        hits = hmardict.search_bible("sukhrât", limit=3)
        self.assertGreaterEqual(len(hits), 1)

        multi = hmardict.search_bible("hmangai khawvêl", limit=3)
        self.assertGreaterEqual(len(multi), 1)
        self.assertTrue(any("hmangai" in h.text.lower() and "khawvêl" in h.text.lower() for h in multi))

        term_refs = hmardict.search_bible_terms(["Pathien", "hmangai", "khawvel"], limit=5)
        self.assertGreaterEqual(len(term_refs), 1)
        self.assertTrue(any(r.verse.ref == "JHN 3:16" for r in term_refs))

    def test_grammar_and_phrases(self):
        sections = hmardict.grammar_sections()
        self.assertGreaterEqual(len(sections), 7)
        sov = hmardict.get_grammar_section("word order")
        self.assertIsNotNone(sov)
        self.assertIn("SOV", sov)
        plist = hmardict.phrases()
        self.assertGreaterEqual(len(plist), 90)
        hits = hmardict.search_phrases("neighbor")
        self.assertGreaterEqual(len(hits), 1)

    def test_translate_helpers(self):
        w = hmardict.translate_word("love", direction="en")
        self.assertIn("en_to_hmr", w)
        self.assertGreaterEqual(len(w["en_to_hmr"]), 1)
        res = hmardict.translate_text("love truth", direction="en-to-hmr")
        self.assertEqual(len(res["word_translations"]), 2)
        self.assertGreaterEqual(len(res["word_translations"][0]["entries"]), 1)
        self.assertIn("bible_references", res)
        self.assertGreaterEqual(len(res["bible_references"]), 1)

    def test_translate_sentence_en_to_hmr_with_bible_ref(self):
        res = hmardict.translate_sentence("God loves the world", direction="auto", bible_limit=5)
        self.assertEqual(res["direction"], "en-to-hmr")
        loves_item = res["word_translations"][1]
        self.assertEqual(loves_item["token"], "loves")
        self.assertEqual(loves_item["matched_lemma"], "love")
        self.assertGreaterEqual(len(loves_item["entries"]), 1)
        refs = [r["ref"] for r in res["bible_references"]]
        self.assertIn("JHN 3:16", refs)
        self.assertGreaterEqual(len(res["phrase_matches"]), 1)
        self.assertGreaterEqual(len(res["grammar_hints"]), 1)

    def test_translate_sentence_hmr_to_en_with_bible_ref(self):
        res = hmardict.translate_sentence("Pathienin hnuoi le vân a siem a", direction="auto", bible_limit=3)
        self.assertEqual(res["direction"], "hmr-to-en")
        first = res["word_translations"][0]
        self.assertEqual(first["token"], "Pathienin")
        self.assertEqual(first["matched_lemma"], "Pathien".lower())
        self.assertIn("-in", first["affix_note"])
        self.assertGreaterEqual(len(first["entries"]), 1)
        refs = [r["ref"] for r in res["bible_references"]]
        self.assertIn("GEN 1:1", refs)

    def test_cli_translate_json(self):
        proc = subprocess.run(
            [sys.executable, "-m", "hmardict.core", "translate", "--json", "Trust in the Lord with all your heart"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["direction"], "en-to-hmr")
        self.assertGreaterEqual(len(data["bible_references"]), 1)
        self.assertGreaterEqual(len(data["phrase_matches"]), 1)

    def test_glossary_override_and_reverse_fallback(self):
        res = hmardict.translate_sentence("No tool can do everything", direction="en-to-hmr")
        tool_item = res["word_translations"][1]
        self.assertEqual(tool_item["token"], "tool")
        self.assertEqual(tool_item["entries"][0]["definition"], "hmangruo")
        self.assertTrue(any("EXO" in r["ref"] or "hmangruo" in r["text"].lower() for r in res["bible_references"]))

        rev = hmardict.translate_sentence("unlock", direction="en-to-hmr")
        # Even if an English word isn't a headword in en_to_hmr, reverse or clean handling works
        self.assertEqual(len(rev["word_translations"]), 1)

    def test_modern_prose_rag_and_section9_grammar(self):
        sec9 = hmardict.get_grammar_section("modern prose")
        self.assertIsNotNone(sec9)
        self.assertIn("Chuonga", sec9)

        hits = hmardict.search_prose("hmangruo", limit=5)
        self.assertGreaterEqual(len(hits), 1)

        res = hmardict.translate_sentence("Knowledge and patience are important for life", direction="en-to-hmr")
        self.assertIn("prose_references", res)
        self.assertGreaterEqual(len(res["prose_references"]), 1)
        self.assertTrue(any("Modern Prose" in g["section"] for g in res["grammar_hints"]))

        # Fallback (use_sqlite=False) also retrieves modern prose
        d_json = hmardict.HmarDictionary(use_sqlite=False)
        fb = d_json.translate_sentence("Knowledge and patience", direction="en-to-hmr")
        self.assertGreaterEqual(len(fb["prose_references"]), 1)
        d_json.close()

    def test_hmar_linter_catches_mizo_and_passes_clean_prose(self):
        bad = 'Chu chuan a thra tawh a, khawvel thil turin a zir.'
        res = hmardict.lint_hmar_text(bad)
        codes = {i["code"] for i in res["issues"]}
        tokens = {i["token"].lower() for i in res["issues"]}
        self.assertIn("mizo-leak", codes)
        self.assertIn("informal-tr", codes)
        self.assertIn("diacritic-drop", codes)
        self.assertTrue({"chuan", "tawh", "turin"}.issubset(tokens))

        clean = "Chuonga lâwm hril thei ruollovin ka ngîr zing lai chun, ka lungrilah thil pakhat a hung lût a."
        clean_res = hmardict.lint_hmar_text(clean)
        self.assertEqual(clean_res["stats"]["warnings"], 0)

    def test_hmar_linter_sense_watch_and_new_mizo_leaks(self):
        sample = "I thinrim le thawsual chhanna ka tûr pui che, ka tûrpui che."
        res = hmardict.lint_hmar_text(sample)
        codes_by_tok = {i["token"].lower(): i["code"] for i in res["issues"]}
        self.assertEqual(codes_by_tok.get("thinrim"), "mizo-leak")
        self.assertEqual(codes_by_tok.get("thawsual"), "mizo-leak")
        self.assertEqual(codes_by_tok.get("chhanna"), "mizo-leak")
        self.assertEqual(codes_by_tok.get("tûr"), "context-check")
        self.assertEqual(codes_by_tok.get("tûrpui"), "context-check")

        formal = "Ka nawrlui ding che a ni nawh, ka suklungsen naw ding che, i suksuol le dawnna chu ka tuorpui che."
        formal_res = hmardict.lint_hmar_text(formal)
        self.assertEqual(formal_res["stats"]["warnings"], 0)

    def test_grammar_1996_dataset_indexed_in_sqlite(self):
        d = hmardict.get_default_dict()
        self.assertTrue(d._has_table("grammar_reference"))
        self.assertTrue(d._has_table("grammar_examples"))
        conn = d._get_conn()
        sec_hits = conn.execute(
            "SELECT heading FROM grammar_reference_fts WHERE grammar_reference_fts MATCH 'tone' LIMIT 5"
        ).fetchall()
        self.assertGreaterEqual(len(sec_hits), 1)
        ex_hits = conn.execute(
            "SELECT hmar_ipa, hmar_orthography, english FROM grammar_examples_fts WHERE grammar_examples_fts MATCH 'school' LIMIT 5"
        ).fetchall()
        self.assertGreaterEqual(len(ex_hits), 1)


if __name__ == "__main__":
    unittest.main()
