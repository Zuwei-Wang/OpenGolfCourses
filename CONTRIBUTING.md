# Contribute to Open Golf Courses

[中文指南](#中文指南) · [Directory](https://opengolfcourses.airelane.com) · [Open an issue](https://github.com/Zuwei-Wang/OpenGolfCourses/issues/new/choose)

## Help complete a scorecard

1. Search by club or city, or select a country, region and city. Select **Needs data only** to find clubs with a gap on any recorded route or tee.
2. Select the exact route and tee. **Add missing data** carries the identifiers and missing fields into your draft. Use **Suggest a correction** for a complete card, or **Contribute** to add a club.
3. State the hole number, old and new values where applicable, units, rating group and date. Include a public club or association link. A single verified fact helps.
4. Review the draft and continue to GitHub. Check the prefilled text before submitting a public issue. For long drafts, copy the preview into GitHub. You can also save the draft locally. Do not include player information, private links, scans or copied scorecards.

## Submit a pull request

- Search first by name, address and aliases. Work on a branch. Edit only the relevant club and route JSON under [data](data). Use the [schema](schema/catalog.json) and [build commands](README.md#build-and-verify).
- Keep IDs stable. Match the published hole order, units and group. Do not infer a group from tee colour or reuse a rating from another route. For unknown values use null entries in yards, an empty strokeIndex array or an empty ratings array. A nine-hole segment on an 18-hole route is not an independent rating.
- Update the source list, review date and permission evidence. Confirm your right to share the facts. Keep internal notes outside the public repository. If redistribution is unclear, submit a link for review instead.
- Contributions of original code are under [MIT](LICENSE). For database contributions, you grant [CC BY 4.0](DATA-LICENSE.md) for the rights you control. Only submit material you can contribute on these terms.
- Reviewers check identity, address, units, totals, duplicate tees, sources and permissions before merging. CI checks structure and downloads. Merging to main publishes the site.

## 中文指南

1. 搜索球场或城市，或按国家、行政区和城市逐级浏览，勾选「只看待补充」。选择正确的路线和发球台，点击「补充资料」或「建议纠错」。新增球场可从首页「参与共建」进入。
2. 写明洞号、数值、单位、评定组别和日期，并附上球场或协会的公开链接。只知道一项也可以提交。不要上传整张计分卡、私人链接、球员信息或比赛成绩。
3. 核对草稿后前往 GitHub，由你确认提交公开 Issue。长草稿可手动复制，也可以保存到本机。
4. 直接提交 PR 时，先按地址、名称和别名查重。在独立分支修改对应 JSON，保留稳定编号，核对原卡的洞序、单位和组别，更新来源、复核日期和许可依据。不得凭颜色推断组别或套用其他路线的评级。距离缺失填 null，让杆顺序或评级未知时使用空数组。按 README 运行构建和测试。
5. 仅提交有权公开的资料。原创代码按 MIT 授权，数据库贡献中你有权许可的部分按 CC BY 4.0 授权。授权不明确时只提供来源链接供复核。维护者审核后合并，网站自动更新。
