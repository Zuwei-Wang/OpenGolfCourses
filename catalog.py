"""Validate source records and report coverage by country."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from scripts.club_updates import detail_bytes
from scripts.postcodes import postcode

ROOT = Path("data")
SCHEMA = json.loads(Path("schema/catalog.json").read_text(encoding="utf8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATORS = {
    key: Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/"+key},
                              format_checker=FormatChecker())
    for key in ("registry", "club", "route")
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, kind):
    def unique(pairs):
        values = {}
        for key, item in pairs:
            require(key not in values, f"{path}: duplicate JSON key {key}")
            values[key] = item
        return values

    def invalid_number(token):
        raise ValueError(f"{path}: invalid number {token}")

    value = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique,
                       parse_constant=invalid_number)
    error = next(VALIDATORS[kind].iter_errors(value), None)
    if error:
        raise ValueError(f"{path} {error.json_path}: {error.message}")
    return value


def tee_options(route):
    """Keep incomplete tees without inventing groups or ratings."""
    for tee in route["tees"]:
        ratings = list(tee["ratings"])
        if len(route["pars"]) == 9:
            ratings.extend(tee.get("nineHoleRatings", []))
        full = [rating for rating in ratings if "segment" not in rating]
        for rating in full or [{}]:
            yield {**{k:tee[k] for k in ("id","name","color","yards","strokeIndex","strokeIndex18","pars") if k in tee}, **rating}


def rated_tees(route):
    n = len(route["pars"])
    si = route["strokeIndex"]
    require(not si or sorted(si) == list(range(1,n+1)), "invalid strokeIndex")
    si18 = route.get("strokeIndex18")
    if si18 is not None:
        require(n == 9 and sorted(si18) == list(range(1,19)), "invalid strokeIndex18")
    ids, pairs = set(), set()
    for tee in route["tees"]:
        require(tee["id"] not in ids, "duplicate tee ID")
        ids.add(tee["id"])
        if "strokeIndex" in tee:
            require(sorted(tee["strokeIndex"])==list(range(1,n+1)),tee["id"]+" strokeIndex")
        if "strokeIndex18" in tee:
            require(n == 9 and sorted(tee["strokeIndex18"])==list(range(1,19)),tee["id"]+" strokeIndex18")
        require(len(tee["yards"]) == n, tee["id"]+" yard count")
        require(len(tee.get("pars", route["pars"])) == n, tee["id"]+" par count")
    for tee in tee_options(route):
        if not tee.get("group"):
            continue
        pair = (tee["name"].strip().casefold(),tee["group"])
        require(pair not in pairs, f"duplicate tee/group {pair}")
        pairs.add(pair)
        effective = tee.pop("strokeIndex",si)
        if "strokeIndex18" not in tee and si18 is not None:
            tee["strokeIndex18"] = si18
        if not effective or None in tee["yards"]:
            continue
        yards = tee.pop("yards")
        pars = tee.pop("pars", route["pars"])
        yield dict(**tee, holes=[
            dict(number=i+1,par=par,yards=yards[i],strokeIndex=effective[i])
            for i,par in enumerate(pars)
        ])


def location_kind(club, centroids):
    if "location" in club:
        return "club"
    if club["code"] == "gb" and postcode(club["address"]) in centroids:
        return "postcode"
    return "unmapped"


DETAIL_SQL_BUDGET = 90_000


def check_detail_size(club, routes):
    # Both dates have the same encoded length. Unmerged clubs have no update date.
    body = detail_bytes(club, routes, club["reviewed"])
    # IDs are ASCII slugs. SQL string literals double embedded apostrophes.
    prefix = f"INSERT INTO details VALUES ('{club['id']}','".encode()
    size = len(prefix) + len(body) + body.count(b"'") + len(b"');")
    require(size <= DETAIL_SQL_BUDGET,
            f"{club['id']}: detail INSERT needs {size} bytes (budget {DETAIL_SQL_BUDGET}). "
            "Check for duplicated data or request a change to the importer.")


def catalog(root=ROOT):
    stats = {}
    centroids = json.loads(Path("gb-postcodes.json").read_text(encoding="utf8"))
    for key, point in centroids.items():
        require(key and key == key.strip().upper() and isinstance(point, list) and len(point) == 2
                and all(type(value) in (float, int) for value in point)
                and 49 <= point[0] <= 61 and -9 <= point[1] <= 2.5, f"invalid centroid {key}")
    files = set(root.rglob("*.json"))
    places = {}
    for path in sorted(root.glob("*/regions.json")):
        item = read(path,"registry")
        require(item["code"] == path.parent.name, path)
        places[item["code"]] = item
        files.remove(path)
    require(len(places)==246 and not {"tw","mo","hk"} & places.keys(), "country registry")
    require({"tw","hk","mo"} <= places["cn"]["regions"].keys(), "China regions")
    clubs, routes = set(), set()
    for path in sorted(root.glob("*/*/*/*/club.json")):
        club = read(path,"club")
        files.remove(path)
        code, region = club["code"], club["region"]
        country = places[code]
        require(region in country["regions"] or (not country["regions"] and region=="national"),path)
        require(path.parent == root/code/region/club["cityId"]/club["id"], path)
        require(club["id"] not in clubs, f"duplicate club {path}")
        clubs.add(club["id"])
        for url in club["sources"]:
            parts = urlsplit(url)
            require(parts.hostname and not parts.username and not parts.password, path)
        cards = sorted(set(path.parent.glob("*.json"))-{path})
        require(cards, f"no routes at {path}")
        counts = stats.setdefault(code, Counter())
        counts["clubs"] += 1
        counts[location_kind(club, centroids)] += 1
        rated = False
        layouts = []
        for card in cards:
            route = read(card,"route")
            layouts.append(route)
            files.remove(card)
            key = route["id"]
            require(key==card.stem and key not in routes and key!="all", f"bad route ID {card}")
            routes.add(key)
            try:
                tees = list(rated_tees(route))
            except ValueError as e:
                raise ValueError(f"{card}: {e}") from e
            counts["routes"] += 1
            if tees:
                rated = True
                counts["rated_routes"] += 1
                counts["rated_tees"] += len(tees)
        check_detail_size(club, layouts)
        counts["rated_clubs"] += int(rated)
    require(not files, f"unrecognized JSON: {sorted(files)[:3]}")
    require(any(c["rated_routes"] for c in stats.values()), "No complete routes")
    return stats


def report(stats):
    columns = ("clubs", "routes", "rated_clubs", "rated_routes", "rated_tees",
               "club", "postcode", "unmapped")
    print("| Country | Clubs | Routes | Rated clubs | Rated routes | Rated tees | Club points | Postcodes | Unmapped |")
    print("| --- " + "| ---: " * len(columns) + "|")
    total = Counter()
    for counts in stats.values():
        total.update(counts)
    for code, counts in [*sorted(stats.items()), ("Total", total)]:
        print("| " + code + " | " + " | ".join(str(counts[key]) for key in columns) + " |")


if __name__ == "__main__":
    report(catalog())
