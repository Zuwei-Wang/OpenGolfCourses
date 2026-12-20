"""Reconcile the report with the raw JSON, independent of the catalog traversal."""
import io
import json
from contextlib import redirect_stdout
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from catalog import catalog, coverage, location_kind
from scripts.catalog_stats import count_route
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
            counts["indexed"] += bool(item["strokeIndex"]) or all("strokeIndex" in t for t in item["tees"])
            if len(item["pars"]) == 9:
                counts["nines"] += 1
                counts["twice"] += "strokeIndex18" in item or all("strokeIndex18" in t for t in item["tees"])
            options = 0
            for tee in item["tees"]:
                counts["tees"] += 1
                counts["yards"] += all(tee["yards"])
                for field in ("ratings", "nineHoleRatings"):
                    for rating in tee.get(field, []):
                        counts["ratings"] += 1
                        counts["groups"] += "group" in rating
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

    def test_weighted_percentages_and_empty_denominator(self):
        with redirect_stdout(io.StringIO()) as output:
            coverage({"aa": Counter(clubs=1, routes=2, rated_clubs=1),
                      "bb": Counter(clubs=3, routes=4)})
        self.assertIn("| Total | 4 | 6 | 25.0% (1/4) | 0.0% (0/6) | — |", output.getvalue())

    def test_overrides_and_physical_tees(self):
        nine = list(range(1, 10))
        white = dict(id="w", name="White", yards=[120]*9, strokeIndex=nine,
                     strokeIndex18=list(range(1, 19)), ratings=[{"group": "men"}, {"group": "women"}])
        red = dict(id="r", name="Red", yards=[None]*9, ratings=[], nineHoleRatings=[{}])
        route = dict(pars=[3]*9, strokeIndex=[], tees=[white, red])
        counts = Counter()
        self.assertTrue(count_route(counts, route))
        self.assertEqual(counts, Counter(routes=1, rated_routes=1, rated_tees=2, tees=2, yards=1,
                                         ratings=3, groups=2, nines=1, indexed=0, twice=0))
        red.update(strokeIndex=nine, strokeIndex18=list(range(1, 19)))
        count_route(counts, route)
        self.assertEqual((counts["indexed"], counts["twice"]), (1, 1))
