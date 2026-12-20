import unittest
from copy import deepcopy
from pathlib import Path

from scripts.check_contribution import Club, check_club, check_cross

PERMISSION = (
    "Factual data compiled from the club's published information and "
    "cross-checked against public golf databases (see sources; reviewed "
    "2026-12-20). Values are individual facts; no third-party compilation, "
    "text, rankings or artwork is reproduced, and no third-party database "
    "right is licensed by this record. Compilation contributed under "
    "CC BY 4.0 for the rights the contributor controls."
)
PARS = [4, 3, 4, 4, 5, 4, 3, 5, 4, 4, 5, 4, 4, 4, 4, 3, 4, 4]
YARDS = [324, 147, 332, 392, 499, 350, 216, 556, 418,
         405, 532, 302, 332, 414, 372, 173, 425, 425]
SI = [12, 18, 16, 2, 8, 14, 10, 4, 6, 7, 1, 17, 15, 3, 5, 13, 9, 11]


def make_club(club_id="gb-demo", name="Demo Golf Club", code="gb",
              region="eng", city="Demo", address="1 Demo Road, Demo, DE1 1AA",
              location=(53.6, -1.5), routes=None, **overrides):
    club = {
        "id": club_id, "name": name, "address": address,
        "reviewed": "2026-12-20",
        "sources": ["https://example.com/scorecard",
                    "https://example.org/demo"],
        "code": code, "region": region, "city": {"en": city},
        "cityId": city.casefold(), "permission": PERMISSION,
    }
    if location:
        club["location"] = {"latitude": location[0], "longitude": location[1]}
        club["locationSource"] = "https://example.com/contact"
    club.update(overrides)
    folder = Path("data") / code / region / club["cityId"] / club_id
    if routes is None:
        routes = [make_route(club_id + "-main")]
    return Club(folder, club,
                [(folder / (r["id"] + ".json"), r) for r in routes])


def make_route(route_id="gb-demo-main", name="Main", pars=None, tees=None,
               **overrides):
    route = {
        "id": route_id, "name": name, "pars": pars or list(PARS),
        "strokeIndex": list(SI),
        "tees": tees or [{
            "id": "white", "name": "White", "yards": list(YARDS),
            "ratings": [{"group": "men", "courseRating": 71.8,
                         "slopeRating": 129,
                         "source": "https://example.com/scorecard"}],
        }],
    }
    route.update(overrides)
    return route


def categories(findings):
    return {f.category for f in findings}


class SingleClubTest(unittest.TestCase):
    def test_clean_club_has_no_warnings_or_errors(self):
        findings = check_club(make_club())
        self.assertEqual([f for f in findings if f.severity != "info"], [])

    def test_schema_and_identity_errors(self):
        record = make_club()
        record.club["sources"] = []
        record.routes[0][1]["id"] = "other"
        findings = check_club(record)
        self.assertIn("schema", categories(findings))
        self.assertIn("path-identity", categories(findings))

    def test_future_review_date(self):
        findings = check_club(make_club(reviewed="2999-01-01"))
        self.assertIn("reviewed-future", categories(findings))

    def test_locality_only_address_and_thin_sources(self):
        record = make_club(address="Demo, Japan", code="jp", region="13",
                           location=(35.7, 139.7),
                           sources=["https://en.wikipedia.org/wiki/Demo"])
        found = categories(check_club(record))
        self.assertIn("address-thin", found)
        self.assertIn("source-thin", found)

    def test_unsupported_permission_claim(self):
        record = make_club(
            permission="Redistribution confirmed by the club. CC BY 4.0 " * 3)
        self.assertIn("permission-claim", categories(check_club(record)))
        owner = make_club(
            permission="Public redistribution of factual data confirmed "
                       "by catalog owner, 2026-12-16")
        self.assertNotIn("permission-claim", categories(check_club(owner)))
        self.assertNotIn("permission-thin", categories(check_club(owner)))

    def test_osm_coordinates_need_odbl_sentence(self):
        record = make_club(
            locationSource="https://www.openstreetmap.org/way/1")
        self.assertIn("permission-claim", categories(check_club(record)))

    def test_coordinates_outside_country_and_swapped(self):
        # A Welsh club pinned on the south coast of England is inside GB;
        # a Japanese club pinned in Britain is not inside JP.
        record = make_club(code="jp", region="13", city="Demo",
                           address="1 Demo, Demo, Japan",
                           location=(53.6, -1.5))
        findings = [f for f in check_club(record)
                    if f.category == "coordinate-country"]
        self.assertEqual(findings[0].severity, "error")
        swapped = make_club(location=(-1.5, 53.6))
        findings = [f for f in check_club(swapped)
                    if f.category == "coordinate-country"]
        self.assertIn("swapped", findings[0].message)

    def test_stroke_index_must_be_permutation(self):
        route = make_route(strokeIndex=[1] * 18)
        self.assertIn("stroke-index",
                      categories(check_club(make_club(routes=[route]))))

    def test_derived_stroke_index18_is_flagged_for_citation(self):
        si9 = [5, 1, 7, 3, 9, 2, 8, 4, 6]
        si18 = [2 * s - 1 for s in si9] + [2 * s for s in si9]
        route = make_route(pars=[4] * 9, strokeIndex=si9,
                           strokeIndex18=si18,
                           tees=[{"id": "white", "name": "White",
                                  "yards": YARDS[:9], "ratings": []}])
        self.assertIn("stroke-index18-derived",
                      categories(check_club(make_club(routes=[route]))))
        route["strokeIndex18"] = si18[:17]
        self.assertIn("stroke-index",
                      categories(check_club(make_club(routes=[route]))))

    def test_metres_stored_as_yards(self):
        metres = [round(y * 0.9144) for y in YARDS]
        tee = {"id": "white", "name": "White", "yards": metres,
               "ratings": [{"group": "men", "courseRating": 73.5,
                            "slopeRating": 140}]}
        findings = check_club(make_club(routes=[make_route(tees=[tee])]))
        mismatch = [f for f in findings
                    if f.category == "rating-yardage-mismatch"]
        self.assertTrue(mismatch)
        self.assertIn("metres", mismatch[0].message)

    def test_yardage_outside_par_range(self):
        yards = list(YARDS)
        yards[0] = 90  # par 4
        tee = {"id": "white", "name": "White", "yards": yards, "ratings": []}
        self.assertIn("yardage-range", categories(
            check_club(make_club(routes=[make_route(tees=[tee])]))))

    def test_ungrouped_and_duplicate_ratings(self):
        tee = {"id": "white", "name": "White", "yards": list(YARDS),
               "ratings": [{"courseRating": 71.8, "slopeRating": 129},
                           {"group": "men", "courseRating": 71.8,
                            "slopeRating": 129},
                           {"group": "men", "courseRating": 70.0,
                            "slopeRating": 120}]}
        found = categories(check_club(make_club(routes=[make_route(tees=[tee])])))
        self.assertIn("rating-group-missing", found)
        self.assertIn("rating-duplicate", found)

    def test_identical_men_women_ratings(self):
        tee = {"id": "red", "name": "Red", "yards": list(YARDS),
               "ratings": [{"group": "men", "courseRating": 70.1,
                            "slopeRating": 125},
                           {"group": "women", "courseRating": 70.1,
                            "slopeRating": 125}]}
        self.assertIn("rating-duplicate", categories(
            check_club(make_club(routes=[make_route(tees=[tee])]))))

    def test_women_route_with_only_mens_rating(self):
        route = make_route(name="Women")
        self.assertIn("tee-name-group-mismatch",
                      categories(check_club(make_club(routes=[route]))))

    def test_womens_tee_name_is_not_mens(self):
        tee = {"id": "womens-blue", "name": "Women's Blue",
               "yards": list(YARDS),
               "ratings": [{"group": "women", "courseRating": 73.0,
                            "slopeRating": 130}]}
        findings = check_club(make_club(routes=[make_route(tees=[tee])]))
        self.assertNotIn("tee-name-group-mismatch", categories(findings))

    def test_women_inheriting_mens_card(self):
        men = {"id": "yellow", "name": "Yellow", "yards": list(YARDS),
               "ratings": [{"group": "men", "courseRating": 70.1,
                            "slopeRating": 125}]}
        women = {"id": "yellow-ladies", "name": "Yellow Ladies",
                 "yards": list(YARDS),
                 "ratings": [{"group": "women", "courseRating": 73.4,
                              "slopeRating": 131}]}
        route = make_route(tees=[men, women])
        self.assertIn("women-men-inherit",
                      categories(check_club(make_club(routes=[route]))))


class CrossClubTest(unittest.TestCase):
    def test_identical_scorecard_at_another_club(self):
        # The East Hill / Eastwood failure: a whole card copied across.
        east_hill = make_club("jp-east-hill", "East Hill", code="jp",
                              region="22", city="Demo",
                              address="1 Demo, Demo, Japan",
                              location=(34.9, 138.4))
        eastwood = make_club("jp-eastwood", "Eastwood", code="jp",
                             region="22", city="Demo",
                             address="2 Demo, Demo, Japan",
                             location=(34.8, 138.3))
        findings = check_cross([east_hill, eastwood])
        self.assertIn("identical-scorecard", categories(findings))

    def test_near_identical_scorecard(self):
        other_yards = list(YARDS)
        other_yards[3] += 4
        other = make_club("gb-other", "Other Golf Club",
                          address="9 Other Road, Demo, DE1 9ZZ",
                          location=(53.9, -1.2),
                          routes=[make_route(
                              "gb-other-main",
                              tees=[{"id": "white", "name": "White",
                                     "yards": other_yards, "ratings": []}])])
        findings = check_cross([make_club(), other])
        self.assertIn("near-identical-scorecard", categories(findings))

    def test_duplicate_name_address_and_pin(self):
        a = make_club("gb-astbury", "Astbury Golf Club")
        b = make_club("gb-the-astbury", "The Astbury Golf Club",
                      routes=[make_route(
                          "gb-the-astbury-main",
                          tees=[{"id": "white", "name": "White",
                                 "yards": [y + 30 for y in YARDS],
                                 "ratings": []}])])
        found = categories(check_cross([a, b]))
        self.assertIn("duplicate-name", found)
        self.assertIn("duplicate-address", found)
        self.assertIn("duplicate-location", found)

    def test_focus_limits_cross_findings(self):
        a = make_club("gb-a", "A Golf Club")
        b = make_club("gb-b", "B Golf Club",
                      address="9 Other Road, Demo, DE1 9ZZ",
                      location=(54.5, -1.2))
        c = make_club("gb-c", "C Golf Club",
                      address="8 Other Road, Demo, DE1 8ZZ",
                      location=(54.6, -1.3))
        # a and b share a scorecard; c shares it too but is out of focus
        # only if the finding does not involve a focused club.
        findings = check_cross([a, b, c], focus_ids={"gb-c"})
        self.assertTrue(all("gb-c" in f.message or f.club_id == "gb-c"
                            for f in findings
                            if f.category == "identical-scorecard"))

    def test_region_outlier(self):
        clubs = []
        for i in range(21):
            yards = [y + i * 7 for y in YARDS]
            clubs.append(make_club(
                f"gb-club-{i}", f"Club {i} Golf Club", city=f"Town{i}",
                address=f"{i} Road, Town{i}, DE1 1AA",
                location=(53.6 + i * 0.01, -1.5),
                routes=[make_route(f"gb-club-{i}-main",
                                   tees=[{"id": "white", "name": "White",
                                          "yards": yards, "ratings": []}])]))
        clubs.append(make_club(
            "gb-faraway", "Faraway Golf Club", city="Faraway",
            address="1 Road, Faraway, DE1 1AA", location=(58.6, -5.0),
            routes=[make_route("gb-faraway-main",
                               tees=[{"id": "white", "name": "White",
                                      "yards": [y + 500 for y in YARDS],
                                      "ratings": []}])]))
        findings = check_cross(clubs, focus_ids={"gb-faraway"})
        self.assertIn("coordinate-region-outlier", categories(findings))

    def test_duplicate_ids(self):
        a = make_club()
        b = deepcopy(a)
        self.assertIn("duplicate-id", categories(check_cross([a, b])))


if __name__ == "__main__":
    unittest.main()
