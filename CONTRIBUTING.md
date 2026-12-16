# Contribute to Open Golf Courses

[中文指南](docs/CONTRIBUTING.zh-Hans.md) · [Directory](https://opengolfcourses.airelane.com) · [Open an issue](https://github.com/Zuwei-Wang/OpenGolfCourses/issues/new/choose)

## Help complete a scorecard

1. Search by club or city, or use **Browse by country** to choose a region and city. Open **Filters** for data completeness and location options. Select **Needs data only** to find clubs with a gap on any recorded route or tee.
2. Select the exact route and tee. **Add missing data** carries the identifiers and missing fields into your draft. Use **Suggest a correction** for a complete card, or **Contribute** to add a club.
3. State the hole number, old and new values where applicable, units, rating group and date. Include a public club or association link. A single verified fact helps.
4. Review the draft and continue to GitHub. Check the prefilled text before submitting a public issue. For long drafts, copy the preview into GitHub. You can also save the draft locally. Do not include player information, private links, scans or copied scorecards.

## Submit a pull request

Follow the [agent guide](AGENTS.md) for source checks, field rules and the verification checklist. Include the IDs, changed values, remaining gaps and test results in your PR.

- Search first by name, address and aliases. Work on a branch. Edit only the relevant club and route JSON under [data](data). Use the [schema](schema/catalog.json) and [build commands](README.md#build-and-verify).
- Keep IDs stable. Match the published hole order, units and group. Do not infer a group from tee colour or reuse a rating from another route. For unknown values use null entries in yards, an empty strokeIndex array or an empty ratings array. A nine-hole segment on an 18-hole route is not an independent rating.
- Update the source list, review date and permission evidence. Confirm your right to share the facts. Keep internal notes outside the public repository. If redistribution is unclear, submit a link for review instead.
- Contributions of original code are under [MIT](LICENSE). For database contributions, you grant [CC BY 4.0](DATA-LICENSE.md) for the rights you control. Only submit material you can contribute on these terms.
- Reviewers check identity, address, units, totals, duplicate tees, sources and permissions before merging. CI checks structure and downloads. Merging to main publishes the site.
