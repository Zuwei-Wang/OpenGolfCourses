# Open Golf Courses

[简体中文](#简体中文) · [Repository](https://github.com/Zuwei-Wang/OpenGolfCourses)

Search by course, city or country, compare tees and read hole-by-hole scorecards. The goal is a community-maintained directory that golfers and developers can use worldwide.

**Local preview.** All 24 courses in 12 countries are fictional. All distances and ratings are synthetic. Do not use them for play or handicap calculations. The planned domain is `opengolfcourses.airelane.com`. No live service or submission backend is connected.

## Run the preview

Download the repository and open [index.html](index.html) in a browser. No build, account or external API is required. Alternatively, run these commands with Git and Python 3 installed.

```sh
git clone https://github.com/Zuwei-Wang/OpenGolfCourses.git
cd OpenGolfCourses
python -m http.server 8000 --bind 127.0.0.1
```

Open [localhost:8000](http://127.0.0.1:8000). Try Kyoto, select a tee, switch between yards and metres, then download the sample JSON. English, Simplified Chinese and Japanese are available.

## Contribute

- **Golfers** can choose **Contribute** or **Suggest a correction** on a scorecard. Review the draft and save it locally. Nothing is sent. A partial tip can help a reviewer, but cannot enter the published dataset as a complete record.
- **Developers** can propose changes by pull request. Run `node --test catalog.test.js` from the repository root with Node.js 22 or newer. No packages are needed.
- **Translators** can update [locales.js](locales.js). Check search, scorecards, forms and narrow screens in each language.

Keep submissions free of personal information, player scores and private source material. Do not submit real data until its redistribution rights and the project's licensing policy have been confirmed.

## Record format

One record describes one rated 9- or 18-hole routing. A venue with multiple routings needs a stable, unique ID per routing. See [demo.js](demo.js) for the generator and **Download data** for complete JSON examples.

| Level | Required fields | Rules |
| --- | --- | --- |
| Route | `id`, `name`, `route`, `code`, `city`, `holeCount`, `sample`, `tees` | Lowercase two-letter country code, city names in an array, 9 or 18 holes, at least one rated tee |
| Tee and rating group | `name`, `group`, `courseRating`, `slopeRating`, `holes` | Unique tee and group pair. Use the published men's or women's rating for that exact routing. Course Rating must be positive and Slope Rating an integer from 55 to 155. |
| Every hole | `number`, `yards`, `par`, `strokeIndex` | Holes in playing order, positive integer yards and par, each stroke index from 1 to the hole count used once |
| Real records | `sample: false`, `source`, `permission` | Public source URL and evidence of redistribution permission, verified by a reviewer |

Store separate entries for `men` and `women` when both are rated. Preserve published tee names. Derive total par and yardage from the selected entry. Never guess missing values, copy ratings across tees or substitute a default slope. Keep incomplete records out of the catalog.

[USGA guidance on Course Rating and Slope Rating](https://www.usga.org/content/usga/home-page/articles/2025/11/what-exactly-are-course-rating-slope-rating.html) explains the rating inputs. Stroke indexes describe how strokes are allocated. Player Handicap Index and round-specific information belong outside this directory.

## Project layout

- [index.html](index.html), [style.css](style.css) and [app.js](app.js) implement the static site. [contribute.js](contribute.js) handles local drafts.
- [validate.js](validate.js) checks every demo record before rendering. [catalog.test.js](catalog.test.js) also checks any future `clubs/**/*.json` files, one record per file. There are no production records here. Adding files alone does not publish them on the website.
- [flags](flags/) contains icons from flag-icons under its [MIT license](flags/LICENSE). The landscape illustration is AI-generated. No general code or data license has been selected yet.

## 简体中文

Open Golf Courses 是面向全球球友与开发者的球场目录。下载后用浏览器打开 [index.html](index.html) 即可体验。当前仅包含 12 个国家的 24 家虚构球场，所有评定均为演示值，不能用于实际打球或差点计算。网站尚未部署。

### 球友如何参与

从首页选择“参与共建”补充球场，或从计分卡选择“建议纠错”。填写地点、需要补充的内容和公开来源后，可核对并保存文本草稿。草稿只保存在本机。请勿提交个人成绩、账户信息或未获许可的素材。

### 数据入库要求

- 每条记录对应一条有独立评定的 9 洞或 18 洞路线，包含稳定编号、球场名、路线名、国家、城市和至少一个发球台。
- 按发球台和评定组别分别记录球场难度值（Course Rating）和坡度值（Slope Rating）。同一发球台有男女两组评定时分别保存。不同路线或发球台之间不能套用评定。
- 每洞必须包含洞号、码数、标准杆和让杆顺序。洞号按打球顺序排列，让杆顺序必须完整且不重复。总码数和总标准杆从逐洞数据计算。
- 真实资料必须核对公开来源和再分发许可。缺少评定或逐洞信息的线索留待复核，不得用默认值补齐。当前暂不接收真实数据。
- 使用 Node.js 22 或更新版本，在项目根目录运行 `node --test catalog.test.js`。校验通过只能说明数据结构符合要求，来源、许可和数值准确性仍需人工审核。

项目尚未选定代码和数据的通用许可证。
