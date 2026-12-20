# Contribute to Open Golf Courses

[中文指南](docs/CONTRIBUTING.zh-Hans.md) · [Agent guide](AGENTS.md) · [Open an issue](https://github.com/Zuwei-Wang/OpenGolfCourses/issues/new/choose)

## Report a gap or correction

Search [data](data) by name, former name, address and postcode. Include the club and route IDs, tee, rating group, hole number, old and new values, units, review date and a public club or association source. A single verified correction is useful. Keep private links, player details, scans and copied scorecards out of public reports.

## Submit a pull request

1. Start from current `main` on a new branch. Follow the [agent checklist](AGENTS.md) and [schema](schema/catalog.json). Edit the source JSON for the relevant clubs only.
2. Preserve identifiers, source spelling, provenance and existing translations. Verify the layout, playing order, units, rating group and tee overrides. Use null for unknown distances and empty arrays for unknown ratings or stroke indexes.
3. Record the public sources, actual review date and permission to redistribute. If rights are unclear, share a source link for review and leave the record unchanged.
4. Run the [validation commands](README.md#validate-and-inspect-coverage), including `python scripts/check_contribution.py`, which checks your changed clubs against the whole catalog for duplicates, copied scorecards, wrong-country coordinates, unit errors and unsupported source or permission statements. Fix every error, and fix or explain every new warning in the PR. Include count changes, evidence, remaining gaps and test results in the PR. Resolve failures and review threads before maintainer merge.

Original code contributions are under [MIT](LICENSE). You grant [CC BY 4.0](DATA-LICENSE.md) for the rights you control in database contributions. Submit only material you have permission to contribute.
