#!/usr/bin/env python3
"""Regenerate the static category pages and sitemap from the current data file.

Run by .github/workflows/build.yml on every push to main, and safe to run locally.
It reads the data file named in data-current.txt (falling back to sites.json),
uses the root index.html as the page template, and writes c/<slug>/index.html for
every category plus sitemap.xml. Nothing else is touched.
"""
import json, os, re, html, hashlib, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = 'https://akramcrypto.github.io/design-index/'

def read_data_name():
    p = ROOT / 'data-current.txt'
    if p.exists():
        name = p.read_text(encoding='utf-8').strip()
        if name:
            return name
    return 'sites.json'

def css_version():
    p = ROOT / 'style.css'
    if not p.exists():
        return ''
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]


def app_version():
    p = ROOT / 'app.js'
    if not p.exists():
        return ''
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]

def share_tags(page):
    """One stable share card for every page, absolute so a crawler can fetch it."""
    img = BASE + 'og.png'
    page = re.sub(r'<meta property="og:image" content="[^"]*">',
                  '<meta property="og:image" content="%s">' % img, page, count=1)
    page = re.sub(r'<meta property="og:image:width" content="[^"]*">',
                  '<meta property="og:image:width" content="1200">', page, count=1)
    page = re.sub(r'<meta property="og:image:height" content="[^"]*">',
                  '<meta property="og:image:height" content="630">', page, count=1)
    page = re.sub(r'<meta name="twitter:card" content="[^"]*">',
                  '<meta name="twitter:card" content="summary_large_image">', page, count=1)
    if 'name="twitter:image"' in page:
        page = re.sub(r'<meta name="twitter:image" content="[^"]*">',
                      '<meta name="twitter:image" content="%s">' % img, page, count=1)
    else:
        page = page.replace('<meta name="twitter:card"',
                            '<meta name="twitter:image" content="%s">\n<meta name="twitter:card"' % img, 1)
    return page

def esc(s):
    return html.escape(s or '', quote=True)


def display_order(cats):
    """Most Searched first, children right after their parent: the same order the app uses."""
    order = [i for i, c in enumerate(cats) if c.get('parent') is None]
    ms = next((i for i, c in enumerate(cats) if c['id'] == 'most-searched'), -1)
    if ms > 0 and ms in order:
        order.remove(ms)
        order.insert(0, ms)
    seq = []
    for i in order:
        seq.append(i)
        seq.extend(j for j, c in enumerate(cats) if c.get('parent') == i)
    return seq


CROW = ('<li class="crow"><a href="./c/%s/"><span class="crow-n">%02d</span>'
        '<span class="crow-t">%s</span><span class="crow-c">%s</span>'
        '<span class="crow-s" dir="ltr">%s</span>'
        '<svg class="arw" viewBox="0 0 12 12"><path d="M2.5 9.5L9.5 2.5M4 2.5h5.5V8"/></svg></a></li>')


def root_rows(cats, sites, members, seq):
    out = []
    for pos, i in enumerate(seq):
        c = cats[i]
        mem = members.get(i, [])
        sample = '  \u00b7  '.join(sites[j]['n'] for j in mem[:3])
        out.append(CROW % (c['id'], pos + 1, esc(c['name']), f"{c['n']:,}", esc(sample)))
    return '\n'.join(out)


def write_404(root_html):
    """A real page, not a dead end: same head, same header, a search that works."""
    head = root_html[:root_html.index('</head>') + 7]
    head = head.replace('<title>Index \u00b7 design resources</title>',
                        '<title>Page not found | AKRAM / INDEX</title>')
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="That page is not here. Search the index of design resources instead.">',
                  head, count=1)
    head = re.sub(r'<meta property="og:title" content="[^"]*">',
                  '<meta property="og:title" content="Page not found | AKRAM / INDEX">', head, count=1)
    head = re.sub(r'<meta property="og:description" content="[^"]*">',
                  '<meta property="og:description" content="That page is not here. Search the index instead.">',
                  head, count=1)
    head = re.sub(r'<link rel="canonical"[^>]*>', '', head)
    body = """<body>
<header class="top">
  <a class="mark" href="./" aria-label="AKRAM / INDEX, home">
    <span class="mark-a">AKRAM</span><span class="mark-s">/</span><span class="mark-b">INDEX</span>
  </a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="./" aria-label="Home">
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span>
    </a>
  </div>
</header>
<main class="wrap" style="display:block">
  <div class="main" style="padding:56px 32px">
    <p class="kicker"><b>404</b> &middot; not found</p>
    <h1 id="title" style="margin:10px 0 6px">This page is not here</h1>
    <p style="color:var(--mute);max-width:52ch;line-height:1.6">The address may be mistyped, or the entry may have been removed from the index. Everything lives on the index page: 54 categories, searchable in one keystroke.</p>
    <p style="margin-top:22px"><a class="home-btn" href="./" style="display:inline-flex;text-decoration:none">Back to the index</a></p>
  </div>
</main>
<script>
  var q = document.getElementById('q');
  q.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter') return;
    var v = q.value.trim();
    if (v) location.href = './#/search/' + encodeURIComponent(v);
  });
</script>
</body>
</html>
"""
    (ROOT / '404.html').write_text(head + body, encoding='utf-8')


def main():
    data_name = read_data_name()
    data = json.loads((ROOT / data_name).read_text(encoding='utf-8'))
    cats, sites = data['categories'], data['sites']
    tpl = (ROOT / 'index.html').read_text(encoding='utf-8')
    ver = app_version()
    cssver = css_version()

    members = {}
    for i, s in enumerate(sites):
        for c in s['c']:
            members.setdefault(c, []).append(i)

    def row(i):
        s = sites[i]
        dom = (s['u'].split('//')[-1]).split('/')[0]
        if dom.startswith('www.'):
            dom = dom[4:]
        return ('<li class="row in"><a href="%s" rel="noopener" target="_blank">'
                '<span class="row-n">%s</span><span class="row-d">%s</span>'
                '<span class="row-u">%s</span></a></li>') % (esc(s['u']), esc(s['n']), esc(s['d']), esc(dom))

    def sidebar(active_id, up):
        out = ['<a class="cat%s" href="%s"><span class="cat-t">All resources</span>'
               '<span class="cat-n" dir="ltr">%s</span></a>'
               % ('' if active_id else ' is-on', up or './', f"{len(sites):,}")]
        for i, c in enumerate(cats):
            if c.get('parent') is not None:
                continue
            cls = 'cat' + (' is-on' if active_id == c['id'] else '')
            out.append('<a class="%s" href="%sc/%s/"><span class="cat-t">%s</span>'
                       '<span class="cat-n" dir="ltr">%s</span></a>'
                       % (cls, up, c['id'], esc(c['name']), f"{c['n']:,}"))
            for ch in cats:
                if ch.get('parent') == i:
                    cls2 = 'cat is-child' + (' is-on' if active_id == ch['id'] else '')
                    out.append('<a class="%s" href="%sc/%s/"><span class="cat-t">%s</span>'
                               '<span class="cat-n" dir="ltr">%s</span></a>'
                               % (cls2, up, ch['id'], esc(ch['name']), f"{ch['n']:,}"))
        return '\n'.join(out)

    today = datetime.date.today().isoformat()
    written = 0
    for idx, c in enumerate(cats):
        idn = members.get(idx, [])
        n = c['n']
        title = '%s - %s sites | AKRAM / INDEX' % (c['name'], f"{n:,}")
        desc = ('%s: %s design resources with a one-line description and a direct link, '
                'in the AKRAM / INDEX directory.' % (c['name'], f"{n:,}"))
        url = BASE + 'c/%s/' % c['id']
        page = tpl
        page = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), page, count=1, flags=re.S)
        page = re.sub(r'<meta name="description" content="[^"]*">',
                      '<meta name="description" content="%s">' % esc(desc), page, count=1)
        page = re.sub(r'<meta property="og:title" content="[^"]*">',
                      '<meta property="og:title" content="%s">' % esc(title), page, count=1)
        page = re.sub(r'<meta property="og:description" content="[^"]*">',
                      '<meta property="og:description" content="%s">' % esc(desc), page, count=1)
        page = re.sub(r'<meta property="og:url" content="[^"]*">',
                      '<meta property="og:url" content="%s">' % url, page, count=1)
        page = re.sub(r'<link rel="canonical"[^>]*>', '', page)
        page = share_tags(page)
        ld = json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": c['name'],
                         "numberOfItems": n,
                         "itemListElement": [{"@type": "ListItem", "position": k + 1,
                                              "name": sites[i]['n'], "url": sites[i]['u']}
                                             for k, i in enumerate(idn)]}, ensure_ascii=False)
        page = page.replace('</head>',
                            '<link rel="canonical" href="%s">\n'
                            '<script type="application/ld+json">%s</script>\n</head>' % (url, ld), 1)
        # relative assets, versioned from their own bytes so a deploy lands everywhere at once
        page = re.sub(r'app\.js(\?v=[0-9a-z]+)?', 'app.js?v=' + ver, page)
        page = re.sub(r'style\.css(\?v=[0-9a-z]+)?', 'style.css?v=' + cssver, page)
        for a in ['style.css', 'app.js', 'theme.js', 'favicon.svg', 'bricolage-latin.woff2',
                  'bricolage-latin-ext.woff2', 'jbmono-latin.woff2', 'jbmono-latin-ext.woff2',
                  'plex-arabic-400.woff2', 'plex-arabic-600.woff2', 'og.png']:
            page = page.replace('href="%s' % a, 'href="../../%s' % a).replace('src="%s' % a, 'src="../../%s' % a)
        page = re.sub(r'<nav class="rail"[^>]*>.*?</nav>',
                      '<nav class="rail" id="rail" aria-label="Categories">\n' + sidebar(c['id'], '../../') + '\n</nav>',
                      page, flags=re.S)
        page = re.sub(r'<ol class="list" id="list"[^>]*>.*?</ol>',
                      '<ol class="list" id="list" data-static="1">\n' + '\n'.join(row(i) for i in idn) + '\n</ol>',
                      page, flags=re.S)
        page = re.sub(r'<h1([^>]*)id="title"[^>]*>.*?</h1>',
                      lambda m: '<h1%sid="title">%s</h1>' % (m.group(1), esc(c['name'])), page, flags=re.S)
        page = page.replace('<body>', '<body data-cat="%d">' % idx, 1)
        # the served markup must carry real numbers before any script runs
        page = re.sub(r'(<span id="num">)[^<]*(</span>)', lambda m: m.group(1) + f"{n:,}" + m.group(2), page, count=1)
        page = re.sub(r'(<span id="foot-n">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(sites):,}" + m.group(2), page, count=1)
        page = re.sub(r'(<span id="foot-c">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(cats):,}" + m.group(2), page, count=1)
        d = ROOT / 'c' / c['id']
        d.mkdir(parents=True, exist_ok=True)
        (d / 'index.html').write_text(page, encoding='utf-8')
        written += 1

    # the root landing page doubles as the template: keep its served numbers honest too
    root = tpl
    root = re.sub(r'(<span id="num">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(sites):,}" + m.group(2), root, count=1)
    root = re.sub(r'(<span id="foot-n">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(sites):,}" + m.group(2), root, count=1)
    root = re.sub(r'(<span id="foot-c">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(cats):,}" + m.group(2), root, count=1)
    root = re.sub(r'app\.js(\?v=[0-9a-z]+)?', 'app.js?v=' + ver, root)
    root = re.sub(r'style\.css(\?v=[0-9a-z]+)?', 'style.css?v=' + cssver, root)
    root = share_tags(root)
    # the served markup carries the same rows, rail and counts as the category pages
    seq = display_order(cats)
    root = re.sub(r'(<ol class="list" id="list"[^>]*>).*?(</ol>)',
                  lambda m: m.group(1) + '\n' + root_rows(cats, sites, members, seq) + '\n' + m.group(2),
                  root, count=1, flags=re.S)
    root = re.sub(r'<nav class="rail"[^>]*>.*?</nav>',
                  '<nav class="rail" id="rail" aria-label="Categories">\n' + sidebar(None, './') + '\n</nav>',
                  root, count=1, flags=re.S)
    root = re.sub(r'(<p class="kicker" id="kicker">).*?(</p>)',
                  lambda m: m.group(1) + '<b>INDEX</b> &middot; %d categories' % len(cats) + m.group(2),
                  root, count=1, flags=re.S)
    if root != tpl:
        (ROOT / 'index.html').write_text(root, encoding='utf-8')
    write_404(root)

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm.append('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>' % (BASE, today))
    for c in cats:
        sm.append('  <url><loc>%sc/%s/</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>' % (BASE, c['id'], today))
    sm.append('</urlset>')
    (ROOT / 'sitemap.xml').write_text('\n'.join(sm) + '\n', encoding='utf-8')
    print('wrote %d category pages, %d sitemap urls, data=%s, app.js=%s' % (written, len(cats) + 1, data_name, ver))

if __name__ == '__main__':
    main()
