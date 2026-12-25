#!/usr/bin/env python3
"""New this week: what was actually added to the index in the last seven days.

    python3 tools/new_week.py

Run from tools/build_static.py. Every date here comes from the entry's own
`a` field, the day it was added; nothing is guessed and nothing is relative to
"now" except the seven-day window itself, which is the build date.

It writes:
  new/index.html   every entry added in the window, grouped by its real date
  a block for the home page, filled by build_static.main()

Entries without a recorded date are simply not new: they are left out rather
than shown with a made-up day.
"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WINDOW_DAYS = 7
HOME_ROWS = 6


def _added(sites, today=None):
    today = today or datetime.date.today()
    out = []
    for s in sites:
        a = (s.get('a') or '').strip()
        if not a:
            continue
        try:
            d = datetime.date.fromisoformat(a[:10])
        except ValueError:
            continue
        age = (today - d).days
        if 0 <= age <= WINDOW_DAYS:
            out.append((d, s))
    out.sort(key=lambda t: (t[0], t[1]['n'].lower()), reverse=True)
    return out


def _day_label(d):
    return d.strftime('%-d %b')


def block(sites, cats, today=None):
    """The home page block: the real count, the newest few, and the way in."""
    rows = _added(sites, today)
    if not rows:
        return ''
    catname = {i: c['name'] for i, c in enumerate(cats)}
    n = len(rows)
    items = []
    for d, s in rows[:HOME_ROWS]:
        cat = catname.get(s['c'][0], '') if s.get('c') else ''
        items.append(
            '<li class="nw-item"><a class="nw-a" href="./s/%s/">'
            '<span class="nw-n">%s</span>'
            '<span class="nw-m"><span class="nw-d" dir="ltr">%s</span>%s</span></a></li>'
            % (_slug(s), _esc(s['n']), _day_label(d),
               ('<span class="nw-c">%s</span>' % _esc(cat)) if cat else ''))
    return ('<section class="nw" id="new-week" aria-labelledby="nw-h">\n'
            '  <div class="nw-head"><h2 class="nw-h" id="nw-h">New this week</h2>'
            '<span class="nw-n2"><b dir="ltr">%s</b> added in the last seven days</span>'
            '<a class="nw-all" href="./new/">See all</a></div>\n'
            '  <ul class="nw-list">\n%s\n  </ul>\n</section>' % (f"{n:,}", '\n'.join(items)))


def page(cssver, favver, sites, cats, today=None):
    rows = _added(sites, today)
    catname = {i: c['name'] for i, c in enumerate(cats)}
    groups = []
    for d, s in rows:
        if not groups or groups[-1][0] != d:
            groups.append((d, []))
        groups[-1][1].append(s)
    parts = []
    for d, group in groups:
        lis = '\n'.join(
            '<li class="nw-item"><a class="nw-a" href="../../s/%s/">'
            '<span class="nw-n">%s</span><span class="nw-m"><span class="nw-c">%s</span></span></a></li>'
            % (_slug(s), _esc(s['n']), _esc(catname.get(s['c'][0], '') if s.get('c') else ''))
            for s in group)
        parts.append('<h2 class="nw-day"><span dir="ltr">%s</span> <span>%s</span></h2>\n<ul class="nw-list">\n%s\n</ul>'
                     % (_day_label(d), f"{len(group):,}", lis))
    body = '\n'.join(parts) or ('<p class="nw-empty" data-ar="لم يُضف شيء في آخر سبعة أيام.">'
                                 'Nothing has been added in the last seven days.</p>')
    page_html = SHELL.replace('__CSS__', cssver).replace('__FAV__', favver) \
                     .replace('__COUNT__', f"{len(rows):,}") \
                     .replace('__WINDOW__', str(WINDOW_DAYS)).replace('__BODY__', body)
    out = os.path.join(ROOT, 'new')
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page_html)
    return len(rows)


def _slug(s):
    import importlib.util
    if '_bs' not in globals():
        spec = importlib.util.spec_from_file_location('bs', os.path.join(ROOT, 'tools', 'build_static.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        globals()['_bs'] = mod
    return _bs.site_slug(s['u'], s['n'])


def _esc(v):
    if '_bs' not in globals():
        _slug({'u': 'https://x.example', 'n': 'x'})
    return _bs.esc(v)


SHELL = """<!doctype html>
<html lang="en" dir="ltr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>New this week | AKRAM / INDEX</title>
<meta name="description" content="Every design resource added to the index in the last __WINDOW__ days, with the day it was added.">
<link rel="canonical" href="https://akramcrypto.github.io/design-index/new/">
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
<main class="wrap nw-wrap">
  <div class="nw-page">
    <p class="kicker" data-ar="<b>جديد</b> &middot; __COUNT__ في سبعة أيام"><b>NEW</b> &middot; __COUNT__ in seven days</p>
    <h1 class="nw-h1" data-ar="جديد هذا الأسبوع">New this week</h1>
    <p class="nw-lead" data-ar="كل ما أُضيف إلى الفهرس في آخر __WINDOW__ أيام، تحت اليوم الذي أُضيف فيه. التواريخ تأتي من الفهرس نفسه.">Everything added to the index in the last __WINDOW__ days, under the day it was added. The dates come from the index itself.</p>
__BODY__
  </div>
</main>
<script src="../fav.js?v=__FAV__"></script>
<script>
/* The header is translated by fav.js. This page's own words are not, so they
   follow the same switch here: each one carries its Arabic in data-ar, and the
   swap runs whenever the document's lang or dir changes. */
(function () {
  function swap() {
    var ar = document.documentElement.getAttribute('lang') === 'ar';
    var els = document.querySelectorAll('[data-ar]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (!el.hasAttribute('data-en')) el.setAttribute('data-en', el.innerHTML);
      el.innerHTML = ar ? el.getAttribute('data-ar') : el.getAttribute('data-en');
    }
    document.title = ar ? 'جديد هذا الأسبوع | AKRAM / INDEX' : 'New this week | AKRAM / INDEX';
  }
  swap();
  new MutationObserver(swap).observe(document.documentElement,
    { attributes: true, attributeFilter: ['lang', 'dir'] });
})();
</script>
</body>
</html>
"""
