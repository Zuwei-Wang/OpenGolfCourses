"""Emit club details and lookup labels for a clean, full-history checkout."""
import json
from pathlib import Path

from club_updates import snapshot
from postcodes import postcode


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def emit():
    commit, folders, dates = snapshot("HEAD")
    points = read("gb-postcodes.json")
    places = {p.parent.name: read(p) for p in Path("data").glob("*/regions.json")}
    print(commit)
    for key, files in folders.items():
        folder = Path(files[0]).parent
        club = read(folder / "club.json")
        if club["id"] != key or len(files) < 2:
            raise ValueError(f"Incomplete club {key}")
        registry = places[club["code"]]
        region = registry["regions"].get(club["region"], registry["name"])
        code = postcode(club["address"], include_bt=True) if club["code"] == "gb" else None
        del club["reviewed"]
        club["updatedAt"] = dates[key]
        club["routes"] = [read(p) for p in files if not p.endswith("/club.json")]
        payload = json.dumps(club, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        print(json.dumps([payload, registry["name"], region, code,
                          points.get(postcode(club["address"])) if code else None], ensure_ascii=False))


if __name__ == "__main__":
    emit()
