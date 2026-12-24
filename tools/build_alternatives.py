#!/usr/bin/env python3
"""Build the "alternatives" pages: one per major tool, listing real substitutes
from the index with a reason for each.

    python3 tools/build_alternatives.py

Run after tools/build_static.py. It writes /alternatives/<slug>/ pages plus a hub
at /alternatives/, adds them to the sitemap, and links each page from the tool's
own site page so none of them is an orphan.

Only tools in tools/alternatives_data.py get a page, and only alternatives that
exist in the index are listed. Both languages are in the markup; the language
switch on the page shows one or the other.
"""
import importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
spec = importlib.util.spec_from_file_location('bs', os.path.join(ROOT, 'tools', 'build_static.py'))
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)
from alternatives_data import ALT

BASE = bs.BASE
PRICE_WORD = bs.PRICE_WORD
esc = bs.esc
domain_of = bs.domain_of
site_slug = bs.site_slug
norm_url = bs.norm_url

CSS_ADD = """
/* ---------- alternatives pages ----------
   both languages are in the markup; the language switch shows one of them */
.alt-lead{margin:14px 0 4px;max-width:62ch;line-height:1.65;color:var(--mute)}
.alt-best{margin:0 0 18px;max-width:62ch;line-height:1.7;color:var(--ink)}
.alt-h{margin:26px 0 12px;font-family:"JBM",monospace;font-size:10.5px;letter-spacing:.12em;
  text-transform:uppercase;color:var(--mute)}
.alt-list{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.alt-item{border:1px solid rgba(255,255,255,.10);border-radius:14px;background:rgba(255,255,255,.045);
  padding:14px 16px}
.alt-item a.alt-name{color:var(--ink);font-weight:600;text-decoration:none;font-size:1.02rem}
.alt-item a.alt-name:hover{color:var(--acc)}
.alt-why{margin:6px 0 8px;line-height:1.6;color:var(--mute);font-size:.94rem}
.alt-meta{font-family:"JBM",monospace;font-size:10px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--dim);display:flex;gap:14px;flex-wrap:wrap}
.alt-meta a{color:var(--dim);text-decoration:none}
.alt-meta a:hover{color:var(--acc)}
html[lang="ar"] .alt-lead,html[lang="ar"] .alt-best,html[lang="ar"] .alt-why{line-height:1.9}
html[lang="ar"] .alt-item a.alt-name{font-family:"PlexArabic","Bricolage",sans-serif}
.ar{display:none}
html[lang="ar"] .en{display:none}
html[lang="ar"] .ar{display:inline}
html[lang="ar"] .alt-lead .ar,html[lang="ar"] .alt-best .ar{display:block}
.en,html[lang="ar"] .ar{unicode-bidi:isolate}
"""

HEAD = """<!doctype html>
<html lang="en" dir="ltr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__DESC__">
<link rel="canonical" href="__URL__">
<meta property="og:title" content="__TITLE__">
<meta property="og:description" content="__DESC__">
<meta property="og:type" content="website">
<meta property="og:url" content="__URL__">
<meta property="og:image" content="__OG__">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B0B0C">
<link rel="icon" href="../../favicon.svg" type="image/svg+xml">
<script src="../../theme.js"></script>
<link rel="stylesheet" href="../../style.css?v=__CSS__">
<script type="application/ld+json">__LD__</script>
</head>
<body data-page="alt" data-base="../../">
<header class="top">
  <a class="mark" href="../../" aria-label="AKRAM / INDEX, home" dir="ltr"><span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span></a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="../../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <a class="saved-btn" href="../../saved/" aria-label="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span><span class="saved-n" hidden></span></a>
    <a class="home-btn news-btn" href="../../news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2z"/><path d="M10.4 6.2h3.4v6.2h-3.4"/><path d="M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
  </div>
</header>
<main class="site-main">
  <p class="site-crumb"><a href="../../">Index</a> <span aria-hidden="true">/</span> <a href="../">Alternatives</a> <span aria-hidden="true">/</span> <span>__NAME__</span></p>
  <h1 class="site-title"><span class="en">__NAME__ alternatives</span><span class="ar">بدائل __NAME_AR__</span></h1>
  <p class="alt-lead"><span class="en">What __NAME__ is best at, and what actually replaces it for the same job.</span><span class="ar">ما يبرع فيه __NAME_AR__، وما الذي يحلّ محله فعلًا في المهمة نفسها.</span></p>
  <p class="alt-best"><span class="en">__BEST_EN__</span><span class="ar">__BEST_AR__</span></p>
  <p class="alt-lead"><span class="en">__COUNT_EN__</span><span class="ar">__COUNT_AR__</span></p>
  <h2 class="alt-h"><span class="en">Real alternatives</span><span class="ar">بدائل حقيقية</span></h2>
  <ul class="alt-list">
__ITEMS__
  </ul>
  <p class="alt-lead"><a href="../../s/__SLUG__/"><span class="en">__NAME__ in the index</span><span class="ar">__NAME_AR__ في الفهرس</span></a></p>
  <footer class="foot">
    <p class="foot-a">By akram</p>
    <p class="foot-m"><a href="../">All alternatives pages</a></p>
  </footer>
</main>
<script src="../../fav.js?v=__FAV__"></script>
</body>
</html>
"""

ITEM = """    <li class="alt-item">
      <a class="alt-name" href="../../s/__SLUG__/">__NAME__</a>
      <p class="alt-why"><span class="en">__WHY_EN__</span><span class="ar">__WHY_AR__</span></p>
      <p class="alt-meta">__PRICE_SPAN__<span dir="ltr">__DOMAIN__</span><a href="__URL__" target="_blank" rel="noopener noreferrer">Visit</a></p>
    </li>"""

HUB = HEAD


def slug_of(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def main():
    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']
    # some names exist twice in the index (an old domain and the current one, or a
    # product page and a help page); the alternatives page has to point at the real one
    PREFER = {
        'sketch': 'sketch.com',
        'framer': 'framer.com',
        'adobe xd': 'products/xd.html',
        'figma': 'figma.com/',
        'notion': 'notion.so',
        'suno': 'suno.com/',
    }
    by_name = {}
    for s in sites:
        k = s['n'].strip().lower()
        want = PREFER.get(k)
        if k in by_name:
            if want and want in s['u'] and want not in by_name[k]['u']:
                by_name[k] = s
            continue
        by_name[k] = s
    price = bs.load_pricing()
    cssver, favver = bs.css_version(), bs.fav_version()

    built = []
    for tool, spec_ in ALT.items():
        t = by_name.get(tool.strip().lower())
        if not t:
            print('  skip %s: no entry in the index' % tool)
            continue
        rows = []
        for alt_name, why_en, why_ar in spec_['alts']:
            a = by_name.get(alt_name.strip().lower())
            if not a or a['u'] == t['u']:
                continue
            pv = price.get(norm_url(a['u']))
            # a known bucket is printed; an unknown one is left out rather than
            # repeated on every card as a disclaimer
            rows.append((a, why_en, why_ar, PRICE_WORD.get(pv, '')))
        if len(rows) < 4:
            print('  skip %s: only %d alternatives resolve' % (tool, len(rows)))
            continue
        built.append((tool, spec_, t, rows))

    os.makedirs(os.path.join(ROOT, 'alternatives'), exist_ok=True)
    urls = []
    for tool, spec_, t, rows in built:
        slug = spec_['slug']
        d = os.path.join(ROOT, 'alternatives', slug)
        os.makedirs(d, exist_ok=True)
        url = BASE + 'alternatives/%s/' % slug
        items = '\n'.join(ITEM
                          .replace('__SLUG__', site_slug(a['u'], a['n']))
                          .replace('__NAME__', esc(a['n']))
                          .replace('__WHY_EN__', esc(w_en[:1].upper() + w_en[1:]))
                          .replace('__WHY_AR__', esc(w_ar))
                          .replace('__PRICE_SPAN__', ('<span>%s</span>' % esc(pw)) if pw else '')
                          .replace('__DOMAIN__', esc(domain_of(a['u'])))
                          .replace('__URL__', esc(a['u']))
                          for a, w_en, w_ar, pw in rows)
        title = '%s alternatives: %d real substitutes | AKRAM / INDEX' % (tool, len(rows))
        desc = ('%s: %s Alternatives listed here: %s.'
                % (tool, spec_['best_en'], ', '.join(a['n'] for a, _, _, _ in rows)))[:300]
        ld = json.dumps({
            '@context': 'https://schema.org', '@type': 'ItemList',
            'name': '%s alternatives' % tool, 'url': url,
            'numberOfItems': len(rows),
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': a['n'], 'url': a['u']}
                                for i, (a, _, _, _) in enumerate(rows)],
        }, ensure_ascii=False, separators=(',', ':'))
        page = HEAD
        for k, v in (('__TITLE__', esc(title)), ('__DESC__', esc(desc)), ('__URL__', url),
                     ('__OG__', BASE + 'og.png'), ('__CSS__', cssver), ('__FAV__', favver),
                     ('__LD__', ld), ('__NAME__', esc(tool)), ('__NAME_AR__', esc(tool)),
                     ('__BEST_EN__', esc(spec_['best_en'][:1].upper() + spec_['best_en'][1:])),
                     ('__BEST_AR__', esc(spec_['best_ar'])),
                     ('__COUNT_EN__', esc('%d alternatives below, each one checked to do the same job.' % len(rows))),
                     ('__COUNT_AR__', esc('%d بدائل أدناه، كل واحد منها يؤدي المهمة نفسها.' % len(rows))),
                     ('__ITEMS__', items), ('__SLUG__', site_slug(t['u'], t['n']))):
            page = page.replace(k, v)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
        urls.append(url)
        # link it from the tool's own page so the alternatives page is reachable
        sp = os.path.join(ROOT, 's', site_slug(t['u'], t['n']), 'index.html')
        if os.path.exists(sp):
            html = open(sp, encoding='utf-8').read()
            link = ('<p class="site-alt"><a href="../../alternatives/%s/">'
                    '<span class="en">%s alternatives</span>'
                    '<span class="ar">بدائل %s</span></a></p>\n  ' % (slug, esc(tool), esc(tool)))
            if 'class="site-alt"' not in html:
                html = html.replace('<h2 class="rel-h">', link + '<h2 class="rel-h">', 1)
                open(sp, 'w', encoding='utf-8').write(html)

    # hub page
    lis = '\n'.join('<li><a href="%s/"><span class="rel-n">%s</span><span class="rel-d">%d alternatives</span></a></li>'
                    % (spec_['slug'], esc(tool), len(rows)) for tool, spec_, t, rows in built)
    hub = HEAD
    for k, v in (('__TITLE__', 'Alternatives for the tools designers use | AKRAM / INDEX'),
                 ('__DESC__', 'Pick a tool and see what genuinely replaces it, from the index.'),
                 ('__URL__', BASE + 'alternatives/'), ('__OG__', BASE + 'og.png'),
                 ('__CSS__', cssver), ('__FAV__', favver),
                 ('__LD__', json.dumps({'@context': 'https://schema.org', '@type': 'CollectionPage',
                                        'name': 'Alternatives', 'url': BASE + 'alternatives/'})),
                 ('__NAME__', 'Alternatives'), ('__NAME_AR__', 'البدائل'),
                 ('__BEST_EN__', 'One page per tool people actually look for alternatives to, with the reason each substitute works.'),
                 ('__BEST_AR__', 'صفحة لكل أداة يبحث الناس عن بدائل لها، مع سبب نجاح كل بديل.'),
                 ('__COUNT_EN__', '%d tools so far.' % len(built)),
                 ('__COUNT_AR__', '%d أداة حتى الآن.' % len(built)),
                 ('__ITEMS__', lis), ('__SLUG__', '')):
        hub = hub.replace(k, v)
    hub = hub.replace('<h2 class="alt-h"><span class="en">Real alternatives</span><span class="ar">بدائل حقيقية</span></h2>', '')
    hub = hub.replace('<p class="alt-lead"><a href="../../s//">', '<p class="alt-lead" hidden><a href="../../">')
    hub = hub.replace('<ul class="alt-list">', '<ul class="rel">')
    # the hub sits one level deep, not two: every asset path in HEAD was written
    # for /alternatives/<slug>/ and has to lose one '../' here or the page loads
    # with no stylesheet at all
    hub = hub.replace('"../../', '"../')
    open(os.path.join(ROOT, 'alternatives', 'index.html'), 'w', encoding='utf-8').write(hub)
    urls.insert(0, BASE + 'alternatives/')

    # sitemap
    smp = os.path.join(ROOT, 'sitemap.xml')
    sm = open(smp, encoding='utf-8').read()
    add = ''.join('<url><loc>%s</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>' % u
                  for u in urls if u not in sm)
    if add:
        sm = sm.replace('</urlset>', add + '</urlset>')
        open(smp, 'w', encoding='utf-8').write(sm)

    # stylesheet, once
    css = os.path.join(ROOT, 'style.css')
    body = open(css, encoding='utf-8').read()
    if 'alternatives pages' not in body:
        open(css, 'a', encoding='utf-8').write(CSS_ADD)
        print('  added alternatives CSS')

    print('built %d alternatives pages + hub, %d sitemap urls' % (len(built), len(urls)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
