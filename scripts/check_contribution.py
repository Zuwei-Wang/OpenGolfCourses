#!/usr/bin/env python3
"""Pre-submit checks for course-data contributions.

`python catalog.py` proves the catalog is well-formed. This script looks for
the mistakes a schema cannot see, most of them learned from real review
rounds: another club's scorecard pasted in, metres stored as yards, a rating
copied from a neighbouring club, women's pars inherited from the men's tee,
coordinates in the wrong country, a duplicate club under a variant name, an
address that is only a locality, or a permission statement claiming more
than the sources support.

Usage (from the repository root):

    python scripts/check_contribution.py            # clubs changed vs origin/main
    python scripts/check_contribution.py --strict   # warnings also fail
    python scripts/check_contribution.py --all      # audit the whole catalog
    python scripts/check_contribution.py --club gb-wakefield
    python scripts/check_contribution.py --base HEAD~1 --json

Changed mode is the pre-submit gate: findings on changed clubs are reported,
findings that already existed on the base ref are downgraded to "info" so a
contributor is not blamed for pre-existing gaps, and cross-club checks
(duplicates, identical scorecards) run against the whole catalog. Errors
fail the command; warnings fail only with --strict. Audit mode (--all)
reports counts for the existing catalog and never edits anything.

A clean run does not verify a source. Open the pages you cite; a search
excerpt is not evidence (see AGENTS.md).
"""
import argparse
import json
import math
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

ERROR, WARNING, INFO = "error", "warning", "info"

# Approximate country bounding boxes: (min_lat, max_lat, min_lon, max_lon).
# Deliberately generous; they catch wrong-country / swapped coordinates, not
# border disputes. Add a box when a new country gets its first clubs.
COUNTRY_BOXES = {
    "gb": [(49.8, 60.9, -8.7, 1.9)],
    "ie": [(51.4, 55.4, -10.6, -5.9)],
    "jp": [(24.0, 45.6, 122.9, 146.0)],
    "kr": [(33.1, 38.7, 124.5, 130.0)],
    "cn": [(18.0, 53.6, 73.5, 135.1)],
    "us": [(18.0, 72.0, -172.0, -66.0)],
    "ca": [(41.7, 83.2, -141.1, -52.6)],
    "au": [(-43.7, -10.7, 112.9, 153.7)],
    "nz": [(-47.3, -34.4, 166.4, 178.6)],
    "de": [(47.2, 55.1, 5.8, 15.1)],
    "fr": [(41.3, 51.2, -5.2, 9.6), (21.1, 21.2, 55.2, 55.9)],
    "es": [(35.9, 43.9, -9.4, 3.4), (27.6, 29.5, -18.2, -13.3)],
    "it": [(35.5, 47.1, 6.6, 18.6)],
    "pt": [(36.9, 42.2, -9.6, -6.2), (32.6, 33.1, -17.3, -16.2),
           (36.9, 39.8, -31.3, -25.0)],
    "nl": [(50.7, 53.6, 3.3, 7.3)],
    "be": [(49.5, 51.5, 2.5, 6.5)],
    "ch": [(45.8, 47.9, 5.9, 10.5)],
    "at": [(46.4, 49.1, 9.5, 17.2)],
    "se": [(55.3, 69.1, 10.9, 24.2)],
    "no": [(57.9, 71.2, 4.6, 31.2)],
    "dk": [(54.5, 57.8, 8.0, 15.2)],
    "fi": [(59.8, 70.1, 19.1, 31.6)],
    "za": [(-35.0, -22.1, 16.4, 33.0)],
    "ae": [(22.6, 26.3, 51.5, 56.4)],
    "th": [(5.6, 20.5, 97.3, 105.7)],
    "my": [(0.8, 7.4, 99.6, 119.3)],
    "sg": [(1.2, 1.5, 103.6, 104.1)],
    "id": [(-11.0, 6.1, 95.0, 141.1)],
    "ph": [(4.6, 21.2, 116.9, 126.6)],
    "vn": [(8.6, 23.4, 102.1, 109.5)],
    "in": [(6.7, 35.7, 68.1, 97.4)],
    "br": [(-33.8, 5.3, -73.9, -34.8)],
    "mx": [(14.5, 32.7, -118.5, -86.7)],
    "ar": [(-55.1, -21.8, -73.6, -53.6)],
    "cl": [(-56.0, -17.5, -75.7, -66.4)],
}

# Plausible per-hole yardage by par. Wide on purpose: short par 5s from
# forward tees and long par 3s exist. Outside means "recheck the card",
# not "impossible".
PAR_YARDS = {3: (40, 340), 4: (150, 580), 5: (280, 750), 6: (400, 850)}

GENERIC_NAME_WORDS = {
    "golf", "club", "course", "courses", "country", "resort", "links",
    "the", "and", "of", "at", "gc", "cc", "g", "c",
}
WOMEN_WORDS = re.compile(r"\b(women|woman|ladies|lady|female)\b")
MEN_WORDS = re.compile(r"\b(men|man|gents|gentlemen|male)\b")


@dataclass
class Finding:
    severity: str
    category: str
    club_id: str
    message: str
    path: str = ""

    def key(self):
        return (self.category, self.club_id, self.message)


@dataclass
class Club:
    folder: Path
    club: dict
    routes: list = field(default_factory=list)  # [(path, route dict)]

    @property
    def id(self):
        return self.club.get("id", self.folder.name)

    @property
    def code(self):
        return self.club.get("code", "")


def load_json(path, findings, club_id=""):
    """Parse JSON, rejecting duplicate keys like catalog.py does."""
    def unique(pairs):
        values = {}
        for key, item in pairs:
            if key in values:
                raise ValueError(f"duplicate JSON key {key}")
            values[key] = item
        return values

    try:
        return json.loads(Path(path).read_text(encoding="utf8"),
                          object_pairs_hook=unique,
                          parse_constant=lambda t: (_ for _ in ()).throw(
                              ValueError(f"invalid number {t}")))
    except (OSError, ValueError) as error:
        findings.append(Finding(ERROR, "schema", club_id,
                                f"{path}: {error}", str(path)))
        return None


def validators():
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return None
    schema = json.loads((ROOT / "schema" / "catalog.json").read_text("utf8"))
    return {
        key: Draft202012Validator(
            {"$defs": schema["$defs"], "$ref": "#/$defs/" + key},
            format_checker=FormatChecker())
        for key in ("club", "route")
    }


VALIDATORS = validators()


def load_catalog(data_dir=DATA):
    """Return (clubs, findings). Unreadable files become schema findings."""
    clubs, findings = [], []
    for club_path in sorted(Path(data_dir).glob("*/*/*/*/club.json")):
        club = load_json(club_path, findings, club_path.parent.name)
        if club is None:
            continue
        record = Club(club_path.parent, club)
        for route_path in sorted(club_path.parent.glob("*.json")):
            if route_path.name == "club.json":
                continue
            route = load_json(route_path, findings, record.id)
            if route is not None:
                record.routes.append((route_path, route))
        clubs.append(record)
    return clubs, findings


def haversine_km(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(h))


def location(club):
    loc = club.club.get("location")
    if loc:
        return loc["latitude"], loc["longitude"]
    return None


def normalize_name(name):
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore")
    words = re.findall(r"[a-z0-9]+", text.decode().casefold())
    return [w for w in words if w not in GENERIC_NAME_WORDS]


def predicted_rating(par, yards, group, slope=113):
    """Rough course-rating expectation, fitted on the current catalog.

    Only used to flag ratings that disagree with the yardage on the same
    tee (a copied rating, or metres stored as yards, which understates
    length by about 9% and the expectation by roughly two strokes).
    Difficulty and altitude move real ratings, so the caller thresholds
    at about the catalog's 99.5th percentile residual.
    """
    if group == "women":
        return 37.15 + 0.00415 * yards + 0.114 * slope - 0.032 * par
    return 46.64 + 0.00392 * yards + 0.066 * slope - 0.128 * par


def check_club(record, today=None):
    """All single-club checks. Cross-club checks live in check_cross()."""
    today = today or date.today()
    club, out = record.club, []

    def add(severity, category, message, path=""):
        out.append(Finding(severity, category, record.id, message, path))

    if VALIDATORS:
        error = next(VALIDATORS["club"].iter_errors(club), None)
        if error:
            add(ERROR, "schema", f"club.json {error.json_path}: {error.message}")
    parts = record.folder.parts
    if len(parts) >= 4:
        code, region, city_id, folder_id = parts[-4:]
        expected = (club.get("code"), club.get("region"),
                    club.get("cityId"), club.get("id"))
        if (code, region, city_id, folder_id) != expected:
            add(ERROR, "path-identity",
                f"path {code}/{region}/{city_id}/{folder_id} disagrees with "
                f"club.json code/region/cityId/id {expected}")
    if not record.routes:
        add(ERROR, "path-identity", "club folder has no route files")

    reviewed = club.get("reviewed", "")
    try:
        if date.fromisoformat(reviewed) > today:
            add(ERROR, "reviewed-future",
                f"reviewed {reviewed} is in the future; record the actual "
                "verification date")
    except ValueError:
        add(ERROR, "schema", f"reviewed {reviewed!r} is not YYYY-MM-DD")

    address = club.get("address", "")
    if len(address) < 25 or not any(ch.isdigit() for ch in address):
        add(WARNING, "address-thin",
            f"address {address!r} looks locality-only; record the public "
            "street address/postcode from a source you opened")
    city_en = (club.get("city") or {}).get("en", "")
    if city_en and normalize_name(city_en) and not any(
            word in address.casefold() for word in normalize_name(city_en)):
        add(INFO, "address-city-mismatch",
            f"city {city_en!r} does not appear in address {address!r}; "
            "check for another club's address or a wrong cityId")

    sources = club.get("sources", [])
    if len(sources) == 1:
        add(WARNING, "source-thin",
            "only one source; cross-check scorecard and address against a "
            "second public source")
    if sources and all("wikipedia.org" in s for s in sources):
        add(WARNING, "source-thin",
            "Wikipedia is the only source; it cannot support scorecard, "
            "rating or permission statements")
    permission = club.get("permission", "")
    owner_confirmed = "confirmed by catalog owner" in permission
    if (len(permission) < 80 or "CC BY" not in permission) \
            and not owner_confirmed:
        add(WARNING, "permission-thin",
            "permission statement is short or omits the CC BY 4.0 basis; "
            "use the honest wording in AGENTS.md")
    if not owner_confirmed and re.search(
            r"\b(confirmed|granted|authori[sz]ed)\b", permission, re.I):
        add(WARNING, "permission-claim",
            "permission claims third-party confirmation; keep only if they "
            "actually confirmed redistribution, otherwise use the standard "
            "compiled-facts wording in AGENTS.md")
    if "openstreetmap" in (club.get("locationSource") or "") \
            and "ODbL" not in permission:
        add(WARNING, "permission-claim",
            "coordinates come from OpenStreetMap but permission omits the "
            "ODbL sentence")

    point = location(record)
    if point:
        boxes = COUNTRY_BOXES.get(record.code)
        if boxes is None:
            add(INFO, "coordinate-country",
                f"no bounding box for country {record.code!r}; add one to "
                "COUNTRY_BOXES in scripts/check_contribution.py")
        elif not any(lo <= point[0] <= hi and lo2 <= point[1] <= hi2
                     for lo, hi, lo2, hi2 in boxes):
            swapped = (point[1], point[0])
            hint = (" (lat/lon look swapped)" if any(
                lo <= swapped[0] <= hi and lo2 <= swapped[1] <= hi2
                for lo, hi, lo2, hi2 in boxes) else "")
            add(ERROR, "coordinate-country",
                f"coordinates {point} are outside {record.code}{hint}; "
                "check for a same-name club elsewhere")

    for path, route in record.routes:
        check_route(record, path, route, add)
    for category, noun in (("rating-source-missing", "ratings without a "
                            "per-rating source URL"),
                           ("rating-range", "integer course ratings")):
        noisy = [f for f in out if f.category == category
                 and f.severity == INFO]
        if len(noisy) > 1:
            out = [f for f in out if f not in noisy]
            add(INFO, category,
                f"{len(noisy)} {noun}; club sources must cover them, and "
                "an integer must be a WHS rating, not an SSS")
    return out


def check_route(record, path, route, add):
    name = path.name if isinstance(path, Path) else str(path)
    if VALIDATORS:
        error = next(VALIDATORS["route"].iter_errors(route), None)
        if error:
            add(ERROR, "schema", f"{name} {error.json_path}: {error.message}", name)
            if not all(k in route for k in ("pars", "strokeIndex", "tees")):
                return
    pars, n = route["pars"], len(route["pars"])
    if isinstance(path, Path) and route["id"] != path.stem:
        add(ERROR, "path-identity",
            f"{name}: route id {route['id']!r} != file name", name)

    def permutation(values, size):
        return sorted(values) == list(range(1, size + 1))

    si = route["strokeIndex"]
    if si and not permutation(si, n):
        add(ERROR, "stroke-index",
            f"{name}: strokeIndex is not a permutation of 1..{n}", name)
    for holder, label in [(route, "route")] + \
            [(t, f"tee {t['id']}") for t in route["tees"]]:
        si18 = holder.get("strokeIndex18")
        if si18 is None:
            continue
        if n != 9 or not permutation(si18, 18):
            add(ERROR, "stroke-index",
                f"{name} {label}: strokeIndex18 must be a 1..18 permutation "
                "on a nine-hole route", name)
        elif all(abs(si18[i] - si18[i + 9]) == 1 for i in range(9)):
            add(INFO, "stroke-index18-derived",
                f"{name} {label}: strokeIndex18 pairs differ by exactly 1 "
                "on every hole, the shape of a derived 2*SI-1/2*SI "
                "allocation; keep only with a published two-loop card "
                "cited in the PR, otherwise omit it", name)

    par_total = sum(pars)
    if n == 18 and not 54 <= par_total <= 78 or \
            n == 9 and not 27 <= par_total <= 40:
        add(WARNING, "par-total",
            f"{name}: par total {par_total} over {n} holes is unusual; "
            "recheck the card", name)

    route_words = route["name"].casefold()
    tee_ids = set()
    for tee in route["tees"]:
        if tee["id"] in tee_ids:
            add(ERROR, "duplicate-id", f"{name}: duplicate tee id {tee['id']}", name)
        tee_ids.add(tee["id"])
        tee_pars = tee.get("pars", pars)
        if len(tee_pars) != n or len(tee["yards"]) != n:
            add(ERROR, "schema",
                f"{name} tee {tee['id']}: pars/yards length != {n}", name)
            continue
        if "strokeIndex" in tee and not permutation(tee["strokeIndex"], n):
            add(ERROR, "stroke-index",
                f"{name} tee {tee['id']}: strokeIndex override is not a "
                f"permutation of 1..{n}", name)
        for hole, (par, yards) in enumerate(zip(tee_pars, tee["yards"]), 1):
            if yards is None:
                continue
            lo, hi = PAR_YARDS.get(par, (30, 900))
            if not lo <= yards <= hi:
                add(WARNING, "yardage-range",
                    f"{name} tee {tee['id']} hole {hole}: par {par} at "
                    f"{yards} yards is outside {lo}-{hi}; recheck units "
                    "and transcription", name)
        check_ratings(record, name, route, tee, tee_pars, add)
        tee_words = tee["name"].casefold()
        groups = {r.get("group") for r in tee["ratings"]}
        if WOMEN_WORDS.search(tee_words) and groups == {"men"}:
            add(WARNING, "tee-name-group-mismatch",
                f"{name} tee {tee['id']} is named for women but carries "
                "only a men's rating", name)
        if MEN_WORDS.search(tee_words) and groups == {"women"}:
            add(WARNING, "tee-name-group-mismatch",
                f"{name} tee {tee['id']} is named for men but carries "
                "only a women's rating", name)
    if WOMEN_WORDS.search(route_words) and not any(
            r.get("group") == "women"
            for t in route["tees"] for r in t["ratings"]):
        add(WARNING, "tee-name-group-mismatch",
            f"{name}: route is named for women but no tee carries a "
            "women's rating; check for a men's card under a women's name",
            name)

    # Women's tee silently inheriting the men's card.
    for a in route["tees"]:
        for b in route["tees"]:
            if a["id"] >= b["id"]:
                continue
            groups_a = {r.get("group") for r in a["ratings"]}
            groups_b = {r.get("group") for r in b["ratings"]}
            if not (("women" in groups_a and "men" in groups_b)
                    or ("men" in groups_a and "women" in groups_b)):
                continue
            if a.get("pars", pars) == b.get("pars", pars) \
                    and a.get("strokeIndex", si) == b.get("strokeIndex", si) \
                    and a["yards"] == b["yards"] and None not in a["yards"]:
                add(INFO, "women-men-inherit",
                    f"{name}: tees {a['id']} and {b['id']} carry men's and "
                    "women's ratings on identical pars, stroke index and "
                    "yardages; verify the women's card was not inherited "
                    "from the men's", name)


def check_ratings(record, name, route, tee, tee_pars, add):
    n, par_total = len(tee_pars), sum(tee_pars)
    complete = None not in tee["yards"]
    total_yards = sum(y for y in tee["yards"] if y is not None)
    seen = set()
    by_group = {}
    for field_name in ("ratings", "nineHoleRatings"):
        for rating in tee.get(field_name, []):
            group = rating.get("group")
            cr, slope = rating["courseRating"], rating["slopeRating"]
            label = f"{name} tee {tee['id']} {field_name}"
            if group is None:
                add(WARNING, "rating-group-missing",
                    f"{label}: rating {cr}/{slope} has no men/women group; "
                    "label only from an explicit source, never from tee "
                    "colour", name)
            if "source" not in rating:
                add(INFO, "rating-source-missing",
                    f"{label}: rating {cr}/{slope} has no per-rating source "
                    "URL; the club sources must cover it", name)
            key = (field_name, group, rating.get("segment"))
            if key in seen:
                add(ERROR, "rating-duplicate",
                    f"{label}: duplicate rating for group {group} "
                    f"segment {rating.get('segment')}", name)
            seen.add(key)
            if group:
                by_group.setdefault(field_name, {})[group] = rating
            if float(cr).is_integer():
                add(INFO, "rating-range",
                    f"{label}: courseRating {cr} is an integer; confirm it "
                    "is a WHS rating, not an SSS with an invented slope", name)
            # A nine-hole route may carry an 18-hole (played-twice) rating
            # in ratings and a nine-hole rating in nineHoleRatings.
            nine = field_name == "nineHoleRatings" or cr < 50
            lo, hi = (20, 50) if nine else (50, 88)
            if not lo <= cr <= hi:
                add(WARNING, "rating-range",
                    f"{label}: courseRating {cr} is outside {lo}-{hi} for "
                    f"a {'nine' if nine else 'full'}-hole rating", name)
            if complete and n == 18 and not nine and group \
                    and 68 <= par_total <= 74:
                expected = predicted_rating(par_total, total_yards, group, slope)
                if abs(cr - expected) > 3.0:
                    converted = predicted_rating(
                        par_total, total_yards / 0.9144, group, slope)
                    hint = ("; converting the yardages from metres fits "
                            "better, so metres may be stored as yards"
                            if abs(cr - converted) < abs(cr - expected) - 1.0
                            else "")
                    add(WARNING, "rating-yardage-mismatch",
                        f"{label}: {group} rating {cr} disagrees with "
                        f"{total_yards} yards at par {par_total} "
                        f"(expected about {expected:.1f}){hint}; check for "
                        "a copied rating or wrong units", name)
    for field_name, groups in by_group.items():
        if "men" in groups and "women" in groups:
            men, women = groups["men"], groups["women"]
            if men["courseRating"] == women["courseRating"] \
                    and men["slopeRating"] == women["slopeRating"]:
                add(WARNING, "rating-duplicate",
                    f"{name} tee {tee['id']} {field_name}: men's and "
                    "women's ratings are identical; one was probably "
                    "copied from the other", name)
            elif women["courseRating"] < men["courseRating"] - 1:
                add(WARNING, "rating-range",
                    f"{name} tee {tee['id']} {field_name}: women's "
                    f"courseRating {women['courseRating']} is well below "
                    f"men's {men['courseRating']} on the same tee; check "
                    "the groups were not swapped", name)


def tee_fingerprints(record):
    """(pars, yards) per complete tee; the unit of scorecard copying."""
    for path, route in record.routes:
        for tee in route["tees"]:
            if None in tee["yards"] or len(tee["yards"]) < 9:
                continue
            if len(set(tee["yards"])) < 6:
                continue  # pitch & putt / synthetic cards match by chance
            yield (tuple(tee.get("pars", route["pars"])), tuple(tee["yards"])), \
                (record, path, tee)


def check_cross(clubs, focus_ids=None):
    """Duplicate / copied-card / outlier checks across the whole catalog.

    With focus_ids, only findings involving those clubs are returned.
    """
    out = []

    def wanted(*ids):
        return focus_ids is None or any(i in focus_ids for i in ids)

    def add(severity, category, club_id, message):
        out.append(Finding(severity, category, club_id, message))

    by_id = defaultdict(list)
    for record in clubs:
        by_id[record.id].append(record)
    for club_id, records in by_id.items():
        if len(records) > 1 and wanted(club_id):
            add(ERROR, "duplicate-id", club_id,
                f"club id appears {len(records)} times: "
                + ", ".join(str(r.folder) for r in records))
    route_ids = defaultdict(list)
    for record in clubs:
        for path, route in record.routes:
            route_ids[route["id"]].append(record.id)
    for route_id, owners in route_ids.items():
        if len(owners) > 1 and wanted(*owners):
            add(ERROR, "duplicate-id", owners[0],
                f"route id {route_id} appears under {sorted(set(owners))}")

    # Identical and near-identical scorecards at different clubs.
    fingerprints = defaultdict(list)
    for record in clubs:
        for fingerprint, owner in tee_fingerprints(record):
            fingerprints[fingerprint].append(owner)
    identical_pairs = set()
    for (pars, yards), owners in fingerprints.items():
        club_ids = sorted({o[0].id for o in owners})
        if len(club_ids) < 2 or not wanted(*club_ids):
            continue
        for a in club_ids:
            for b in club_ids:
                if a < b:
                    identical_pairs.add((a, b))
        add(WARNING, "identical-scorecard", club_ids[0],
            f"identical {len(yards)}-hole tee scorecard (par {sum(pars)}, "
            f"{sum(yards)} yards) at {club_ids}; one club may carry "
            "another's card, or the clubs are duplicates")
    # Near-identical: share a 6-hole band exactly, match >=85% overall.
    bands = defaultdict(list)
    for (pars, yards), owners in fingerprints.items():
        for start in range(0, len(yards) - 5, 6):
            bands[(pars, start, yards[start:start + 6])].append(
                (yards, owners))
    compared = set()
    for entries in bands.values():
        for i in range(len(entries)):
            for j in range(i + 1, len(entries)):
                yards_a, owners_a = entries[i]
                yards_b, owners_b = entries[j]
                if yards_a == yards_b or len(yards_a) != len(yards_b):
                    continue
                pair = (yards_a, yards_b)
                if pair in compared:
                    continue
                compared.add(pair)
                matches = sum(a == b for a, b in zip(yards_a, yards_b))
                if matches < 0.85 * len(yards_a):
                    continue
                ids_a = {o[0].id for o in owners_a}
                ids_b = {o[0].id for o in owners_b}
                for a in ids_a:
                    for b in ids_b:
                        if a != b and tuple(sorted((a, b))) not in identical_pairs \
                                and wanted(a, b):
                            add(WARNING, "near-identical-scorecard", a,
                                f"tee scorecard matches {b} on "
                                f"{matches}/{len(yards_a)} hole yardages; "
                                "check for a copied card with small edits")

    # Duplicate names, addresses and pins within a country.
    names = defaultdict(list)
    addresses = defaultdict(list)
    for record in clubs:
        core = tuple(normalize_name(record.club.get("name", "")))
        if core:
            names[(record.code, core)].append(record)
        address = re.sub(r"[^a-z0-9]+", " ",
                         record.club.get("address", "").casefold()).strip()
        if len(address) >= 20:
            addresses[(record.code, address)].append(record)
    for (code, core), records in names.items():
        ids = sorted({r.id for r in records})
        if len(ids) > 1 and wanted(*ids):
            add(WARNING, "duplicate-name", ids[0],
                f"clubs {ids} share the name core {' '.join(core)!r} in "
                f"{code}; check former/sponsor/hotel names for one "
                "physical course recorded twice")
    for (code, address), records in addresses.items():
        ids = sorted({r.id for r in records})
        if len(ids) > 1 and wanted(*ids):
            add(WARNING, "duplicate-address", ids[0],
                f"clubs {ids} share the address {address!r}")
    located = [(r, location(r)) for r in clubs if location(r)]
    grid = defaultdict(list)
    for record, point in located:
        grid[(round(point[0] * 20), round(point[1] * 20))].append((record, point))
    seen_pairs = set()
    for (gx, gy), cell in grid.items():
        neighbours = [item for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                      for item in grid.get((gx + dx, gy + dy), [])]
        for record, point in cell:
            for other, other_point in neighbours:
                if record.id >= other.id:
                    continue
                pair = (record.id, other.id)
                if pair in seen_pairs or not wanted(*pair):
                    continue
                seen_pairs.add(pair)
                distance = haversine_km(point, other_point)
                if distance < 0.3:
                    add(WARNING, "duplicate-location", record.id,
                        f"coordinates are {distance * 1000:.0f} m from "
                        f"{other.id}; same course recorded twice, or a "
                        "copied pin")
                elif distance < 1.0 and record.code == other.code:
                    shared = set(normalize_name(record.club["name"])) & \
                        set(normalize_name(other.club["name"]))
                    if shared:
                        add(WARNING, "duplicate-location", record.id,
                            f"{distance:.1f} km from {other.id} and shares "
                            f"name words {sorted(shared)}; possible "
                            "duplicate under a variant name")

    # Coordinate outliers against their own region / city peers. Catches a
    # club filed under the wrong region or pinned to a same-name town.
    def outliers(key_of, category, min_peers, threshold_km, label):
        groups = defaultdict(list)
        for record, point in located:
            groups[key_of(record)].append((record, point))
        for key, members in groups.items():
            if len(members) < min_peers:
                continue
            for record, point in members:
                if not wanted(record.id):
                    continue
                nearest = min(
                    (haversine_km(point, p) for r, p in members
                     if r.id != record.id), default=None)
                if nearest is not None and nearest > threshold_km:
                    add(WARNING, category, record.id,
                        f"nearest located club in the same {label} {key} is "
                        f"{nearest:.0f} km away; check region/city filing "
                        "and the pin")
    outliers(lambda r: (r.code, r.club.get("region")),
             "coordinate-region-outlier", 20, 120, "region")
    outliers(lambda r: (r.code, r.club.get("region"), r.club.get("cityId")),
             "coordinate-city-outlier", 4, 60, "city")
    return out


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                          text=True)


def changed_club_folders(base):
    """Club folders touched vs base, including uncommitted work."""
    paths = set()
    for args in (["diff", "--name-only", f"{base}...HEAD"],
                 ["diff", "--name-only"], ["diff", "--name-only", "--cached"],
                 ["ls-files", "--others", "--exclude-standard"]):
        result = git(*args)
        if result.returncode == 0:
            paths.update(result.stdout.splitlines())
    folders = set()
    for path in paths:
        parts = Path(path).parts
        if len(parts) >= 6 and parts[0] == "data" and parts[-1].endswith(".json"):
            folders.add(ROOT / Path(*parts[:5]))
    return folders, sorted(paths)


def base_version(folder, base):
    """The club record as it was on base, or None if it is new."""
    relative = folder.relative_to(ROOT).as_posix()
    listing = git("ls-tree", "--name-only", base, relative + "/")
    if listing.returncode != 0 or not listing.stdout.strip():
        return None
    club, routes = None, []
    for name in listing.stdout.splitlines():
        shown = git("show", f"{base}:{name}")
        if shown.returncode != 0:
            continue
        try:
            value = json.loads(shown.stdout)
        except ValueError:
            continue
        if name.endswith("/club.json"):
            club = value
        else:
            routes.append((Path(name), value))
    if club is None:
        return None
    return Club(folder, club, routes)


def report(findings, limit, as_json, heading):
    counts = Counter((f.severity, f.category) for f in findings)
    if as_json:
        print(json.dumps({
            "heading": heading,
            "counts": {f"{s}/{c}": n for (s, c), n in sorted(counts.items())},
            "findings": [vars(f) for f in findings],
        }, indent=2, ensure_ascii=False))
        return
    print(heading)
    if not findings:
        print("No findings.")
        return
    for severity in (ERROR, WARNING, INFO):
        total = sum(n for (s, _), n in counts.items() if s == severity)
        if total:
            by_category = ", ".join(
                f"{c}={n}" for (s, c), n in sorted(counts.items())
                if s == severity)
            print(f"{severity}: {total} ({by_category})")
    shown = Counter()
    for finding in findings:
        if shown[finding.category] >= limit:
            continue
        shown[finding.category] += 1
        print(f"[{finding.severity}] {finding.category} "
              f"{finding.club_id}: {finding.message}")
    hidden = len(findings) - sum(shown.values())
    if hidden > 0:
        print(f"... {hidden} more findings hidden "
              f"(--limit {limit} per category; use --json for all)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true",
                        help="audit the whole catalog instead of changed clubs")
    parser.add_argument("--base", default="origin/main",
                        help="ref to diff against (default origin/main)")
    parser.add_argument("--club", action="append", default=[],
                        help="check this club id (repeatable)")
    parser.add_argument("--strict", action="store_true",
                        help="warnings also fail the command")
    parser.add_argument("--limit", type=int, default=20,
                        help="examples printed per category")
    parser.add_argument("--json", action="store_true", help="machine output")
    args = parser.parse_args(argv)

    clubs, findings = load_catalog()
    by_id = {record.id: record for record in clubs}
    if args.all:
        for record in clubs:
            findings.extend(check_club(record))
        findings.extend(check_cross(clubs))
        heading = f"Audit of {len(clubs)} clubs (report only; nothing edited)"
        focus = None
    else:
        if args.club:
            focus = set(args.club)
            missing = focus - by_id.keys()
            if missing:
                print(f"unknown club ids: {sorted(missing)}", file=sys.stderr)
                return 2
            changed_paths = []
        else:
            folders, changed_paths = changed_club_folders(args.base)
            focus = {r.id for r in clubs if r.folder in folders}
            deleted = folders - {r.folder for r in clubs}
            for folder in sorted(deleted):
                findings.append(Finding(
                    INFO, "path-identity", folder.name,
                    "club folder deleted or moved; confirm the club closed "
                    "or merged, and that IDs stayed stable"))
        if not focus and not findings:
            print(f"No club data changed vs {args.base}; nothing to check. "
                  "Use --all to audit the catalog.")
            return 0
        for club_id in sorted(focus):
            record = by_id[club_id]
            current = check_club(record)
            previous = base_version(record.folder, args.base) \
                if not args.club else None
            if previous is not None:
                old_keys = {f.key() for f in check_club(previous)}
                for finding in current:
                    if finding.key() in old_keys \
                            and finding.severity != ERROR:
                        finding.severity = INFO
                        finding.message += " (pre-existing on " + args.base + ")"
            findings.extend(current)
        findings.extend(check_cross(clubs, focus_ids=focus))
        heading = (f"Checked {len(focus)} changed club(s) vs {args.base} "
                   f"({len(changed_paths)} changed paths); cross-club "
                   f"checks ran against all {len(clubs)} clubs")
    findings.sort(key=lambda f: ({ERROR: 0, WARNING: 1, INFO: 2}[f.severity],
                                 f.category, f.club_id, f.message))
    report(findings, args.limit, args.json, heading)
    errors = sum(f.severity == ERROR for f in findings)
    warnings = sum(f.severity == WARNING for f in findings)
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
