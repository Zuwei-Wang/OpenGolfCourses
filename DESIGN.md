# DESIGN.md — Open Golf Courses (Maritime Links)

## Visual World
**Maritime Links** — an Operate-mode open golf course directory inspired by coastal links almanacs and North Sea nautical charts. Replaces the legacy split-screen sidebar with a command-first full-width workbench, a 3-column responsive course directory grid, and an on-demand interactive map view.

## Color Tokens (`web/style.css`)
- `--navy: #13293D` — Primary top navigation shell & active view switcher
- `--navy-hover: #1E3B56` — Interactive hover on navy shell
- `--ink: #0F2437` — Primary body & heading text
- `--muted: #526A80` — Secondary metadata, locations, counts
- `--ground: #F4F7FA` — Workspace page ground
- `--surface: #FFFFFF` — Workbench header, course cards, dialogs, map overlays
- `--tint: #EDF2F7` — Subtle neutral pill surface & table headers
- `--line: #DCE5EE` — Hairline borders & dividers
- `--green: #157A57` / `--green-dark: #0F5E42` / `--green-bg: #E7F5EF` — Primary action (`Use my location`), verified/complete status, exact-coordinate pins, focus rings
- `--amber: #C97A18` / `--amber-ink: #94560B` / `--amber-bg: #FDF3E3` — Pending/needs-data status, approximate postcode pins, keyboard focus outline

## Typography
- **Club titles & brand**: `Georgia, "Songti SC", "Yu Mincho", serif` (700 weight; 20px brand, 17px card titles, 22–28px Latin H1)
- **UI, controls, CJK headings & metadata**: `"Segoe UI", "Microsoft YaHei", sans-serif` with `font-variant-numeric: tabular-nums` on counts, route numbers, and scorecards.

## Layout Architecture
- **Header**: 64px sticky deep-navy bar (`max-width: 1360px` `.shell`), Brand left, Download / Contribute / GitHub + Language right.
- **Workbench**: Full-width white command strip with Title + Directory/Map segmented toggle on row 1, and Search + Country popover + Filters toggle + Use-my-location on row 2.
- **Directory View (`main.dirView`)**: Responsive card grid (`3 cols > 1100px`, `2 cols <= 1100px`, `1 col <= 760px`). Each card separates club identity (top) from completeness/coordinate pill and route count (bottom).
- **Map View (`main.mapView`)**: Locks workspace to viewport height below header so Leaflet fills 100% of remaining space beneath the compact workbench.
