"""Regression tests for the pure-logic Beyondwords helper scripts."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOD = ROOT / ".agents/skills/beyondwords/modules/beyondwords"

def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, MOD / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

royalty = load("bw_royalty", "beyondwords-publisher/scripts/bw_royalty.py")
geo = load("bw_cover_geo", "beyondwords-publisher/scripts/bw_cover_geo.py")
geo2 = load("bw_cover_geo_v", "beyondwords-validator/scripts/bw_cover_geo.py")
niche = load("bw_niche", "beyondwords-research/scripts/bw_niche.py")
tracker = load("bw_tracker", "beyondwords-research/scripts/bw_tracker.py")
lint = load("bw_lint", "beyondwords-writer/scripts/bw_lint.py")
lint2 = load("bw_lint_v", "beyondwords-validator/scripts/bw_lint.py")
bw_io = load("bw_io", "bw_io.py")

class RoyaltyTests(unittest.TestCase):
    def test_print_rejects_invalid(self):
        for price, pages in [(-1, 100), (float("nan"), 100), (9.99, 0), (9.99, True), (9.99, 10.5)]:
            with self.assertRaises(ValueError):
                royalty.print_quote(price, pages)
    def test_print_cliff(self):
        self.assertEqual(royalty.print_quote(9.99, 300)["rate"], 0.60)
        self.assertEqual(royalty.print_quote(8.99, 300)["rate"], 0.50)
    def test_ebook_bad_print_price(self):
        self.assertFalse(royalty.ebook_quote(4.99, 1, print_price=float("nan"))["ok"])
        self.assertFalse(royalty.ebook_quote(4.99, 1, print_price=-5)["ok"])

class CoverGeoTests(unittest.TestCase):
    def test_both_copies_agree_and_validate(self):
        for module in (geo, geo2):
            self.assertEqual(module.wrap_spec(200, " White ", 6, 9)["spineWidth"], 0.4504)
            for args in [(0, "white", 6, 9), (True, "white", 6, 9),
                         (200, "white", float("nan"), 9), (200, "white", -6, 9)]:
                with self.assertRaises(ValueError):
                    module.wrap_spec(*args)

class NicheTests(unittest.TestCase):
    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            niche.score_niche("x", {"asin": "A"})
        result = niche.score_niche("x", [{"asin": ["unhashable"]}, {"asin": " A "}, {"asin": "A"}])
        self.assertEqual(result["evaluatedCount"], 1)
        self.assertEqual(result["duplicatesRemoved"], 1)

class TrackerTests(unittest.TestCase):
    def test_validation_and_watchlist_tiebreak(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(pathlib.Path(tmp) / "t.db")
            with self.assertRaises(ValueError):
                tracker.insert_snapshot(db, "A", {"bsr": -1})
            with self.assertRaises(ValueError):
                tracker.insert_snapshot(db, "A", {"price": float("inf")})
            with self.assertRaises(ValueError):
                tracker.insert_snapshot(db, " ", {"bsr": 1})
            tracker.insert_snapshot(db, "A", {"bsr": 0, "price": 1.0, "reviews": 0})
            tracker.insert_snapshot(db, "A", {"bsr": 5, "price": 2.0, "reviews": 1})
            watch = tracker.watchlist(db)["watchlist"]
            self.assertEqual(len(watch), 1)
            self.assertEqual(watch[0]["latestBsr"], 5)
            report = tracker.trend_report(db)["asins"][0]
            self.assertEqual(report["bsrChange"], 5)

class LintTests(unittest.TestCase):
    def test_both_copies(self):
        for module in (lint, lint2):
            report = module.lint_one("c", "Moreover, delve into this. " * 3)
            # "delve" must not double-count inside "delve into".
            self.assertIn("delve into", report["stockPhrases"])
            self.assertNotIn("delve", report["stockPhrases"])
            self.assertEqual(module.lint_one("empty", "")["wordCount"], 0)
            self.assertLessEqual(report["dialogueRatio"], 1)
            self.assertLessEqual(report["passiveShare"], 1)
            self.assertIn("café", module.tokenize("Café naïve"))

class IoTests(unittest.TestCase):
    def test_write_new_exclusive_and_parent_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "a.bin"
            bw_io.write_new(target, b"data")
            self.assertEqual(target.read_bytes(), b"data")
            with self.assertRaises(FileExistsError):
                bw_io.write_new(target, b"again")
            with self.assertRaises(FileNotFoundError):
                bw_io.write_new(pathlib.Path(tmp) / "nope" / "a.bin", b"x")

if __name__ == "__main__":
    unittest.main()
