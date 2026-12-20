# AKRAM / INDEX

The internet, indexed. A curated index of **8,933 websites, tools and creative resources** across **38 categories**.

Live: https://akramcrypto.github.io/design-index/

By akram.

## What is here

- **Explore** — editorial home: hero search, recently added, categories, collections, random discovery.
- **Categories** — 38 shelves, every count computed from the data.
- **Search** — `⌘K` / `Ctrl K` or `/` opens the palette; type, arrow keys move, `↵` opens the site, `⌥↵` opens details. Full results page with category filters and sort.
- **Favorites** — saved in this browser (localStorage), never synced to an account.
- **Collections** — eight groups built from real categories for a job rather than a folder.
- **Details** — every resource has a drawer with its description, domain, categories, date and related entries, at a shareable `#/r/<id>` link.

Recently added only lists the 4,973 entries that carry a date; the rest have none in the source and are listed alphabetically.

## Stack

Static, no framework, no build step, no dependencies. GitHub Pages from `main` / root.

| file | what |
| --- | --- |
| `index.html` | shell, nav, palette and drawer containers |
| `style.css` | the design system and every component |
| `app.js` | index, search, routing, rendering, favorites |
| `sites.json` | the data: 38 categories, 8,933 resources |
| `og.png` | social card |
| `geist*.woff2` | Geist and Geist Mono, self-hosted |

## Data

Entries were collected from thestocks.im's library and from public curated lists that were actually fetched, then deduplicated by site and HTTP-checked one by one; links that did not resolve were dropped rather than shipped. Names and descriptions are the sources' own words. Counts in the UI are always computed from `sites.json`, never hardcoded.

To rebuild the counts after editing `sites.json`, no build step is needed: reload the page.
