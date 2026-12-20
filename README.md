# AKRAM / INDEX

The internet, indexed. A curated index of **8,949 websites, tools and creative resources** across **39 categories**.

Live: https://akramcrypto.github.io/design-index/

By akram.

## What is here

- A sidebar that lists every category with its count, always visible.
- Dense numbered rows: name, description, category, domain.
- Search as you type, from the header or with `/`.
- Sort by **A-Z**, **Newest** (the 4,973 entries that carry a date) or **Popular**.
- **Shuffle** opens a random entry.
- **Most Searched**: the 250 highest-traffic sites the index lists at their own homepage, ordered by Tranco traffic rank.

## How it is built

Static files, no framework, no build step, no dependencies, no third-party code. Served by GitHub Pages from `main`.

| file | what |
| --- | --- |
| `index.html` | shell, header, sidebar and list containers |
| `style.css` | the design system and every component |
| `app.js` | data loading, search, routing, rendering |
| `sites.json` | the data: 39 categories, 8,949 resources, Tranco rank where one exists |
| `og.png` | social card |

Fonts are self-hosted.

## Privacy

No cookies, no local or session storage, no analytics, no third-party scripts, fonts or images. The page fetches only its own `sites.json`. Outbound links open in a new tab with `noopener noreferrer`.
