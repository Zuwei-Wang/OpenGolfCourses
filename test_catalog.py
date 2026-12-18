import unittest
from copy import deepcopy

from pathlib import Path
from tempfile import TemporaryDirectory

from catalog import DETAIL_SQL_BUDGET, VALIDATORS, check_detail_size, rated_tees, read


class ValidationTest(unittest.TestCase):
    def test_detail_sql_budget(self):
        club = dict(id="demo", reviewed="2026-01-01")
        routes = [dict(name="海'湾"), dict(name="")]
        statement = """INSERT INTO details VALUES ('demo','{"id":"demo","routes":[{"name":"海''湾"},{"name":""}],"updatedAt":"2026-01-01"}');"""
        routes[1]["name"] = "x" * (DETAIL_SQL_BUDGET - len(statement.encode()))
        check_detail_size(club, routes)
        routes[1]["name"] += "x"
        with self.assertRaisesRegex(ValueError, "demo: detail INSERT needs 90001 bytes"):
            check_detail_size(club, routes)

    def test_ambiguous_json(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "route.json"
            for data, message in [('{"tees":[{"id":"red","id":"blue"}]}', "duplicate JSON key id"),
                                  ('{"courseRating":NaN}', "invalid number NaN")]:
                path.write_text(data, encoding="utf8")
                with self.assertRaisesRegex(ValueError, message):
                    read(path, "route")

    def setUp(self):
        self.rating = dict(group="women", courseRating=34.1, slopeRating=111)
        self.tee = dict(id="blue", name="Blue", yards=[150]*9, ratings=[],
                        nineHoleRatings=[self.rating])
        self.route = dict(id="test", name="Nine", pars=[3]*9,
                          strokeIndex=list(range(1,10)), tees=[self.tee])

    def test_required_fields_and_private_notes(self):
        VALIDATORS["route"].validate(self.route)
        for key in self.route:
            self.assertFalse(VALIDATORS["route"].is_valid(
                {k:v for k,v in self.route.items() if k != key}))
        self.assertFalse(VALIDATORS["route"].is_valid(dict(self.route, verification={})))

    def test_no_inferred_ratings(self):
        self.assertEqual(len(list(rated_tees(self.route))),1)
        for field, value in [("strokeIndex",[]), ("tees",[dict(self.tee,yards=[None]*9)])]:
            self.assertFalse(list(rated_tees(dict(self.route, **{field:value}))))
        self.rating["segment"]="front9"
        self.assertFalse(list(rated_tees(self.route)))
        self.rating.pop("segment")
        self.rating.pop("group")
        self.assertFalse(list(rated_tees(self.route)))

    def test_invalid_cards(self):
        for key, value in [("strokeIndex",[1]*9),("tees",[self.tee,deepcopy(self.tee)]),
                           ("tees",[dict(self.tee,yards=[50])])]:
            with self.assertRaises(ValueError):
                list(rated_tees(dict(self.route, **{key:value})))
        self.rating["slopeRating"]=156
        self.assertFalse(VALIDATORS["route"].is_valid(self.route))

    def test_per_tee_overrides_and_groups(self):
        self.route["strokeIndex"] = []
        self.tee.update(pars=[4]*9, strokeIndex=list(range(9, 0, -1)))
        self.tee["ratings"] = [dict(self.rating, group="men")]
        tees = list(rated_tees(self.route))
        self.assertEqual([t["group"] for t in tees], ["men", "women"])
        self.assertEqual(tees[0]["holes"][0], dict(number=1, par=4, yards=150, strokeIndex=9))
        self.tee["ratings"].append(self.rating)
        with self.assertRaisesRegex(ValueError, "duplicate tee/group"):
            list(rated_tees(self.route))


class StrokeIndex18Test(unittest.TestCase):
    def setUp(self):
        self.rating = dict(group="men", courseRating=34.1, slopeRating=111)
        self.tee = dict(id="blue", name="Blue", yards=[150]*9, ratings=[],
                        nineHoleRatings=[self.rating])
        self.route = dict(id="test", name="Nine", pars=[3]*9,
                          strokeIndex=[], tees=[self.tee])
        self.si18 = [1,5,9,13,17,3,7,11,15,2,6,10,14,18,4,8,12,16]

    def test_route_level_inherited(self):
        self.route["strokeIndex"] = list(range(1,10))
        self.route["strokeIndex18"] = self.si18
        VALIDATORS["route"].validate(self.route)
        tees = list(rated_tees(self.route))
        self.assertEqual(tees[0]["strokeIndex18"], self.si18)

    def test_tee_override_independent(self):
        self.route["strokeIndex"] = list(range(1,10))
        self.route["strokeIndex18"] = self.si18
        self.tee["strokeIndex18"] = list(reversed(self.si18))
        tees = list(rated_tees(self.route))
        self.assertEqual(tees[0]["strokeIndex18"], list(reversed(self.si18)))

    def test_si18_alone_does_not_make_rated(self):
        self.route["strokeIndex18"] = self.si18
        self.assertFalse(list(rated_tees(self.route)))

    def test_invalid_si18(self):
        for value in [self.si18[:17], [1]*18, list(range(1,19))+[1]]:
            route = dict(self.route, strokeIndex18=value)
            self.assertFalse(VALIDATORS["route"].is_valid(route))
        self.route["pars"] = [3]*18
        self.route["strokeIndex"] = list(range(1,19))
        self.route["strokeIndex18"] = self.si18
        self.tee["yards"] = [150]*18
        with self.assertRaisesRegex(ValueError, "invalid strokeIndex18"):
            list(rated_tees(self.route))
