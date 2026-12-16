#!/usr/bin/env python3
"""Prove the generator reproduces current-template entries from their data."""

import json
import sys
import unittest
from pathlib import Path

import oldcanaan


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = oldcanaan.REFERENCE_PAGE.read_text(encoding="utf-8")
        cls.fingerprint = oldcanaan.style_fingerprint(cls.reference)
        cls.template = oldcanaan.load_template()

    def test_reference_page_round_trip(self):
        saved = json.loads(
            (oldcanaan.CONTENT_DIR / "interior" / "wood-stove-hearths.json").read_text(encoding="utf-8")
        )
        self.assertEqual(oldcanaan.render_entry(saved, self.template), self.reference)

    def test_aluminum_round_trip(self):
        page = (oldcanaan.ROOT / "metal-details" / "aluminum.html").read_text(encoding="utf-8")
        saved = json.loads(
            (oldcanaan.CONTENT_DIR / "metal-details" / "aluminum.json").read_text(encoding="utf-8")
        )
        self.assertEqual(oldcanaan.render_entry(saved, self.template), page)

    def test_every_current_template_page(self):
        matched = 0
        for path in oldcanaan.iter_entry_pages():
            page = path.read_text(encoding="utf-8")
            if not oldcanaan.is_current_template(page, self.fingerprint):
                continue
            rel = path.relative_to(oldcanaan.ROOT)
            saved = json.loads((oldcanaan.CONTENT_DIR / rel.with_suffix(".json")).read_text(encoding="utf-8"))
            rendered = oldcanaan.render_entry(saved, self.template)
            self.assertEqual(rendered, page, rel)
            matched += 1
        self.assertGreaterEqual(matched, 80)

    def test_catalog_covers_every_published_entry(self):
        index = json.loads(oldcanaan.INDEX_PATH.read_text(encoding="utf-8"))
        self.assertEqual(index["count"], 146)
        self.assertEqual(len(index["entries"]), 146)
        dates = [item["publishDate"] for item in index["entries"]]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(dates[0], "2023-08-28")
        self.assertEqual(dates[-1], "2026-06-22")
        pages = {str(path.relative_to(oldcanaan.ROOT)) for path in oldcanaan.iter_entry_pages()}
        self.assertEqual({item["path"] for item in index["entries"]}, pages)


class CheckTests(unittest.TestCase):
    def test_spec_conflict_is_flagged(self):
        issues = oldcanaan.spec_conflicts(
            "Sixteen-ounce copper, formed to a 5-inch girth.",
            "Twenty-ounce copper, formed to a 5-inch girth.",
            "Use sixteen-ounce copper.",
        )
        self.assertTrue(any("ounce" in issue and issue.startswith("standard") for issue in issues))

    def test_mixed_number_is_not_a_range(self):
        body = oldcanaan.extract_specs("Boards are 1-1/2 inch thick.")
        self.assertEqual(len(body), 1)
        self.assertAlmostEqual(body[0].low, 1.5)
        self.assertAlmostEqual(body[0].high, 1.5)
        issues = oldcanaan.spec_conflicts(
            "Boards are 1-1/2 inch thick.",
            "Boards are 1.5 inches thick.",
            "Boards are 1-1/2 inch thick.",
        )
        self.assertEqual(issues, [])

    def test_agreeing_specs_are_quiet(self):
        text = "The hearth extends 16 to 18 inches in front."
        self.assertEqual(oldcanaan.spec_conflicts(text, text, text), [])

    def test_broken_link_is_flagged_and_suggest_button_is_not(self):
        page = (
            '<a href="/no-such-page.html">Missing</a>'
            '<a href="#" onclick="document.getElementById(\'suggest-modal\').classList.add(\'open\'); return false;">Suggest</a>'
        )
        issues = oldcanaan.link_issues(page, "fixture.html")
        self.assertEqual(len(issues), 1)
        self.assertIn("/no-such-page.html", issues[0])

    def test_archive_row_insertion(self):
        original = (oldcanaan.ROOT / "archive" / "index.html").read_text(encoding="utf-8")
        entry = {
            "category": "interior",
            "slug": "soapstone-sinks",
            "number": 10,
            "title": "Soapstone Sinks",
            "archiveTitle": "Soapstone Sinks",
        }
        updated = oldcanaan.insert_archive_row(original, entry)
        self.assertIn("/interior/soapstone-sinks.html", updated)
        self.assertIn(">010<", updated)
        self.assertIn("10 entries", updated)
        self.assertNotIn("/interior/soapstone-sinks.html", original)
        self.assertIn("9 entries", original)

    def test_example_draft_is_refused(self):
        with self.assertRaises(SystemExit):
            oldcanaan.normalize_draft({"example": True}, [])


class FixTests(unittest.TestCase):
    def test_contact_subscribe_and_canonicals(self):
        home = (oldcanaan.ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="mailto:chris@girardhouse.com">Contact</a>', home)
        self.assertIn("You are on the list.", home)
        self.assertNotIn(">👍</div>", home)
        self.assertIn('<meta name="description"', home)
        archive = (oldcanaan.ROOT / "archive" / "index.html").read_text(encoding="utf-8")
        self.assertIn('rel="canonical" href="https://oldcanaan.com/archive/"', archive)
        self.assertIn('<meta name="description"', archive)
        pea = (oldcanaan.ROOT / "stone-gravel" / "pea-gravel.html").read_text(encoding="utf-8")
        self.assertIn('href="mailto:chris@girardhouse.com">Contact</a>', pea)
        config = (oldcanaan.ROOT / "js" / "analytics-config.js").read_text(encoding="utf-8")
        self.assertIn('provider: "cloudflare"', config)
        self.assertIn('token: ""', config)
        loader = (oldcanaan.ROOT / "js" / "analytics.js").read_text(encoding="utf-8")
        self.assertIn("https://static.cloudflareinsights.com/beacon.min.js", loader)
        self.assertNotIn("plausible", loader.lower())
        self.assertNotIn("fathom", loader.lower())


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
