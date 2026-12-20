# Index

A working index of design resources: **5,341 sites across 35 categories**, kept in the same categories the source uses.

Live: https://akramcrypto.github.io/design-index/

## What it does

- 35 categories in the left rail, each with its real count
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
| `sites.json` | the data: 35 categories, 5,341 sites |
| `og.png` | social card |
| `*.woff2` | Bricolage Grotesque + JetBrains Mono (SIL OFL) |

No build step, no dependencies. `sites.json` is read once and filtered in the browser.

## Data

Every name, URL and description comes from the library behind [thestocks.im](https://thestocks.im/stock-photos), read on 20 December 2026. Nothing is invented: no added tags, ratings or descriptions. Duplicate entries listed in more than one category appear once, carrying every category they were filed under. Tracking parameters were stripped from outbound links.

Descriptions are the source's own words, not mine.
