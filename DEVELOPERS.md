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
| tee-labels.json | Localized display labels for standard tee colors. |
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

## Import rules

- A physical tee can have several rating groups. Store the tee under its route-local ID and keep group ratings separate. Never infer a group from color.
- A tee-specific stroke index takes precedence over the route default. Preserve the hole order and keep unknown yardages as null.
- Retain the original tee names and colors. Standard colors can use the eight languages in tee-labels.json for display. Yellow and Gold remain distinct.
- Honor explicit isShortCourse values. Older cards default to short only when every hole is par 3. Nine holes alone do not determine the classification.
- Importers should validate the package version and use the published JSON fields. Convert to application-specific models at the consumer boundary.
