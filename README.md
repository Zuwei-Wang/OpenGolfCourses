# Open Golf Courses

[Browse the directory](https://opengolfcourses.airelane.com) · [Contribute](CONTRIBUTING.md) · [简体中文](#简体中文) · [Source schema](schema/catalog.json)

A community golf course directory with English, Simplified Chinese and Japanese interfaces. Look up a club, compare rated tees and download scorecards in JSON, CSV, Excel or SQLite. Confirm current conditions and ratings with the club before use.

## Downloads, maps and nearby clubs

Choose all rated data, country, region, city, club, route or tee and rating group. All seven scopes support JSON, CSV, Excel and SQLite. The [developer ZIP](https://opengolfcourses.airelane.com/packages/open-golf-courses-v1.zip) also includes incomplete clubs. See the [offline import and self-hosting guide](DEVELOPERS.md) for SQLite, Swift and GeoJSON.

Select **Map & nearby** to load the online basemap. Click a point or grant location access, then select a radius in kilometres. Results use local straight-line distance. The site does not store or send your position to a golf service. OpenStreetMap receives tile requests for the visible area. When opened via file URLs, only points and distances are available. Postcode centres are approximate and can be filtered out. The optional maintenance script `python scripts/postcodes.py` refreshes the cached GB postcode table using public postcodes only. It does not run during builds.

## Data and contributions

The JSON files in `data/` are authoritative. An example path is
`data/gb/eng/wakefield/gb-wakefield/club.json`. The route cards sit alongside the club file.

1. Choose a country and administrative area from `data/<country>/regions.json`. Use `national` only where the registry has no subdivisions. Use a consistent local town or city slug.
2. Add `data/<country>/<region>/<cityId>/<clubId>/club.json` with the public address, sources, review date and evidence for redistribution. Keep private notes and personal information out of the public repository.
3. Add one `<routeId>.json` per independent 1–18 hole card. Keep club and route IDs globally stable, including after moves. Preserve tee IDs within each route.
4. Use playing order for pars, stroke indexes and yards. Unknown stroke indexes use an empty array and missing yardages use null. Never estimate a missing rating. The public **repository** includes incomplete records. Every club appears in the directory. Any missing field on a listed tee marks its club as **Needs data**. Only complete tees with an explicit group, course rating, slope rating, full distances and a stroke index permutation enter the **downloads**. A front or back nine rating never substitutes for a full route.
5. Run the checks below and open a pull request. Reviewers check source URLs, permission, place names, possible duplicates and numerical accuracy. The website prepares a draft for a public GitHub issue or a local text file.

The initial import contains 663 clubs and 2,076 routes. The catalog owner confirmed public redistribution of factual fields on 2026-12-16. Internal review notes and original scorecard images are excluded. Source links remain with each club. The import used address-derived localities and retained the original district and address for review. A missing route name uses its stable ID. Original software is [MIT licensed](LICENSE). The project-controlled database is [CC BY 4.0 with third-party exceptions](DATA-LICENSE.md).

Geographic registries were initialized with [pycountry 26.2.16](https://pypi.org/project/pycountry/26.2.16/) (iso-codes) and Node ICU. The 246 top-level entries follow this project's grouping. Taiwan, Hong Kong and Macao use `cn/tw`, `cn/hk` and `cn/mo`. The UK uses ENG, SCT, WLS and NIR. Other registries can include multiple administrative levels. Only populated locations appear online. [places.py](scripts/places.py) regenerates registry files and can overwrite local labels. [import_catalog.py](scripts/import_catalog.py) is a one-time offline importer for the original GB snapshot into an empty staging directory.

## SwingPlus

From a scorecard, select the route and rating group, then download the .swingcourse file. Open it in SwingPlus. Partial cards are supported. Never use a missing value for handicapping. Read the [field mapping](DEVELOPERS.md#swingplus-files) before importing a batch.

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

[GitHub Actions](.github/workflows/catalog.yml) validates and rebuilds pull requests. Only the current main commit may deploy the tested artifact to the Cloudflare Pages Direct Upload project `opengolfcourses`. Set the repository variable `CLOUDFLARE_ACCOUNT_ID` and Actions secret `CLOUDFLARE_API_TOKEN` (Cloudflare Pages Edit for this account). To retry, run the workflow on main. Revert a bad change through a pull request to republish the previous content. The custom domain is `opengolfcourses.airelane.com`.

## 简体中文

下载支持全库、国家、行政区、城市、球场、路线以及发球台和评定组别。开发者可下载含待补充记录的[完整数据包](https://opengolfcourses.airelane.com/packages/open-golf-courses-v1.zip)，按[接入指南](DEVELOPERS.md)在本机使用或自建服务。

计分卡可选择路线和评级组别，下载 .swingcourse 文件后在 SwingPlus 打开。未补齐的数据按缺失处理。

打开「地图与附近」，可点击地图选点或使用设备定位，按直线距离和半径筛选。橙色邮编中心点为近似位置，可单独排除。设备定位在浏览器内计算，底图服务会收到当前视野的瓦片请求。

目录按国家、行政区、城市或城镇、球场、路线组织。台湾、香港、澳门归在中国目录下。英国按英格兰、苏格兰、威尔士和北爱尔兰划分，原郡或地方行政区保存在 district。地名中的城市由地址整理，部分使用村镇或岛屿名称，欢迎对照原地址纠错。

每家球场维护一个 club.json，每条路线维护一个独立 JSON。编号长期保持不变。提交前核对来源、复核日期和再分发许可。公开仓库包含待补录数据，请勿加入内部备注。缺少距离填 null，缺少让杆顺序填空数组，评级或组别缺失时不要推算。网站展示全部球场。任一已收录路线或发球台缺少数据时，球场会标记为「待补充」。下载仅包含资料完整的已评级发球台。

按上方命令构建并测试。只提交源文件，切勿提交 dist 或下载产物。合并到 main 后，GitHub Actions 自动校验、构建、回读全部导出文件并发布到 Cloudflare Pages。网页支持预填 GitHub Issue 和保存本机草稿。详见[贡献指南](CONTRIBUTING.md)。原创软件采用 [MIT](LICENSE)，项目自有数据库采用 [CC BY 4.0](DATA-LICENSE.md)。
