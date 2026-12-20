# AKRAM / INDEX

The internet, indexed. A curated index of **8,949 websites, tools and creative resources** across **39 categories**.

Live: https://akramcrypto.github.io/design-index/

By akram.

## What is here

- A sidebar that lists every category with its count, always visible.
- Dense numbered rows: name, description, category, domain.
- Search as you type, from the header or with `/`.
- Sort by **A-Z**, **Newest** (the 4,973 entries that carry a date) or **Popular** (Tranco traffic rank).
- **Shuffle** opens a random entry.
- **Most Searched**: the 250 highest-traffic sites the index lists at their own homepage.
- Light and dark themes, and an English / Arabic interface with full right-to-left layout.

## How it is built

Static files, no framework, no build step, no dependencies, no third-party code. Served by GitHub Pages from `main`.

| file | what |
| --- | --- |
| `index.html` | shell, header, sidebar and list containers |
| `style.css` | the design system, both themes and the RTL rules |
| `app.js` | data loading, search, routing, rendering, translations |
| `theme.js` | applies the saved theme and language before first paint |
| `sites.json` | the data: 39 categories, 8,949 resources, Tranco rank where one exists |
| `og.png` | social card |

All fonts are self-hosted: Bricolage, JetBrains Mono and IBM Plex Sans Arabic.

## Privacy

No cookies, no analytics, no third-party scripts, fonts or images. The page fetches only its own `sites.json`. Outbound links open in a new tab with `noopener noreferrer`.

The only thing stored in the browser is the visitor's own choice of theme and language, in `localStorage` under `idx-theme` and `idx-lang`. Nothing else is stored, and nothing is sent anywhere.
