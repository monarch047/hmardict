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


if __name__ == "__main__":
    unittest.main()
