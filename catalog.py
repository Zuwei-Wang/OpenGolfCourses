"""Validate source records and report coverage by country."""
import argparse
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from scripts.club_updates import detail_bytes
from scripts.catalog_stats import count_club, location_kind, rated_tees, require

ROOT = Path("data")
SCHEMA = json.loads(Path("schema/catalog.json").read_text(encoding="utf8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATORS = {
    key: Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/"+key},
                              format_checker=FormatChecker())
    for key in ("registry", "club", "route")
}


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
        layouts = []
        for card in cards:
            route = read(card,"route")
            layouts.append(route)
            files.remove(card)
            key = route["id"]
            require(key==card.stem and key not in routes and key!="all", f"bad route ID {card}")
            routes.add(key)
        count_club(counts, club, layouts, centroids)
        check_detail_size(club, layouts)
    require(not files, f"unrecognized JSON: {sorted(files)[:3]}")
    require(any(c["rated_routes"] for c in stats.values()), "No complete routes")
    return stats


def rows(stats):
    total = Counter()
    for code, counts in sorted(stats.items()):
        total.update(counts)
        yield code, counts
    yield "Total", total


def report(stats):
    columns = ("clubs", "routes", "rated_clubs", "rated_routes", "rated_tees",
               "club", "postcode", "unmapped")
    print("| Country | Clubs | Routes | Rated clubs | Rated routes | Rated tees | Club points | Postcodes | Unmapped |")
    print("| --- " + "| ---: " * len(columns) + "|")
    for code, counts in rows(stats):
        print("| " + code + " | " + " | ".join(str(counts[key]) for key in columns) + " |")


def coverage(stats):
    metrics = [
        ("Rated clubs / clubs", "rated_clubs", "clubs"),
        ("Complete stroke index / routes", "indexed", "routes"),
        ("All listed tees ready / clubs", "all_ready", "clubs"),
        ("Ready tees / tees", "ready_tees", "tees"),
        ("Grouped full ratings / tees (one per tee)", "with_rating", "tees"),
        ("Complete yards / tees", "yards", "tees"),
        ("Club coordinates / clubs", "club", "clubs"),
        ("Men or women / ratings", "groups", "ratings"),
        ("StrokeIndex18 / nine-hole routes", "twice", "nines"),
    ]
    print()
    print("| Country | Clubs | Routes | " + " | ".join(m[0] for m in metrics) + " |")
    print("| --- " + "| ---: " * (2 + len(metrics)) + "|")
    for code, counts in rows(stats):
        cells = [code, str(counts["clubs"]), str(counts["routes"])]
        for _, key, base in metrics:
            n, d = counts[key], counts[base]
            cells.append(f"{n/d:.1%} ({n}/{d})" if d else "—")
        print("| " + " | ".join(cells) + " |")
    print()
    print("Ready tees have complete yards, an effective stroke index and a grouped full rating. "
          "Only listed tees can be checked. Indexes must cover every tee after overrides. "
          "Ratings include nine-hole entries. "
          "Postcode estimates are separate. A dash means no applicable records.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", action="store_true", help="Append completeness percentages")
    args = parser.parse_args()
    stats = catalog()
    report(stats)
    if args.coverage:
        coverage(stats)
