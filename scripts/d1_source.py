"""Emit club details and lookup labels for a clean, full-history checkout."""
import json
from collections import Counter
from pathlib import Path

from scripts.catalog_stats import count_route, location_kind
from scripts.club_updates import detail_bytes, snapshot
from scripts.postcodes import postcode


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def emit():
    commit, folders, dates = snapshot("HEAD")
    points = read("gb-postcodes.json")
    places = {p.parent.name: read(p) for p in Path("data").glob("*/regions.json")}
    print(commit)
    stats = {}
    for key, files in folders.items():
        folder = Path(files[0]).parent
        club = read(folder / "club.json")
        if club["id"] != key or len(files) < 2:
            raise ValueError(f"Incomplete club {key}")
        registry = places[club["code"]]
        region = registry["regions"].get(club["region"], registry["name"])
        code = postcode(club["address"], include_bt=True) if club["code"] == "gb" else None
        routes = [read(p) for p in files if not p.endswith("/club.json")]
        counts = stats.setdefault(club["code"], Counter())
        counts["clubs"] += 1
        counts[location_kind(club, points)] += 1
        rated = False
        for route in routes:
            if count_route(counts, route):
                rated = True
        counts["rated_clubs"] += rated
        payload = detail_bytes(club, routes, dates[key]).decode("utf8")
        print(json.dumps([payload, registry["name"], region, code,
                          points.get(postcode(club["address"])) if code else None], ensure_ascii=False))
    print(json.dumps(stats, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    emit()
