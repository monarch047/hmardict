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

    def test_mizo_bleeds_vs_shared_hmar_words_and_english_exclusions(self):
        bleed = "Zirtirtu chun rilru le lo neih tihdanglam pawimawh a hril."
        res = hmardict.lint_hmar_text(bleed)
        mizo_toks = {i["token"].lower() for i in res["issues"] if i["code"] == "mizo-leak"}
        self.assertTrue({"zirtirtu", "rilru", "neih", "tihdanglam", "pawimawh"}.issubset(mizo_toks))

        # Shared valid Hmar words & English 'three' must produce 0 warnings
        shared = "Lim chu a en zawk a, ringawt el a fawp ta ngawi ngawi a; an chaw nuom bawk a, three."
        s_res = hmardict.lint_hmar_text(shared)
        self.assertEqual(s_res["stats"]["warnings"], 0)
        codes = {i["code"] for i in s_res["issues"]}
        self.assertNotIn("informal-tr", codes)
        self.assertIn("context-check", codes)

    def test_morphology_and_register_enforcement(self):
        # CIIL morphological violations
        morph_bad = "Thaw nawh rawh; enginehai pahni le pāwl chu fâk a tih."
        m_res = hmardict.lint_hmar_text(morph_bad, register="formal")
        m_codes = {i["code"] for i in m_res["issues"]}
        self.assertIn("imperative-neg-h", m_codes)
        self.assertIn("numeral-plural-redundancy", m_codes)
        self.assertIn("stray-macron", m_codes)
        self.assertIn("k-stem-tih-future", m_codes)

        # Formal register catches sentence-final 'naw' and 'tûr pui', allows 'naw rawh'
        formal_bad = "Ka hriet naw. Ka tûr pui che."
        f_res = hmardict.lint_hmar_text(formal_bad, register="formal")
        f_codes = {i["code"] for i in f_res["issues"]}
        self.assertIn("register-casual-particle", f_codes)
        self.assertIn("register-casual-contraction", f_codes)

        formal_ok = "Ṭi naw rawh, ka tuorpui che a ni nawh."
        self.assertEqual(hmardict.lint_hmar_text(formal_ok, register="formal")["stats"]["warnings"], 0)

        # Poetry register flags dry prose connectors/copulas as info, allows verse forms
        verse_mixed = "Amiruokchu zân a hung sâwt huna\nHnâwl ngai nawng ka che ding a nih"
        p_res = hmardict.lint_hmar_text(verse_mixed, register="poetry")
        self.assertEqual(p_res["stats"]["warnings"], 0)
        self.assertTrue(any(i["code"] == "register-prose-in-poetry" for i in p_res["issues"]))

        # Casual register allows 'naw' & catches WhatsApp artifact
        c_res = hmardict.lint_hmar_text("Ka hriet naw.\nWaiting for this message", register="casual")
        c_codes = [i["code"] for i in c_res["issues"]]
        self.assertNotIn("register-casual-particle", c_codes)
        self.assertIn("chat-artifact", c_codes)

    def test_ciil_stemmer_and_cli_strict_jsonl(self):
        import tempfile
        from pathlib import Path
        from hmardict.sentence import hmar_stem_candidates

        cands_fang = dict(hmar_stem_candidates("fâng"))
        self.assertIn("fâk", cands_fang)
        cands_hrie = dict(hmar_stem_candidates("hrie"))
        self.assertIn("hriet", cands_hrie)
        cands_caus = dict(hmar_stem_candidates("kânfêtir"))
        self.assertIn("infêtir", cands_caus)

        with tempfile.TemporaryDirectory() as td:
            jp = Path(td) / "sample.jsonl"
            jp.write_text('{"hmar": "Zirtir chun rilru a siem."}\n', encoding="utf-8")
            # Accepts str path as well as Path
            jres = hmardict.lint_file(str(jp), register="formal")
            self.assertEqual(jres["stats"]["records"], 1)
            self.assertEqual(jres["stats"]["invalid_json"], 0)
            self.assertGreaterEqual(jres["stats"]["warnings"], 2)

            proc = subprocess.run(
                [sys.executable, "-m", "hmardict.core", "lint", "--register", "formal", "--strict", str(jp)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2)

    def test_agent_rag_verify_and_mcp_server(self):
        from hmardict.mcp_server import handle_request

        g_refs = hmardict.search_grammar_reference("tone", limit=3)
        self.assertGreaterEqual(len(g_refs), 1)
        g_exs = hmardict.search_grammar_examples("school", limit=3)
        self.assertGreaterEqual(len(g_exs), 1)

        rag = hmardict.agent_rag("Knowledge and patience in school", direction="en-to-hmr", register="formal")
        self.assertEqual(rag["register"], "formal")
        self.assertIn("register_profile", rag)
        self.assertIn("prompt_context", rag)
        self.assertIn("Hmar Grounding Context", rag["prompt_context"])
        self.assertGreaterEqual(len(rag["prose_references"]), 1)
        self.assertGreaterEqual(len(rag["grammar_examples"]), 1)

        bad_v = hmardict.verify_draft("Zirtir chun rilru a siem.", register="formal")
        self.assertFalse(bad_v["passed"])
        self.assertGreaterEqual(len(bad_v["actionable_fixes"]), 2)
        ok_v = hmardict.verify_draft("Inchûktirtu chun lungril a siem.", register="formal")
        self.assertTrue(ok_v["passed"])

        # CLI rag --json
        proc = subprocess.run(
            [sys.executable, "-m", "hmardict.core", "rag", "--register", "formal", "--json", "love truth"],
            capture_output=True,
            text=True,
            check=True,
        )
        cli_rag = json.loads(proc.stdout)
        self.assertEqual(cli_rag["register"], "formal")
        self.assertIn("prompt_context", cli_rag)

        # MCP JSON-RPC dispatch
        init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "hmardict-rag")

        tools_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
        self.assertEqual(tool_names, {"hmar_rag_ground", "hmar_lookup", "hmar_search_corpora", "hmar_verify_draft"})

        rag_call = handle_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "hmar_rag_ground", "arguments": {"query": "love", "register": "poetry"}},
        })
        self.assertFalse(rag_call["result"]["isError"])
        rag_payload = json.loads(rag_call["result"]["content"][0]["text"])
        self.assertEqual(rag_payload["register"], "poetry")

        ver_call = handle_request({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "hmar_verify_draft", "arguments": {"text": "Zirtir a hung.", "register": "formal"}},
        })
        ver_payload = json.loads(ver_call["result"]["content"][0]["text"])
        self.assertFalse(ver_payload["passed"])

        res_read = handle_request({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "resources/read",
            "params": {"uri": "hmar://glossary/overrides"},
        })
        self.assertIn("hmangruo", res_read["result"]["contents"][0]["text"])


if __name__ == "__main__":
    unittest.main()
