# Open Golf Courses

[Course data](data) · [JSON Schema](schema/catalog.json) · [Contribute](CONTRIBUTING.md) · [Agent guide](AGENTS.md) · [Data terms](DATA-LICENSE.md)

Open Golf Courses is a public collection of golf clubs, course layouts and tee scorecards. Clone the repository to use the UTF-8 JSON directly. Pin a commit for a reproducible snapshot. Explore the [coverage dashboard](https://opengolfcourses.airelane.com/) to compare data completeness by country.

[简体中文](docs/README.zh-Hans.md) · [繁體中文](docs/README.zh-Hant.md) · [Español](docs/README.es.md) · [Français](docs/README.fr.md) · [Deutsch](docs/README.de.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md)

## Read a scorecard

Each country has a `data/<code>/regions.json` registry. Each club has a folder under `data/<code>/<region>/<cityId>/<clubId>/`. For example, [Wakefield](data/gb/eng/wakefield/gb-wakefield) contains its address, sources and review date in `club.json` and one scorecard per `<routeId>.json` file.

Run this example from the repository root with Python 3.13.

```python
import json
from pathlib import Path

folder = Path("data/gb/eng/wakefield/gb-wakefield")
club = json.loads((folder / "club.json").read_text(encoding="utf-8"))
for path in sorted(folder.glob("*.json")):
    if path.name == "club.json":
        continue
    route = json.loads(path.read_text(encoding="utf-8"))
    for tee in route["tees"]:
        pars = tee.get("pars", route["pars"])
        print(club["name"], route["name"], tee["name"], sum(pars), tee["yards"])
```

- Use stable club and route IDs as keys. Tee IDs are local to a route. A physical tee can carry multiple rating groups.
- Read holes in playing order. Tee-level `pars`, `strokeIndex` and `strokeIndex18` override the route values. `strokeIndex18` (nine-hole routes played twice) holds the published 18-hole allocation, first loop then second. A null yardage, empty stroke index or missing rating indicates a gap. Keep split-nine ratings separate from full rounds.
- Prefer sourced `location` coordinates. The optional [postcode cache](gb-postcodes.json) provides approximate Great Britain positions. Confirm current conditions and ratings with the club.
- Empty registries do not imply coverage. Use the [latest full main validation run](https://github.com/Zuwei-Wang/OpenGolfCourses/actions/workflows/validate-data.yml?query=branch%3Amain) or run the checks below for counts by country.

## Club update dates

Keep `reviewed` in the source as the date someone verified the evidence. For applications, [club_updates.py](scripts/club_updates.py) derives a single `updatedAt` date from Git. Use a full clone and fetch the current main branch before generating a snapshot.

```sh
git fetch origin main
python scripts/club_updates.py gb-wakefield
python scripts/club_updates.py
```

The first command after fetching writes one club with its routes to stdout and a strong HTTP ETag to stderr. The second lists the latest date by club ID. Both read committed files from `origin/main` by default. Use `--ref <main-commit>` to reproduce a specific snapshot. For a shallow clone, run `git fetch --unshallow origin` first.

The date is the UTC day (`YYYY-MM-DD`) of the latest first-parent commit that changed the club or its route JSON, including deletions and moves. For a merge or squash this uses the main commit’s committer date. Documentation and other clubs do not change it. Two revisions on the same day share a date. Use the ETag to revalidate the exact response bytes. Recompute it if your service changes the representation.

## Validate and inspect coverage

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python catalog.py --coverage
python scripts/check_contribution.py
python -m unittest discover
git diff --check
git status --short
```

[The validator](catalog.py) checks source files against the schema and verifies paths, identifiers, geography and scorecards. [The contribution check](scripts/check_contribution.py) compares clubs changed against `origin/main` with the whole catalog and flags duplicates, copied scorecards, wrong-country coordinates, metres stored as yards, ratings that disagree with their yardage, and unsupported source or permission statements; `--all` audits the existing catalog without editing it. It also checks the [D1 import budget](AGENTS.md#d1-import-size) for each club with all its routes. Its table counts a tee once per explicit full-layout rating group with complete distances and stroke indexes. Rated routes and clubs have at least one such option. Club coordinates, postcode estimates and unmapped clubs are counted separately.

Open a pull request from a fresh branch based on current `main`. Both required checks run in [Catalog CI](.github/workflows/validate-data.yml). Documentation-only PRs check whitespace and scope rules. For other changes, `validate-data` validates the catalog and writes coverage to the run summary. `test-catalog` runs the regression suite, including an independent recount from source JSON. A maintainer reviews and merges changes. After both checks pass on main for changes affecting the published data, [D1 publication](docs/d1.md) synchronizes changed records. The dashboard reads a cached summary from the same import. Site code is deployed separately.

## Sources and reuse

The original import covered 663 clubs and 2,076 routes. The catalog owner confirmed redistribution of those factual fields on 2026-12-16. Check each record's sources and permission separately. Registries use iso-codes and ICU/CLDR labels. The 246 top-level entries group Taiwan, Hong Kong and Macao under `cn/tw`, `cn/hk` and `cn/mo`.

Code is licensed under [MIT](LICENSE). The contributors' rights in the database are licensed under [CC BY 4.0](DATA-LICENSE.md). Retain applicable credits and third-party notices when reusing the data.
