"""Reconcile the report with the raw JSON, independent of the catalog traversal."""
import json
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from catalog import catalog, location_kind
from scripts.postcodes import postcode


class CoverageTest(unittest.TestCase):
    def test_location_priority(self):
        cache = {"LS28 8NT": [53.8, -1.6], "BT10 0NF": [54.5, -5.9]}
        club = dict(code="gb", address="Test, LS28 8NT")
        self.assertEqual(location_kind(club, cache), "postcode")
        self.assertEqual(location_kind(dict(club, code="us"), cache), "unmapped")
        self.assertEqual(location_kind(dict(club, address="BT10 0NF"), cache), "unmapped")
        self.assertEqual(location_kind(dict(club, location={}), cache), "club")

    def test_source_coverage(self):
        cache = json.loads(Path("gb-postcodes.json").read_text(encoding="utf8"))
        expected = defaultdict(Counter)
        rated_clubs = defaultdict(set)
        for path in Path("data").rglob("*.json"):
            if path.name == "regions.json":
                continue
            item = json.loads(path.read_text(encoding="utf8"))
            code = path.parts[1]
            counts = expected[code]
            if path.name == "club.json":
                counts["clubs"] += 1
                if "location" in item:
                    counts["club"] += 1
                elif code == "gb" and postcode(item["address"]) in cache:
                    counts["postcode"] += 1
                else:
                    counts["unmapped"] += 1
                continue

            counts["routes"] += 1
            options = 0
            for tee in item["tees"]:
                if None in tee["yards"] or not tee.get("strokeIndex", item["strokeIndex"]):
                    continue
                ratings = list(tee["ratings"])
                if len(item["pars"]) == 9:
                    ratings.extend(tee.get("nineHoleRatings", []))
                options += sum("group" in r and "segment" not in r for r in ratings)
            if options:
                counts["rated_tees"] += options
                counts["rated_routes"] += 1
                rated_clubs[code].add(path.parent)
        for code, counts in expected.items():
            counts["rated_clubs"] = len(rated_clubs[code])
        self.assertEqual(catalog(), expected)
