#!/usr/bin/env python3
"""Compare: pick two or three tools and see them side by side.

    python3 tools/compare.py

Run from tools/build_static.py after the site pages exist. It writes:

  compare/index.html   the page shell: a picker, an empty table, and the rules
  compare/index.json   the facts the table can actually fill

Only facts the index really holds go in: the price bucket from pricing.json, the
category the entry sits in, and the "what it is best at" line from the curated
alternatives data (plus, where that data says so, that a tool is open source).
An unknown value is left out of the table rather than printed as "not confirmed"
on every row: platform, for one, is not recorded anywhere in the index, so there
is no platform row at all.

The picker only offers entries that have something to compare, so a comparison
can never come out empty.
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

spec = importlib.util.spec_from_file_location('bs', os.path.join(ROOT, 'tools', 'build_static.py'))
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)
from alternatives_data import ALT

BASE = bs.BASE
esc = bs.esc
domain_of = bs.domain_of
site_slug = bs.site_slug
norm_url = bs.norm_url

FREE_WORD = {'free': 'Free', 'freemium': 'Has a free tier', 'paid': 'Paid'}
OSS_RE = re.compile(r'open[ -]?source|مفتوح المصدر', re.I)


def _alt_index():
    """Every tool the curated alternatives data describes, by lower-case name."""
    out = {}
    for tool, spec_ in ALT.items():
        out[tool.strip().lower()] = {
            'best': (spec_.get('best_en') or '').strip(),
            'best_ar': (spec_.get('best_ar') or '').strip(),
        }
        for name, why_en, why_ar in spec_.get('alts', []):
            rec = out.setdefault(name.strip().lower(), {'best': '', 'best_ar': ''})
            if why_en and not rec.get('why'):
                rec['why'] = why_en.strip()
                rec['why_ar'] = (why_ar or '').strip()
    return out


def build(cssver, favver):
    data = json.loads((bs.ROOT / bs.read_data_name()).read_text(encoding='utf-8'))
    cats, sites = data['categories'], data['sites']
    price = bs.load_pricing()
    alt = _alt_index()
    catname = {}
    for i, c in enumerate(cats):
        catname[i] = c['name']

    items = {}
    for s in sites:
        slug = site_slug(s['u'], s['n'])
        rec = alt.get((s['n'] or '').strip().lower(), {})
        pv = price.get(norm_url(s['u']))
        bucket = FREE_WORD.get(pv, '')
        best = rec.get('best') or ''
        why = rec.get('why') or ''
        if not bucket and not best and not why:
            continue          # nothing honest to put in a column
        text = ' '.join([best, why, s.get('d') or ''])
        items[slug] = {
            'n': s['n'],
            'd': domain_of(s['u']),
            'u': s['u'],
            'p': bucket,
            'pa': {'Free': 'مجاني', 'Has a free tier': 'خطة مجانية', 'Paid': 'مدفوع'}.get(bucket, ''),
            'c': catname.get(s['c'][0], '') if s.get('c') else '',
            'b': best[:220],
            'ba': (rec.get('best_ar') or '')[:240],
            'w': why[:220],
            'wa': (rec.get('why_ar') or '')[:240],
            'o': 1 if OSS_RE.search(text) else 0,
        }

    out = os.path.join(ROOT, 'compare')
    os.makedirs(out, exist_ok=True)
    payload = {'generated': bs.datetime.date.today().isoformat(), 'items': items}
    open(os.path.join(out, 'index.json'), 'w', encoding='utf-8').write(
        json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n')

    page = SHELL
    for k, v in (('__CSS__', cssver), ('__FAV__', favver), ('__COUNT__', f"{len(items):,}"),
                 ('__SITES__', f"{len(sites):,}")):
        page = page.replace(k, v)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
    print('  compare page: %d tools with facts to compare' % len(items))
    return len(items)


SHELL = """<!doctype html>
<html lang="en" dir="ltr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Compare tools | AKRAM / INDEX</title>
<meta name="description" content="Put two or three design tools side by side: price, free tier, what each one is best at.">
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="__BASE__compare/">
<link rel="stylesheet" href="../style.css?v=__CSS__">
<script src="../theme.js"></script>
</head>
<body>
<header class="top">
  <a class="mark" href="../" aria-label="AKRAM / INDEX, home" dir="ltr">
    <span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span>
  </a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <a class="saved-btn" href="../saved/" aria-label="Saved sites" title="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span></a>
    <a class="home-btn news-btn" href="../news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2zM10.4 6.2h3.4v6.2h-3.4M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
  </div>
</header>
<main class="wrap cmp-wrap">
  <div class="cmp">
    <p class="kicker"><b>COMPARE</b> &middot; __COUNT__ tools</p>
    <h1 class="cmp-h1">Two or three, side by side</h1>
    <p class="cmp-lead">Pick a tool, then another. The columns are the price, whether there is a free tier, the category it sits in, and what each one is best at. Nothing is invented: a fact the index does not hold is left out rather than guessed.</p>
    <div class="cmp-pick" id="cmp-pick">
      <label class="cmp-field">
        <span class="cmp-lbl">Add a tool</span>
        <input id="cmp-q" type="search" autocomplete="off" spellcheck="false" placeholder="Search __COUNT__ tools" aria-label="Search tools to compare">
      </label>
      <ul class="cmp-results" id="cmp-results" hidden></ul>
    </div>
    <div class="cmp-chips" id="cmp-chips"></div>
    <p class="cmp-note" id="cmp-note">Pick two tools to see them side by side.</p>
    <div class="cmp-table-wrap"><table class="cmp-table" id="cmp-table" hidden></table></div>
  </div>
</main>
<script src="../fav.js?v=__FAV__"></script>
<script src="../compare.js?v=__CSS__"></script>
</body>
</html>
"""
