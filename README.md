# AKRAM / INDEX

The internet, indexed. A curated index of **8,670 websites, tools and creative resources** across **54 categories**, with a page of its own for every one of them.

Live: https://akramcrypto.github.io/design-index/

By akram.

## What is here

- A sidebar that lists every category with its count, always visible.
- Dense numbered rows: name, description, category, domain. The row opens the site itself; the star saves it and the small mark at the end opens its page in the index.
- A page for every entry at `/s/<slug>/`: what the site is, its category, the outbound link, and eight neighbours from the same category.
- Search as you type, from the header or with `/`.
- Sort by **A-Z**, **Newest** (the entries that carry a date) or **Popular** (Tranco traffic rank).
- **Pricing filter** on every category page: free, paid, and the sites whose pricing is not recorded yet, with the count for each and a line saying how many are covered.
- **Saved list** in the browser: the star on any row, then `/saved/` to see them. "Share this list" builds a link that carries the list itself, so it needs no account and no server.
- **Most Searched**: the highest-traffic sites the index lists, at their own homepage.
- **News** at `/news/`, refreshed hourly from 17 feeds.
- Light and dark themes, and an English / Arabic interface with full right-to-left layout.

## How it is built

Static files, no framework, no build step on the client, no dependencies, no third-party code. Served by GitHub Pages from `main`.

| file | what |
| --- | --- |
| `index.html` | shell, header, sidebar and list containers (also the template every generated page starts from) |
| `style.css` | the design system, both themes and the RTL rules |
| `app.js` | data loading, search, routing, rendering, translations, the pricing filter |
| `fav.js` | the saved list: storage, the star buttons, the share token |
| `saved.js` | the `/saved/` page: the list, the share link, importing a shared list |
| `theme.js` | applies the saved language before first paint |
| `sites.json`, `sites-<n>.json` | the data: categories, resources, Tranco rank where one exists |
| `pricing.json` | free / paid for the sites whose pricing was checked |
| `tools/build_static.py` | the generator: site pages, category pages, news, logos, 404, sitemap, build stamp |
| `tools/test_site.py` | the deployed-site checks |

Every page is generated: `python3 tools/build_static.py` writes `s/`, `c/`, `saved/`, `news/`, `index.html`, `404.html`, `sitemap.xml` and `version.json`. The GitHub Action runs it on every push and hourly for the news, then commits the result.

Numbers on the pages are counted from the data at build time. None of them are typed in by hand.

All fonts are self-hosted: Bricolage, JetBrains Mono and IBM Plex Sans Arabic.
The header wordmark is drawn with `brand-mark.woff`, a 1.5 KB subset of Noto Sans
(SIL Open Font License) carrying only the glyphs in it, because none of the other
faces has them.

## Privacy

No cookies, no analytics, no third-party scripts, fonts or images. A page fetches only its own data files.

The only things stored in the browser are the visitor's choice of language (`idx-lang`) and their saved list (`idx-saved`). Nothing is sent anywhere, and a shared list travels in the link's fragment, which a server never receives.

Outbound links open in a new tab with `noopener noreferrer`.

## Checks

`python3 tools/test_site.py` runs against the deployed site, not the working copy: every category page, a sample of site pages, the sitemap, the assets, the copy guard and the 404.
