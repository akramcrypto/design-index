# AKRAM / INDEX

A working index of **8,933 sites across 38 categories**: stock photos, icons, type, code, AI tools and more.

Live: https://akramcrypto.github.io/design-index/

By akram.

## What it does

- 38 categories in the left rail, each with its real count
- search across every site from any page (`/` focuses the field)
- `A–Z` / `Newest` sort, shuffle for a random pick
- arrow keys move through results, Enter opens
- shareable links per category and per search

## Files

| file | what |
| --- | --- |
| `index.html` | the page |
| `style.css` | all styling |
| `app.js` | filtering, search, routing, rendering |
| `sites.json` | the data: 38 categories, 8,933 sites |
| `og.png` | social card |
| `*.woff2` | Bricolage Grotesque + JetBrains Mono (SIL OFL) |

No build step, no dependencies. `sites.json` is read once and filtered in the browser.

## Data

Every name, URL and description comes from a list that was actually read: the library behind thestocks.im (5,341 sites, 35 categories, read 20 Dec 2026) plus 3,592 sites added from public curated awesome-lists on GitHub (design, icons, fonts, illustration, stock, accessibility, UI kits, AI tools). Each added link was requested and confirmed to resolve before it was kept; dead links were dropped.

Deduplication is by site: one entry per domain, and one per project on multi-project hosts (a GitHub repo, a Figma community file). Names and descriptions are the source's own words; nothing was written to fill space. Tracking parameters were stripped from outbound links.
