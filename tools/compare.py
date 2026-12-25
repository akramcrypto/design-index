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


def norm_name(n):
    """The same tool is listed as "Figma" in the curated data and as
    "Figma (Figma file)" in the index, so names are matched with any
    parenthetical and any extra space removed."""
    n = re.sub(r'\s*\([^)]*\)\s*', ' ', n or '')
    return re.sub(r'\s+', ' ', n).strip().lower()


def _alt_index():
    """Every tool the curated alternatives data describes, by lower-case name."""
    out = {}
    for tool, spec_ in ALT.items():
        out[norm_name(tool)] = {
            'best': (spec_.get('best_en') or '').strip(),
            'best_ar': (spec_.get('best_ar') or '').strip(),
        }
        for name, why_en, why_ar in spec_.get('alts', []):
            rec = out.setdefault(norm_name(name), {'best': '', 'best_ar': ''})
            if why_en and not rec.get('why'):
                rec['why'] = why_en.strip()
                rec['why_ar'] = (why_ar or '').strip()
    return out


def _js_version():
    """The script's own hash, so editing compare.js busts the cache.

    Riding the CSS hash meant an updated compare.js kept the old URL and a
    returning browser kept running the old code."""
    import hashlib, os
    p = os.path.join(ROOT, 'compare.js')
    return hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]


def build(cssver, favver):
    data = json.loads((bs.ROOT / bs.read_data_name()).read_text(encoding='utf-8'))
    cats, sites = data['categories'], data['sites']
    price = bs.load_pricing()
    alt = _alt_index()
    catname = {}
    for i, c in enumerate(cats):
        catname[i] = c['name']

    # one entry per tool: a name that appears twice resolves to the one that is
    # the real entry (plain name, bare domain, a known price), and every other
    # slug becomes an alias pointing at it, so a link from any of its pages works
    from urllib.parse import urlsplit as _us
    def score(s):
        pts = 0
        if not re.search(r'\(', s.get('n') or ''):
            pts += 4
        if not _us(s['u']).path.strip('/'):
            pts += 2
        if price.get(norm_url(s['u'])) in FREE_WORD:
            pts += 2
        if s.get('a'):
            pts += 1
        return pts

    groups = {}
    for s in sites:
        groups.setdefault(norm_name(s['n']), []).append(s)

    items = {}
    aliases = {}
    for key, group in groups.items():
        if not key:
            continue
        best_site = max(group, key=lambda x: (score(x), -len(x['u'])))
        rec = alt.get(key, {})
        pv = price.get(norm_url(best_site['u']))
        bucket = FREE_WORD.get(pv, '')
        # a sentence in a cell starts with a capital, like every other line the
        # site generates
        best = rec.get('best') or ''
        why = rec.get('why') or ''
        best = best[:1].upper() + best[1:] if best else ''
        why = why[:1].upper() + why[1:] if why else ''
        text = ' '.join([best, why, best_site.get('d') or ''])
        slug = site_slug(best_site['u'], best_site['n'])
        for other in group:
            other_slug = site_slug(other['u'], other['n'])
            if other_slug != slug:
                aliases[other_slug] = slug
        if not bucket and not best and not why:
            continue          # nothing honest to put in a column
        items[slug] = {
            'n': best_site['n'],
            'd': domain_of(best_site['u']),
            'u': best_site['u'],
            'p': bucket,
            'pa': {'Free': 'مجاني', 'Has a free tier': 'خطة مجانية', 'Paid': 'مدفوع'}.get(bucket, ''),
            'c': catname.get(best_site['c'][0], '') if best_site.get('c') else '',
            'b': best[:220],
            'ba': (rec.get('best_ar') or '')[:240],
            'w': why[:220],
            'wa': (rec.get('why_ar') or '')[:240],
            'o': 1 if OSS_RE.search(text) else 0,
        }

    out = os.path.join(ROOT, 'compare')
    os.makedirs(out, exist_ok=True)
    # only aliases whose target survived (a tool with no facts is not offered)
    aliases = {k: v for k, v in aliases.items() if v in items}
    payload = {'generated': bs.datetime.date.today().isoformat(), 'items': items,
               'aliases': aliases}
    open(os.path.join(out, 'index.json'), 'w', encoding='utf-8').write(
        json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n')

    page = SHELL
    for k, v in (('__CSS__', cssver), ('__FAV__', favver), ('__JS__', _js_version()), ('__COUNT__', f"{len(items):,}"),
                 ('__SITES__', f"{len(sites):,}")):
        page = page.replace(k, v)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
    print('  compare page: %d tools with facts to compare (%d duplicate slugs point at them)'
          % (len(items), len(aliases)))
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
    <p class="kicker" data-ar="<b>مقارنة</b> &middot; __COUNT__ أداة"><b>COMPARE</b> &middot; __COUNT__ tools</p>
    <h1 class="cmp-h1" data-ar="اثنتان أو ثلاث، جنبًا إلى جنب">Two or three, side by side</h1>
    <p class="cmp-lead" data-ar="اختر أداة، ثم أخرى. الأعمدة هي السعر، وهل هناك خطة مجانية، والفئة التي تنتمي إليها، والأفضل في كل واحدة. لا شيء مُختلق: أي حقيقة لا يحملها الفهرس تُترك خارجًا بدل تخمينها.">Pick a tool, then another. The columns are the price, whether there is a free tier, the category it sits in, and what each one is best at. Nothing is invented: a fact the index does not hold is left out rather than guessed.</p>
    <div class="cmp-pick" id="cmp-pick">
      <label class="cmp-field">
        <span class="cmp-lbl" data-ar="أضف أداة">Add a tool</span>
        <input id="cmp-q" type="search" autocomplete="off" spellcheck="false" placeholder="Search __COUNT__ tools" data-ar-ph="ابحث في __COUNT__ أداة" aria-label="Search tools to compare">
      </label>
      <ul class="cmp-results" id="cmp-results" hidden></ul>
    </div>
    <div class="cmp-chips" id="cmp-chips"></div>
    <p class="cmp-note" id="cmp-note">Pick two tools to see them side by side.</p>
    <div class="cmp-table-wrap"><table class="cmp-table" id="cmp-table" hidden></table></div>
  </div>
</main>
<script src="../fav.js?v=__FAV__"></script>
<script src="../compare.js?v=__JS__"></script>
<script>
/* The header is translated by fav.js. This page's own words follow the same
   switch: each carries its Arabic in data-ar (or data-ar-ph for a placeholder)
   and the swap runs whenever the document's lang or dir changes. */
(function () {
  function swap() {
    var ar = document.documentElement.getAttribute('lang') === 'ar';
    var els = document.querySelectorAll('[data-ar],[data-ar-ph]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (el.hasAttribute('data-ar')) {
        if (!el.hasAttribute('data-en')) el.setAttribute('data-en', el.innerHTML);
        el.innerHTML = ar ? el.getAttribute('data-ar') : el.getAttribute('data-en');
      }
      if (el.hasAttribute('data-ar-ph')) {
        if (!el.hasAttribute('data-en-ph')) el.setAttribute('data-en-ph', el.getAttribute('placeholder'));
        el.setAttribute('placeholder', ar ? el.getAttribute('data-ar-ph') : el.getAttribute('data-en-ph'));
      }
    }
    document.title = ar ? 'مقارنة | AKRAM / INDEX' : 'Compare | AKRAM / INDEX';
  }
  swap();
  new MutationObserver(swap).observe(document.documentElement,
    { attributes: true, attributeFilter: ['lang', 'dir'] });
})();
</script>
</body>
</html>
"""
