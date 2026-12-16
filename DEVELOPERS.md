# Open Golf Courses · Developer package v1

[Download the latest ZIP](https://opengolfcourses.airelane.com/packages/open-golf-courses-v1.zip) · [Source repository](https://github.com/Zuwei-Wang/OpenGolfCourses) · [简体中文](https://github.com/Zuwei-Wang/OpenGolfCourses/blob/main/docs/DEVELOPERS.zh-Hans.md)

Import a copy into your own application or service. The project publishes static downloads. It does not operate a query API. The website's JavaScript and internal asset paths can change.

## Files

| File | Use |
| --- | --- |
| manifest.json | Integer format version, counts, SHA-256 of each other file and revision (catalog.json hash). |
| catalog.json | Array of all public clubs with sources, routes, grouped tees and partial data. |
| catalog.sqlite | Same snapshot in the clubs table. Indexed by ID, area, name and coordinates. |
| clubs.json | Lightweight summaries with a stable ID and SHA-256 of each SQLite payload. |
| locations.geojson | WGS84 points in longitude, latitude order. Unlocated clubs are omitted. |
| rated.json | Complete rated tees only, grouped by route, one hole object per playing position. |
| OpenGolfCourses.swift | Local file reader for Swift applications. |
| DATA-LICENSE.md and LICENSE | Database terms, third-party credits and software terms. |

V1 readers should ignore unknown keys. A breaking change to an existing field's type or meaning requires a new package major version. IDs are strings. A club ID identifies one venue, a route ID identifies one scorecard, and a tee ID is local to that route. Do not use names or array indexes as IDs.

## Import and self-host

Extract a fresh ZIP into a staging directory. From that directory run this Python 3 example before switching the database used by your service.

```python
import hashlib, json, sqlite3
from pathlib import Path

manifest = json.loads(Path("manifest.json").read_bytes())
if manifest["version"] != 1:
    raise ValueError("Unsupported format")
for name, expected in manifest["sha256"].items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
        raise ValueError(name)
db = sqlite3.connect("file:catalog.sqlite?mode=ro", uri=True)
if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
    raise ValueError("Damaged SQLite file")
rows = db.execute(
    "SELECT id, name, payload FROM clubs WHERE country=? AND region=? AND city_id=?",
    ("gb", "eng", "leeds"))
for key, name, payload in rows:
    print(key, name, len(json.loads(payload)["routes"]))
db.close()
```

Store the revision alongside your deployed database. Keep the old copy available until verification and a smoke test pass. For incremental imports, upsert IDs with a changed sha256 and account for IDs absent from the new snapshot. Keep player data in separate tables. A service can use parameterized local lookups such as `SELECT payload FROM clubs WHERE id=?`. You control hosting, access and refresh intervals.

## Scorecards and coordinates

- Each route has a name, 1–18 pars, a strokeIndex array and tees. An empty strokeIndex means unknown. A null entry in yards means that hole distance is unknown. Never count it as zero.
- The ratings array contains group, courseRating and slopeRating for explicitly identified groups. Keep nineHoleRatings and otherRatings separate. A segment is not a full-route rating. A club is complete only if every listed tee option has a group, ratings, yardages and stroke indexes. The complete flag is independent of coordinates.
- location is optional and reserved for sourced club coordinates. mapPoint can be null, or has latitude, longitude, source and precision. Precision is club or postcode. A postcode centre can be far from an entrance. For nearby queries, filter on latitude/longitude and calculate straight-line distances locally. Retain precision labels.
- In Swift, add OpenGolfCourses.swift and use an extracted folder URL. Load files off the UI thread. For an existing compatible Decodable model, call `try OpenGolfCourses(folder: folder).load(CatalogClub.self)`. Use `index()` for summaries. Keep IDs and unknown values intact. The reader is an optional example. The JSON schema and versioned package define the data contract.

## SwingPlus files

The archive includes `swingplus/<route-id>/<group>.swingcourse` and tee-labels.json. The main catalog preserves tee identifiers, original names, colors, per-tee stroke indexes and rating groups. Use the native files for direct import into SwingPlus, including short courses or layouts outside the 9/18-hole directory model.

- Each version 1 file contains one route, all tee distances and the selected group's ratings only. An unrated file has no ratings. Do not combine ratings from different groups. Nine-hole ratings require a nine-hole route without a segment tag.
- Unknown distances remain null in catalog.json. The native format omits a completely unknown yardage array and uses 0 for missing elements of a partially known array. The default stroke index can be empty. A tee's own stroke index overrides the route default.
- An explicit isShortCourse flag takes precedence. For older records the export marks all-par-3 routes as short. Ordinary nine-hole layouts are not automatically short courses.
- Standard Black, Gold, Blue, White and Red use native keys. SwingPlus aliases standard Yellow to Gold. If both are present, Yellow gets a separate catalog key. Custom keys preserve the original identifier, color and name. Use tee-labels.json for the eight localized standard tee names. Keep custom names and original IDs intact.
- Use the local Swift reader for offline access. The basic app directory model omits extended fields, including short-course flags and dedicated nine-hole ratings. The native files carry those where applicable.
