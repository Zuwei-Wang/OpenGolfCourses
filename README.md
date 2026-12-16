# Open Golf Courses

[Browse the directory](https://opengolfcourses.airelane.com) · [Contribute](CONTRIBUTING.md) · [Agent guide](AGENTS.md) · [Languages](#languages) · [Source schema](schema/catalog.json)

A community golf course directory available in eight languages. Look up a club, compare rated tees and download scorecards in JSON, CSV, Excel or SQLite. Confirm current conditions and ratings with the club before use.

## Repository layout

| Path | Purpose |
| --- | --- |
| [data/](data) | Public place registries, clubs and scorecards |
| [schema/](schema) | JSON Schema for source records |
| [web/](web) and [index.html](index.html) | Directory, map, scorecards and download controls |
| [locales/](locales) and [tee-labels.json](tee-labels.json) | Interface and tee translations |
| [docs/](docs) | Localized guides |
| [scripts/](scripts) | Maintenance and CI helpers |
| [examples/](examples) | Sample data and usage examples |
| `dist/` | Generated site and downloads, excluded from Git |

## Languages

[English](README.md) · [简体中文](docs/README.zh-Hans.md) · [繁體中文](docs/README.zh-Hant.md) · [Español](docs/README.es.md) · [Français](docs/README.fr.md) · [Deutsch](docs/README.de.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md)

English is the reference for documentation. The links above open localized quick starts. The site follows your browser preferences and remembers a manual selection when local storage is available. Club names and addresses retain their source spelling. Place labels fall back to English.

Edit [locales](locales) for interface text and [tee-labels.json](tee-labels.json) for standard tee names. Keep keys and placeholders aligned in all eight languages. The build validates and bundles them for offline use. Check long labels, small screens and both Chinese scripts before submitting changes.

## Downloads, maps and nearby clubs

Choose all rated data, country, region, city, club, route or tee and rating group. All seven scopes support JSON, CSV, Excel and SQLite. The [developer ZIP](https://opengolfcourses.airelane.com/packages/open-golf-courses-v1.zip) also includes incomplete clubs. See the [offline import and self-hosting guide](DEVELOPERS.md) for JSON, SQLite and GeoJSON.

The directory opens on a map with a searchable list, including clubs without coordinates. Click a point or grant location access, then select a radius in kilometres. Results use local straight-line distance. The site does not store or send your position to a golf service. OpenStreetMap receives tile requests for the visible area. When opened via file URLs, only points and distances are available. Postcode centres are approximate and can be filtered out. The optional maintenance script `python scripts/postcodes.py` refreshes the cached GB postcode table using public postcodes only. It does not run during builds.

## Data and contributions

Working with a coding agent? Start with [AGENTS.md](AGENTS.md) for the evidence, editing and verification checklist.

The JSON files in `data/` are authoritative. An example path is
`data/gb/eng/wakefield/gb-wakefield/club.json`. The route cards sit alongside the club file.

1. Choose a country and administrative area from `data/<country>/regions.json`. Use `national` only where the registry has no subdivisions. Use a consistent local town or city slug.
2. Add `data/<country>/<region>/<cityId>/<clubId>/club.json` with the public address, sources, review date and evidence for redistribution. Keep private notes and personal information out of the public repository.
3. Add one `<routeId>.json` per independent 1–18 hole card. Keep club and route IDs globally stable, including after moves. Preserve tee IDs within each route.
4. Use playing order for pars, stroke indexes and yards. Unknown stroke indexes use an empty array and missing yardages use null. Never estimate a missing rating. The public **repository** includes incomplete records. Every club appears in the directory. Any missing field on a listed tee marks its club as **Needs data**. Only complete tees with an explicit group, course rating, slope rating, full distances and a stroke index permutation enter the **rated downloads**. A front or back nine rating never substitutes for a full route.
5. Run the checks below and open a pull request. Reviewers check source URLs, permission, place names, possible duplicates and numerical accuracy. The website prepares a draft for a public GitHub issue or a local text file.

The initial import contains 663 clubs and 2,076 routes. The catalog owner confirmed public redistribution of factual fields on 2026-12-16. Internal review notes and original scorecard images are excluded. Source links remain with each club. The import used address-derived localities and retained the original district and address for review. A missing route name uses its stable ID. Original software is [MIT licensed](LICENSE). The project-controlled database is [CC BY 4.0 with third-party exceptions](DATA-LICENSE.md).

Geographic registries were initialized with [pycountry 26.2.16](https://pypi.org/project/pycountry/26.2.16/) (iso-codes) and Node ICU. The 246 top-level entries follow this project's grouping. Taiwan, Hong Kong and Macao use `cn/tw`, `cn/hk` and `cn/mo`. The UK uses ENG, SCT, WLS and NIR. Other registries can include multiple administrative levels. Only populated locations appear online. [places.py](scripts/places.py) regenerates registry files and can overwrite local labels. [import_catalog.py](scripts/import_catalog.py) is a one-time offline importer for the original GB snapshot into an empty staging directory.

## Working with the data

Use catalog.json for all clubs and rated.json for complete rated tees. Keep the original route and tee IDs when importing. See the [developer guide](DEVELOPERS.md) for the archive manifest, missing values and local SQLite queries.

## Build and verify

Use Node.js 24 and Python 3.13 with SQLite serialization support in a virtual environment. Run from the repository root.

```sh
python -m pip install -r requirements.txt
python build_exports.py
python -m unittest discover
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost:8000](http://127.0.0.1:8000) or open `dist/index.html` directly after building. The build replaces `dist/`. Never store source files there. The synthetic data in `examples/` is for tests only.

[CSV](https://opengolfcourses.pages.dev/downloads/all.csv), [Excel](https://opengolfcourses.pages.dev/downloads/all.xlsx) and [SQLite](https://opengolfcourses.pages.dev/downloads/all.sqlite) use one row per hole and rated tee, in yards. JSON downloads in the browser retain the nested structure and full source lists.

## Deployment

Use a pull request against `main`. Branch protection requires an up-to-date branch, the GitHub Actions `build` and `web` checks and resolved review threads, including for administrators. A sole maintainer can merge without a second reviewer. Force pushes and deletion are disabled.

The public JSON schema is independent of any client application. Three workflows share [change detection](scripts/ci_scope.py). Obsolete PR runs are canceled. Documentation outside the developer package only needs a diff check.

- [Data](.github/workflows/validate-data.yml) checks JSON, identifiers, geography and scorecards when catalog inputs change.
- [Website](.github/workflows/validate-web.yml) checks scripts, translations, site assets and the developer package without generating thousands of downloads.
- [Publication](.github/workflows/deploy.yml) builds the complete site on main, reads back CSV, Excel and SQLite and checks the package before upload. Manual runs also use the full suite. Set `OGC_EXPORT_WORKERS=4` to parallelize generation and readback locally.

The deployment job publishes the tested artifact from a main run only while the site inputs still match main. Artifacts expire after one day. The Cloudflare Pages Direct Upload project is `opengolfcourses`. Set the repository variable `CLOUDFLARE_ACCOUNT_ID` and Actions secret `CLOUDFLARE_API_TOKEN` (Cloudflare Pages Edit for this account). To retry, run the workflow on main. Revert a bad change through a pull request to republish the previous content. The custom domain is `opengolfcourses.airelane.com`.
