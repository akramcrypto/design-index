#!/usr/bin/env python3
"""Regenerate the static category pages and sitemap from the current data file.

Run by .github/workflows/build.yml on every push to main, and safe to run locally.
It reads the data file named in data-current.txt (falling back to sites.json),
uses the root index.html as the page template, and writes c/<slug>/index.html for
every category plus sitemap.xml. Nothing else is touched.
"""
import json, os, re, html, hashlib, datetime, pathlib, shutil, time
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = 'https://akramcrypto.github.io/design-index/'

# One stamp per build. Every page bakes it into its head and the build writes
# version.json with it: a page served from the browser cache can then notice it is
# older than what is deployed and reload itself once.
BUILD = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')

VCHECK_JS = (
    "(function(){var m=document.querySelector('meta[name=\"build\"]');if(!m)return;"
    "var me=m.getAttribute('content');"
    "function go(){try{"
    "fetch('%sversion.json?t='+Date.now(),{cache:'no-store'}).then(function(r){"
    "return r.ok?r.json():null;}).then(function(d){"
    "if(!d||!d.build||d.build===me)return;"
    "var n=0;try{n=parseInt(sessionStorage.getItem('vb-n')||'0',10);"
    "if(n>=2)return;"
    "if(sessionStorage.getItem('vb-b')===d.build)return;"
    "sessionStorage.setItem('vb-n',String(n+1));"
    "sessionStorage.setItem('vb-b',d.build);}catch(e){}"
    "var s=location.search,q=s?(s+'&'):'?';"
    "location.replace(location.pathname+q+'vb='+encodeURIComponent(d.build)+(location.hash||''));"
    "}).catch(function(){});}catch(e){}}"
    "if(document.readyState==='complete'){setTimeout(go,800);}"
    "else{window.addEventListener('load',function(){setTimeout(go,800);});}})();")


def strip_vcheck(html):
    """Remove a previous build's stamp and check, so a rebuild never stacks them."""
    html = re.sub(r'<meta name="build" content="[^"]*">\n?', '', html)
    html = re.sub(r'<script>\(function\(\)\{var m=document\.querySelector.*?</script>\n?',
                  '', html, flags=re.S)
    return html


def vcheck(prefix):
    """The build stamp and the one-shot freshness check, for one page depth."""
    return ('<meta name="build" content="%s">\n<script>%s</script>\n</head>'
            % (BUILD, VCHECK_JS % prefix))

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


def fav_version():
    p = ROOT / 'fav.js'
    if not p.exists():
        return ''
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]


def saved_version():
    p = ROOT / 'saved.js'
    if not p.exists():
        return ''
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]

def account_version():
    p = ROOT / 'account.js'
    if not p.exists():
        return ''
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]


def firebase_config():
    """The public web config, if the owner has created a Firebase project.

    Absent means the site ships exactly as before: no sign-in button anywhere,
    favourites in the browser. The file holds only the public web keys - never a
    service account."""
    p = ROOT / 'tools' / 'firebase_config.json'
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return None
    need = ('apiKey', 'authDomain', 'projectId', 'appId')
    if not all(d.get(k) for k in need):
        return None
    return {k: d[k] for k in need + ('storageBucket', 'messagingSenderId') if d.get(k)}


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


def write_404(root_html, ncats):
    """A real page, not a dead end: same head, same header, a search that works."""
    head = root_html[:root_html.index('</head>') + 7]
    # GitHub Pages serves this file from whatever path was asked for, so a
    # relative stylesheet path resolves one level too deep and the page renders
    # as bare HTML. A base tag pins every relative asset to the site root.
    head = head.replace('<head>', '<head>\n<base href="%s">' % BASE, 1)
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
  <a class="mark" href="./" aria-label="AKRAM / INDEX, home" dir="ltr">
    <span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span>
  </a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="./" aria-label="Home">
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span>
    </a>
    <a class="saved-btn" href="saved/" aria-label="Saved sites" title="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span><span class="saved-n" hidden></span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
    <a class="home-btn news-btn" href="news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2z"/><path d="M10.4 6.2h3.4v6.2h-3.4"/><path d="M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
  </div>
</header>
<main class="wrap" style="display:block">
  <div class="main" style="padding:56px 32px">
    <p class="kicker"><b>404</b> &middot; not found</p>
    <h1 id="title" style="margin:10px 0 6px">This page is not here</h1>
    <p style="color:var(--mute);max-width:52ch;line-height:1.6">The address may be mistyped, or the entry may have been removed from the index. Everything lives on the index page: __NCATS__ categories, searchable in one keystroke.</p>
    <p style="margin-top:22px"><a class="home-btn" href="./" style="display:inline-flex;text-decoration:none">Back to the index</a></p>
  </div>
</main>
<script src="fav.js?v=__FAV__"></script>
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
    body = body.replace('__NCATS__', f"{ncats:,}")
    (ROOT / '404.html').write_text(head.replace('</head>', vcheck('')) + body.replace('__FAV__', fav_version()),
                                    encoding='utf-8')



# ---------------------------------------------------------------- news ----
# One place to edit the feeds. Verified working: The Verge (Atom), TechCrunch,
# Ars Technica, Hacker News, OpenAI, Hugging Face.
FEEDS = [
    # name, url, and a note on what it is. Verified to parse; a feed that fails is
    # skipped for that run and never breaks the build.
    ('The Verge', 'https://www.theverge.com/rss/index.xml'),          # Atom
    ('TechCrunch', 'https://techcrunch.com/feed/'),                    # RSS, needs a browser UA
    ('Ars Technica', 'https://feeds.arstechnica.com/arstechnica/index'),
    ('Hacker News', 'https://hnrss.org/frontpage'),
    ('OpenAI', 'https://openai.com/blog/rss.xml'),
    ('Hugging Face', 'https://huggingface.co/blog/feed.xml'),
    ('MIT Technology Review', 'https://www.technologyreview.com/feed/'),
    ('Wired', 'https://www.wired.com/feed/rss'),
    ('Engadget', 'https://www.engadget.com/rss.xml'),
    ('The Register', 'https://www.theregister.com/headlines.atom'),    # Atom
    ('Google DeepMind', 'https://deepmind.google/blog/rss.xml'),
    ('GitHub Blog', 'https://github.blog/feed/'),
    ('Smashing Magazine', 'https://www.smashingmagazine.com/feed/'),   # design
    ('CSS-Tricks', 'https://css-tricks.com/feed/'),                    # design
    ('NN/g', 'https://www.nngroup.com/feed/rss/'),                     # UX research
    ('web.dev', 'https://web.dev/feed.xml'),                           # design/front-end
    ('A List Apart', 'https://alistapart.com/main/feed/'),             # design
]
NEWS_WINDOW_DAYS = 7   # rolling window: everything the feeds return inside it is kept
NEWS_FIRST_PAGE = 30   # cards rendered into the HTML; the rest load on demand
NEWS_UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
           '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36')


def _strip_html(text):
    text = re.sub(r'<[^>]+>', ' ', text or '')
    text = (text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
                .replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' '))
    return re.sub(r'\s+', ' ', text).strip()


def _parse_feed(raw, source):
    import xml.etree.ElementTree as ET
    out = []
    root = ET.fromstring(raw)
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    entries = root.findall('.//item') or root.findall('.//a:entry', ns)
    for e in entries:
        def t(tag, _ns=None):
            if tag.startswith('a:'):
                el = e.find(tag, _ns or ns)
            else:
                el = e.find(tag)
                if el is None:
                    el = e.find('{%s}%s' % (ns['a'], tag))
            return (el.text or '').strip() if el is not None and el.text else ''
        title = _strip_html(t('title'))
        link = t('link')
        if not link:
            le = e.find('a:link', ns)
            if le is not None:
                link = le.get('href', '')
        rawdesc = t('description') or t('a:summary', ns) or t('a:content', ns)
        desc = _strip_html(rawdesc)
        img = ''
        # the feed's own image, in the order feeds actually use
        for tag, attr in (('enclosure', 'url'), ('{http://search.yahoo.com/mrss/}thumbnail', 'url'),
                          ('{http://search.yahoo.com/mrss/}content', 'url')):
            el = e.find(tag)
            if el is not None and el.get(attr):
                if tag != 'enclosure' or (el.get('type', '').startswith('image') or
                                          re.search(r'\.(jpe?g|png|webp|gif|avif)$', el.get(attr, ''), re.I)):
                    img = el.get(attr)
                    break
        if not img:
            m = re.search(r'<img[^>]+src=[\'"]([^\'"]+)', rawdesc or '', re.I)
            if m:
                img = m.group(1)
        if not img:
            le = e.find('a:link', ns)
            for lk in e.findall('a:link', ns):
                if lk.get('rel') == 'enclosure' and lk.get('href'):
                    img = lk.get('href')
                    break
        date = t('pubDate') or t('a:updated', ns) or t('a:published', ns)
        if not title or not link:
            continue
        out.append({'s': source, 't': title[:180], 'u': link, 'd': desc[:260], 'p': date, 'i': img})
    return out


def fetch_news():
    import urllib.request, email.utils, datetime
    items, failed = [], []
    for name, url in FEEDS:
        got, last = [], ''
        # two attempts: a single timeout or 503 is not a dead feed
        for attempt in (1, 2):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': NEWS_UA,
                                                           'Accept': 'application/rss+xml,application/xml,text/xml,*/*'})
                with urllib.request.urlopen(req, timeout=25) as r:
                    raw = r.read()
                got = _parse_feed(raw, name)
                last = 'empty feed' if not got else ''
                if got:
                    break
            except Exception as exc:
                last = str(exc)
        if got:
            items.extend(got)
            print('%-14s %d items' % (name, len(got)))
        else:
            failed.append(name)
            print('%-14s FAILED %s' % (name, last))

    def stamp(it):
        try:
            return email.utils.parsedate_to_datetime(it['p']).timestamp()
        except Exception:
            return 0
    for it in items:
        try:
            it['ts'] = int(email.utils.parsedate_to_datetime(it['p']).timestamp())
        except Exception:
            it['ts'] = 0
    seen, uniq = set(), []
    for it in sorted(items, key=lambda x: -x['ts']):
        key = it['u'].split('?')[0].rstrip('/')
        if key in seen:
            continue
        seen.add(key)
        uniq.append(it)
    # a rolling window, not a selection: everything published inside it is kept
    import time as _time
    cutoff = int(_time.time()) - NEWS_WINDOW_DAYS * 86400
    uniq = [it for it in uniq if (it.get('ts') or 0) >= cutoff]
    path = ROOT / 'news.json'
    old = []
    if path.exists():
        try:
            old = json.loads(path.read_text(encoding='utf-8')).get('items', [])
        except Exception:
            old = []
    if not uniq:
        print('no items fetched; keeping the existing news.json untouched')
        return old, failed
    # merge: new items first, then anything still recent from the previous run
    merged, keys = [], set()
    for it in uniq + old:
        k = it['u'].split('?')[0].rstrip('/')
        if k in keys:
            continue
        keys.add(k)
        merged.append(it)
    merged = [it for it in merged if (it.get('ts') or 0) >= cutoff]
    path.write_text(json.dumps({'updated': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                                'items': merged}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('wrote news.json with %d items' % len(merged))
    return merged, failed


NEWS_ITEM = ('<li class="ncard"><a class="ncard-a" href="%s" target="_blank" rel="noopener noreferrer">'
             '%s'
             '<span class="nbody">'
             '<span class="nhead">%s</span>'
             '<span class="nmeta"><span class="nsrc">%s</span><span class="ntime" data-ts="__TS__">%s</span></span>'
             '<span class="nopen" data-src="%s">Read on %s</span>'
             '</span></a></li>')


def _thumb(img, source, logos=None):
    if img:
        return ('<span class="nthumb"><img src="%s" alt="" width="480" height="270" loading="lazy" '
                'decoding="async" referrerpolicy="no-referrer" '
                'onerror="this.parentNode.classList.add(\'nthumb-ph\');this.remove()"></span>') % esc(img)
    logo = (logos or {}).get(source)
    if logo:
        px = min(64, int(logo.get('px') or 64))
        return ('<span class="nthumb nthumb-ph"><img class="nlogo-img" src="../assets/logos/%s" '
                'alt="" width="%d" height="%d" loading="lazy" decoding="async"></span>') % (esc(logo['f']), px, px)
    return '<span class="nthumb nthumb-ph" aria-hidden="true"></span>'


NLOGO = '<svg class="nlogo" viewBox="0 0 64 64" aria-hidden="true"><rect x="14" y="14" width="8" height="36" rx="4" fill="#FF4A1C"/><rect x="27" y="14" width="8" height="36" rx="4" fill="#EDEAE3"/><rect x="40" y="14" width="8" height="24" rx="4" fill="#EDEAE3"/></svg>'


NMORE_CSS = (
    '.nmeta #ncount,.nmeta #nupdl{white-space:nowrap}'
    '.nthumb-ph .nlogo-img{max-width:64px;max-height:64px;object-fit:contain;display:block}'
    '@media (max-width:640px){.nthumb-ph .nlogo-img{max-width:56px;max-height:56px}}'
    '.nthumb-ph .nlogo{width:72px;height:72px;display:block;opacity:.94}'
    '@media (max-width:640px){.nthumb-ph .nlogo{width:58px;height:58px}}'
    '.nmore-wrap{margin:28px 0 0;text-align:center}.nmore{font:inherit;font-size:.9rem;color:var(--ink);background:rgba(255,255,255,.07);border:1px solid var(--hair);border-radius:999px;padding:11px 22px;cursor:pointer;transition:background .16s var(--ease),border-color .16s var(--ease)}.nmore:hover{background:rgba(255,255,255,.13);border-color:rgba(255,255,255,.28)}.nmore[disabled]{opacity:.6;cursor:default}'
)


def build_news_page(tpl):
    import datetime
    path = ROOT / 'news.json'
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding='utf-8'))
    items = data.get('items', [])
    head = tpl[:tpl.index('</head>') + 7]
    head = head.replace('<title>Index · design resources</title>',
                        '<title>News · technology and AI | AKRAM / INDEX</title>')
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="The latest technology and AI stories, updated hourly from The Verge, TechCrunch, Ars Technica, Hacker News, OpenAI and Hugging Face.">', head, count=1)
    head = re.sub(r'<meta property="og:title" content="[^"]*">',
                  '<meta property="og:title" content="News · technology and AI | AKRAM / INDEX">', head, count=1)
    head = re.sub(r'<meta property="og:description" content="[^"]*">',
                  '<meta property="og:description" content="The latest technology and AI stories, updated hourly.">', head, count=1)
    head = re.sub(r'<link rel="canonical"[^>]*>', '', head)
    head = re.sub(r'app\.js(\?v=[0-9a-z]+)?', 'app.js?v=' + app_version(), head)
    head = re.sub(r'style\.css(\?v=[0-9a-z]+)?', 'style.css?v=' + css_version(), head)
    # the page is served from /news/, so every asset it points at lives one level up
    for asset in ['style.css', 'app.js', 'theme.js', 'favicon.svg', 'og.png',
                  'bricolage-latin.woff2', 'bricolage-latin-ext.woff2',
                  'jbmono-latin.woff2', 'jbmono-latin-ext.woff2',
                  'plex-arabic-400.woff2', 'plex-arabic-600.woff2',
                  'manifest.webmanifest', 'pwa.js', 'icon-192.png', 'icon-512.png']:
        head = head.replace('href="%s' % asset, 'href="../%s' % asset)
        head = head.replace('src="%s' % asset, 'src="../%s' % asset)
    ld = json.dumps({"@context": "https://schema.org", "@type": "ItemList",
                     "name": "News · technology and AI", "numberOfItems": len(items),
                     "itemListElement": [{"@type": "ListItem", "position": k + 1, "name": it['t'],
                                          "url": it['u']} for k, it in enumerate(items[:50])]},
                    ensure_ascii=False)
    # the load-more control lives in the generated page, so it ships with it
    nmore = ('<style>%s</style>\n' % NMORE_CSS)
    head = head.replace('</head>', '<link rel="canonical" href="%snews/">\n'
                        '<script type="application/ld+json">%s</script>\n%s%s</head>'
                        % (BASE, ld, nmore, vcheck('../')), 1)

    logos = logos_norm()
    days, order = {}, []
    total = len(items)
    first = items[:NEWS_FIRST_PAGE]
    for it in first:
        try:
            day = datetime.datetime.utcfromtimestamp(it['ts']).strftime('%Y-%m-%d') if it.get('ts') else 'Undated'
        except Exception:
            day = 'Undated'
        if day not in days:
            days[day] = []
            order.append(day)
        days[day].append(it)
    body = []
    for day in order:
        label = day
        try:
            d = datetime.datetime.strptime(day, '%Y-%m-%d')
            label = d.strftime('%A, %d %B %Y')
        except Exception:
            pass
        body.append('<h2 class="nday" data-day="%s">%s</h2>' % (esc(day), esc(label)))
        body.append('<ul class="ncards">')
        for it in days[day]:
            when = ''
            try:
                when = datetime.datetime.utcfromtimestamp(it['ts']).strftime('%H:%M')
            except Exception:
                pass
            body.append(NEWS_ITEM.replace('__TS__', str(int(it.get('ts') or 0))) % (
                esc(it['u']), _thumb(it.get('i', ''), it['s'], logos),
                esc(it['t']), esc(it['s']), when, esc(it['s']), esc(it['s'])))
        body.append('</ul>')

    sources = ', '.join(sorted({it['s'] for it in items}))
    page = head + """
<body data-news="1">
<header class="top">
  <a class="mark" href="../" aria-label="AKRAM / INDEX, home" dir="ltr">
    <span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span>
  </a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
    <kbd id="hint">/</kbd>
  </div>
  <div class="ctl">
    <a class="home-btn" href="../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <a class="saved-btn" href="../saved/" aria-label="Saved sites" title="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span><span class="saved-n" hidden></span></a>
    <a class="home-btn news-btn" href="../news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2z"/><path d="M10.4 6.2h3.4v6.2h-3.4"/><path d="M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
  </div>
</header>
<main class="wrap" style="display:block">
  <div class="main nmain" style="padding:40px 32px 64px">
    <p class="kicker" id="nkick"><b>NEWS</b> &middot; technology and AI</p>
    <h1 id="title" style="margin:10px 0 8px">Latest stories</h1>
    <p class="nmeta"><span id="ncount" data-n="__TOTAL__">__TOTAL__ stories</span> &middot; <span id="nupdl">updated</span> __UPDATED__</p>
    <p class="nmeta">__SOURCES__</p>
__BODY__
    <p class="nmore-wrap"><button class="nmore" id="nmore" type="button">Load more stories</button></p>
    <footer class="foot">
      <p class="foot-a">By akram</p>
    </footer>
  </div>
</main>
<script>
(function () {
  var KEY = 'idx-lang';
  var I18N = {
    en: { latest: 'Latest stories', kicker: 'NEWS \u00b7 technology and AI',
          stories: function (n) { return n + ' stories'; }, updated: 'updated',
          read: 'Read on ', more: 'Load more stories', loading: 'Loading...',
          failed: 'Could not load more', search: 'Search every site',
          home: 'Home', news: 'News', langLabel: 'Switch language',
          title: 'News \u00b7 technology and AI | AKRAM / INDEX' },
    ar: { latest: '\u0623\u062d\u062f\u062b \u0627\u0644\u0623\u062e\u0628\u0627\u0631',
          kicker: '\u0623\u062e\u0628\u0627\u0631 \u00b7 \u0627\u0644\u062a\u0642\u0646\u064a\u0629 \u0648\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
          stories: function (n) { return n + ' \u062e\u0628\u0631\u064b\u0627'; },
          updated: '\u0622\u062e\u0631 \u062a\u062d\u062f\u064a\u062b',
          read: '\u0627\u0642\u0631\u0623 \u0639\u0644\u0649 ',
          more: '\u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0645\u0632\u064a\u062f',
          loading: '\u062c\u0627\u0631\u064d \u0627\u0644\u062a\u062d\u0645\u064a\u0644...',
          failed: '\u062a\u0639\u0630\u0651\u0631 \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0645\u0632\u064a\u062f',
          search: '\u0627\u0628\u062d\u062b \u0641\u064a \u0643\u0644 \u0627\u0644\u0645\u0648\u0627\u0642\u0639',
          home: '\u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629',
          news: '\u0627\u0644\u0623\u062e\u0628\u0627\u0631',
          langLabel: '\u062a\u063a\u064a\u064a\u0631 \u0627\u0644\u0644\u063a\u0629',
          title: '\u0623\u062d\u062f\u062b \u0627\u0644\u0623\u062e\u0628\u0627\u0631 | AKRAM / INDEX' }
  };
  var lang = 'en';
  function t(k) { return I18N[lang][k]; }
  function dayLabel(iso) {
    if (!iso) return '';
    var p = iso.split('-');
    var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
    try {
      return d.toLocaleDateString(lang === 'ar' ? 'ar' : 'en-GB',
        { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
    } catch (e) { return iso; }
  }
  function apply() {
    var d = document.documentElement;
    d.setAttribute('lang', lang);
    d.setAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    var lb = document.getElementById('lang');
    lb.textContent = lang === 'ar' ? 'EN' : 'AR';
    lb.setAttribute('aria-label', t('langLabel'));
    lb.setAttribute('title', t('langLabel'));
    document.title = t('title');
    var kick = document.getElementById('nkick'); if (kick) kick.textContent = t('kicker');
    var h1 = document.getElementById('title'); if (h1) h1.textContent = t('latest');
    var cnt = document.getElementById('ncount');
    if (cnt) cnt.textContent = t('stories')(cnt.getAttribute('data-n') || '');
    var upd = document.getElementById('nupdl'); if (upd) upd.textContent = t('updated');
    var q = document.getElementById('q');
    if (q) { q.placeholder = t('search'); q.setAttribute('aria-label', t('search')); }
    var hb = document.querySelector('.home-btn span'); if (hb) hb.textContent = t('home');
    var nb = document.querySelector('.news-btn span'); if (nb) nb.textContent = t('news');
    var more = document.getElementById('nmore');
    if (more && !more.disabled) more.textContent = t('more');
    Array.prototype.forEach.call(document.querySelectorAll('.nopen[data-src]'), function (e) {
      e.textContent = t('read') + e.getAttribute('data-src');
    });
    Array.prototype.forEach.call(document.querySelectorAll('.nday[data-day]'), function (e) {
      e.textContent = dayLabel(e.getAttribute('data-day'));
    });
  }
  try { var saved = localStorage.getItem(KEY); if (saved === 'ar') lang = 'ar'; } catch (e) {}
  window.NEWS = { t: t, dayLabel: dayLabel, lang: function () { return lang; }, apply: apply };
  apply();
  document.getElementById('lang').addEventListener('click', function () {
    lang = lang === 'ar' ? 'en' : 'ar';
    try { localStorage.setItem(KEY, lang); } catch (e) {}
    apply();
  });

  // search lives on the index; from here a query opens the index on its results
  var q = document.getElementById('q');
  function go() {
    var v = q.value.trim();
    if (v) location.href = '../#/search/' + encodeURIComponent(v);
  }
  q.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); go(); } });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); }
  });

})();
</script>
<script>
(function () {
  var LOGOS = __LOGOS__;
  var PAGE = 30, shown = __FIRST__, items = null, btn = document.getElementById('nmore');
  var host = document.querySelector('.nmain');
  if (!btn) return;
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function localHM(ts) { var d = new Date(ts * 1000); return pad(d.getHours()) + ':' + pad(d.getMinutes()); }
  // the markup ships UTC; a reader should see their own clock
  Array.prototype.forEach.call(document.querySelectorAll('.ntime[data-ts]'), function (el) {
    var ts = parseInt(el.getAttribute('data-ts'), 10);
    if (ts) el.textContent = localHM(ts);
  });
  function dayLabel(ts) {
    var d = new Date(ts * 1000);
    var days = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
    var months = ['January','February','March','April','May','June','July','August','September','October','November','December'];
    return days[d.getUTCDay()] + ', ' + pad(d.getUTCDate()) + ' ' + months[d.getUTCMonth()] + ' ' + d.getUTCFullYear();
  }
  function esc(t) { var d = document.createElement('div'); d.textContent = t || ''; return d.innerHTML; }
  function card(it) {
    var img = it.i
      ? '<span class="nthumb"><img src="' + esc(it.i) + '" alt="" width="480" height="270" loading="lazy" decoding="async" referrerpolicy="no-referrer"></span>'
      : (LOGOS[it.s]
          ? '<span class="nthumb nthumb-ph"><img class="nlogo-img" src="../assets/logos/' + esc(LOGOS[it.s].f) + '" alt="" width="' + Math.min(64, LOGOS[it.s].px) + '" height="' + Math.min(64, LOGOS[it.s].px) + '" loading="lazy" decoding="async"></span>'
          : '<span class="nthumb nthumb-ph" aria-hidden="true"></span>');
    var when = it.ts ? localHM(it.ts) : '';
    return '<li class="ncard"><a class="ncard-a" href="' + esc(it.u) + '" target="_blank" rel="noopener noreferrer">' + img +
      '<span class="nbody"><span class="nhead">' + esc(it.t) + '</span>' +
      '<span class="nmeta"><span class="nsrc">' + esc(it.s) + '</span><span class="ntime">' + when + '</span></span>' +
      '<span class="nopen" data-src="' + esc(it.s) + '">' + NEWS.t('read') + esc(it.s) + '</span></span></a></li>';
  }
  function render() {
    var next = items.slice(shown, shown + PAGE);
    var frag = document.createDocumentFragment();
    var heads = document.querySelectorAll('.nday');
    var currentDay = heads.length ? heads[heads.length - 1].textContent : null;
    var ul = null;
    next.forEach(function (it) {
      var dl = NEWS.dayLabel(new Date(it.ts * 1000).toISOString().slice(0, 10));
      if (dl !== currentDay) {
        var h = document.createElement('h2'); h.className = 'nday'; h.textContent = dl;
        frag.appendChild(h);
        ul = document.createElement('ul'); ul.className = 'ncards'; frag.appendChild(ul);
        currentDay = dl;
      }
      if (!ul) { ul = document.createElement('ul'); ul.className = 'ncards'; frag.appendChild(ul); }
      ul.insertAdjacentHTML('beforeend', card(it));
    });
    host.appendChild(frag);
    // a broken image falls back to the palette tile
    Array.prototype.forEach.call(host.querySelectorAll('.nthumb img:not([data-err])'), function (im) {
      im.setAttribute('data-err', '1');
      im.addEventListener('error', function () {
        im.parentNode.classList.add('nthumb-ph');
        im.remove();
      });
    });
    shown += next.length;
    if (shown >= items.length && btn.parentNode) btn.parentNode.removeChild(btn);
  }
  btn.addEventListener('click', function () {
    btn.disabled = true; btn.textContent = NEWS.t('loading');
    if (items) { btn.disabled = false; btn.textContent = NEWS.t('more'); render(); return; }
    fetch('../news.json?t=' + Date.now()).then(function (r) { return r.json(); }).then(function (d) {
      items = d.items || [];
      btn.disabled = false; btn.textContent = NEWS.t('more');
      render();
    }).catch(function () { btn.disabled = false; btn.textContent = NEWS.t('failed'); });
  });
})();
</script>
<script src="../fav.js?v=__FAV__"></script>
</body>
</html>
"""
    stamp = data.get('updated', '')
    try:
        d = datetime.datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ')
        stamp = d.strftime('%d %B %Y, %H:%M') + ' UTC'
    except Exception:
        pass
    page = (page.replace('__TOTAL__', str(total)).replace('__UPDATED__', esc(stamp))
                .replace('__SOURCES__', esc(sources)).replace('__BODY__', '\n    '.join(body))
                .replace('__FIRST__', str(NEWS_FIRST_PAGE))
                .replace('__LOGOS__', json.dumps(logos, ensure_ascii=False))
                .replace('__FAV__', fav_version()))
    (ROOT / 'news').mkdir(exist_ok=True)
    (ROOT / 'news' / 'index.html').write_text(page, encoding='utf-8')
    print('wrote news/index.html with %d items' % len(items))
    return page


# ------------------------------------------------------------------ logos ---- #
# Each outlet's own published mark, fetched once and kept in the repo. The news
# page only ever points at assets/logos/<slug>.png, so no page view calls an
# outlet and nothing is hotlinked from a third-party logo service.
LOGO_BOX = 96
LOGO_UA = NEWS_UA
LOGO_CANDIDATES = [
    ('The Verge', 'the-verge', ['https://www.theverge.com/static-assets/icons/apple-touch-icon.png']),
    ('TechCrunch', 'techcrunch', ['https://techcrunch.com/wp-content/uploads/2015/02/cropped-cropped-favicon-gradient.png?w=180']),
    ('Ars Technica', 'ars-technica', ['https://cdn.arstechnica.net/wp-content/uploads/2016/10/cropped-ars-logo-512_480-300x300.png']),
    ('Hacker News', 'hacker-news', ['https://news.ycombinator.com/apple-touch-icon.png',
                                    'https://news.ycombinator.com/favicon.ico']),
    ('OpenAI', 'openai', ['https://openai.com/apple-icon.png', 'https://openai.com/favicon.ico']),
    ('Hugging Face', 'hugging-face', ['https://huggingface.co/favicon.ico']),
    ('MIT Technology Review', 'mit-technology-review',
     ['https://www.technologyreview.com/static/media/favicon.1cfcdb44759a0f93ddf5feb5405dd4cc.ico']),
    ('Wired', 'wired', ['https://www.wired.com/apple-touch-icon.png',
                        'https://www.wired.com/apple-touch-icon-precomposed.png',
                        'https://www.wired.com/verso/static/wired-us/assets/favicon.ico']),
    ('Engadget', 'engadget', ['https://www.engadget.com/img/engadget-favicon.png',
                              'https://www.engadget.com/apple-touch-icon.png']),
    ('The Register', 'the-register',
     ['https://www.theregister.com/view-resources/dachser2/public/theregister/favicons/apple-touch-icon.png']),
    ('Google DeepMind', 'google-deepmind', ['https://deepmind.google/favicon.ico']),
    ('GitHub Blog', 'github-blog', ['https://github.blog/apple-touch-icon.png',
                                    'https://github.blog/favicon.png']),
    ('Smashing Magazine', 'smashing-magazine', ['https://www.smashingmagazine.com/images/favicon/favicon.png',
                                                'https://www.smashingmagazine.com/favicon.ico']),
    ('CSS-Tricks', 'css-tricks', ['https://css-tricks.com/apple-touch-icon.png']),
    ('NN/g', 'nngroup', ['https://media.nngroup.com/static/img/favicon.ico']),
    ('web.dev', 'web-dev', ['https://www.gstatic.com/devrel-devsite/prod/v44f2b410b630921124fa07b0778c464f7712d8f06e1bd27c873fa41e09eb5079/web/images/touchicon-180.png']),
    ('A List Apart', 'a-list-apart',
     ['https://alistapart.com/wp-content/uploads/2019/03/cropped-icon_navigation-laurel-512.jpg',
      'https://alistapart.com/apple-touch-icon.png']),  # the laurel is their mark; the
                                                         # apple-touch-icon is a blank plate
]


def logos_norm():
    """{source: {'f': file, 'px': size}} whichever manifest shape is on disk."""
    out = {}
    for name, val in logo_manifest().items():
        if isinstance(val, dict) and val.get('f'):
            out[name] = {'f': val['f'], 'px': int(val.get('px') or 64)}
        elif isinstance(val, str) and val:
            out[name] = {'f': val, 'px': 64}
    return out


def logo_manifest():
    """{source name: file name} for the logos already in the repo."""
    p = ROOT / 'assets' / 'logos' / 'logos.json'
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return {}


def logo_ok(path):
    """A stored logo is usable when it is big enough and actually shows something."""
    try:
        from PIL import Image
        im = Image.open(path)
        im.load()
    except Exception:
        return False
    if min(im.size) < 24:
        return False
    flat = im.convert('RGBA').resize((16, 16))
    px = [q for q in flat.getdata() if q[3] > 8]
    if not px:
        return False
    return max(max(q[i] for q in px) - min(q[i] for q in px) for i in range(3)) >= 24


def fetch_logos():
    from PIL import Image
    import io, urllib.request
    out = ROOT / 'assets' / 'logos'
    out.mkdir(parents=True, exist_ok=True)
    # an older manifest stored bare file names; those logos were sized by guesswork,
    # so a format change is the cue to fetch the set again rather than trust them
    old_manifest = logo_manifest()
    if old_manifest and any(not isinstance(v, dict) for v in old_manifest.values()):
        for stale in out.glob('*.png'):
            stale.unlink()
        print('logo manifest changed shape, fetching the set again')
    manifest, missed = {}, []
    for name, slug, urls in LOGO_CANDIDATES:
        dest = out / (slug + '.png')
        if dest.exists() and logo_ok(dest):
            manifest[name] = {'f': dest.name, 'px': min(LOGO_BOX, min(Image.open(dest).size))}
            print('%-22s cached' % name)
            continue
        if dest.exists():
            print('%-22s stored file is unusable, fetching again' % name)
            dest.unlink()
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': LOGO_UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    raw = r.read()
                im = Image.open(io.BytesIO(raw))
                im.load()
                if min(im.size) < 24:
                    raise ValueError('too small (%dx%d)' % im.size)
                flat = im.convert('RGBA').resize((16, 16))
                px = [q for q in flat.getdata() if q[3] > 8]
                if not px or max(max(q[i] for q in px) - min(q[i] for q in px) for i in range(3)) < 24:
                    raise ValueError('empty plate, nothing drawn')
                im = im.convert('RGBA')
                w, h = im.size
                # never upscale: a 32px icon stays 32px and stays sharp on the card
                side = min(LOGO_BOX, min(w, h))
                scale = side / float(min(w, h))
                im = im.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.LANCZOS)
                canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
                canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
                canvas.save(dest, 'PNG', optimize=True)
                manifest[name] = {'f': dest.name, 'px': side}
                print('%-22s %-4s %s' % (name, '%dpx' % side, url))
                break
            except Exception as exc:
                print('%-22s %s -> %s' % (name, url, exc))
        else:
            missed.append(name)
            print('%-22s no logo, palette tile it is' % name)
    (out / 'logos.json').write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
                                    encoding='utf-8')
    print('%d logos stored, %d fell back%s' % (len(manifest), len(missed),
                                               (': ' + ', '.join(missed)) if missed else ''))



# ------------------------------------------------------------ site pages ----
# One page per entry. The build writes every one of them from the same data the
# index reads, so the numbers on a page can never drift from the index.
PRICE_WORD = {'free': 'Free', 'paid': 'Paid', 'freemium': 'Has a free tier'}


def h32(text):
    """FNV-1a, 32 bit. app.js computes the same hash, so a row's link and the
    page the build writes always point at each other."""
    h = 2166136261
    for b in text.encode('utf-8'):
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return '%08x' % h


def domain_of(u):
    try:
        host = urlsplit(u).hostname or ''
    except ValueError:
        host = ''
    return host[4:] if host.startswith('www.') else host


def site_slug(u, name=''):
    """Two entries can share a URL (Lorem Picsum and Unsplash.it do). The name is
    part of the hash, so each entry still gets a page of its own."""
    base = re.sub(r'[^a-z0-9]+', '-', domain_of(u).lower()).strip('-') or 'site'
    return base + '-' + h32(u + '\n' + (name or ''))


def norm_url(u):
    u = (u or '').strip().lower()
    u = re.sub(r'^[a-z]+://', '', u)
    u = u.split('#')[0].split('?')[0].rstrip('/')
    if u.startswith('www.'):
        u = u[4:]
    return u


def load_pricing():
    """{normalised url: free|paid|freemium}. Anything else stays unrecorded."""
    p = ROOT / 'pricing.json'
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return {}
    out = {}
    for k, v in (d.get('sites') or {}).items():
        if v in PRICE_WORD:
            out[norm_url(k)] = v
    return out


SITE_HEAD = """<!doctype html>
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
<link rel="manifest" href="../../manifest.webmanifest">
<link rel="apple-touch-icon" href="../../icon-192.png">
<script src="../../pwa.js"></script>
<script src="../../theme.js"></script>
<link rel="stylesheet" href="../../style.css?v=__CSS__">
<script type="application/ld+json">__LD__</script>
</head>
<body data-page="site" data-base="../../">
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
  <p class="site-crumb"><a href="../../">Index</a> <span aria-hidden="true">/</span> <a href="../../c/__CATID__/">__CATNAME__</a> <span aria-hidden="true">/</span> <span>__NAME__</span></p>
  <h1 class="site-title">__NAME__</h1>
  <p class="site-desc">__TEXT__</p>
  <div class="site-acts">
    <a class="btn-visit" href="__LINK__" target="_blank" rel="noopener noreferrer">Visit __DOMAIN__ <svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 9.5L9.5 2.5M4 2.5h5.5V8"/></svg></a>
    <button class="btn-save" type="button" data-fav="__LINK__" data-n="__NAME__" data-d="__TEXT__" data-c="__CATNAME__" data-s="__SLUG__" data-on="Saved" data-off="Save" data-label="__NAME__" aria-pressed="false"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span class="lbl">Save</span></button>
  </div>
  <dl class="site-meta">
    <div><dt>Category</dt><dd><a href="../../c/__CATID__/">__CATNAME__</a></dd></div>
    <div><dt>Domain</dt><dd dir="ltr">__DOMAIN__</dd></div>
    <div><dt>Pricing</dt><dd>__PRICING__</dd></div>
__META__
  </dl>
  <p class="site-cmp"><a href="../../compare/?a=__SLUG__">Compare __NAME__ with another tool <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.4 3.4h4.5v9.2H2.4zM9.1 3.4h4.5v9.2H9.1z"/></svg></a></p>
  <h2 class="rel-h">More in __CATNAME__</h2>
  <ul class="rel">
__RELATED__
  </ul>
  <footer class="foot">
    <p class="foot-a">By akram</p>
    <p class="foot-m">__POS__ of __TOTAL__ in __CATNAME__</p>
  </footer>
</main>
<script src="../../fav.js?v=__FAV__"></script>
</body>
</html>
"""

REL_ITEM = ('<li><a href="../../s/%s/"><span><span class="rel-n">%s</span>'
            '<span class="rel-d">%s</span></span><span class="rel-u" dir="ltr">%s</span></a></li>')


def site_page(site, cat, catid, pos, total, related, price, cssver, favver, dup=False):
    name = site['n']
    text = (site.get('d') or '').strip() or ('A resource listed under %s in the AKRAM / INDEX.' % cat)
    dom = domain_of(site['u'])
    url = BASE + 's/%s/' % site_slug(site['u'], name)
    if dup:
        # two products can share a name and even a host: the path tells them apart
        from urllib.parse import urlsplit as _us
        tail = _us(site['u']).path.strip('/')
        tag = dom + ('/' + tail if tail else '')
        title = '%s (%s) - %s | AKRAM / INDEX' % (name, tag, cat)
    else:
        title = '%s - %s | AKRAM / INDEX' % (name, cat)
    desc = text if len(text) <= 110 else text[:107].rstrip() + '...'
    desc = '%s | %s resource in AKRAM / INDEX.' % (desc, cat)
    ld = json.dumps({
        '@context': 'https://schema.org', '@type': 'WebPage', 'name': name,
        'description': desc, 'url': url,
        'isPartOf': {'@type': 'WebSite', 'name': 'AKRAM / INDEX', 'url': BASE},
        'about': {'@type': 'WebSite', 'name': name, 'url': site['u']},
        'breadcrumb': {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Index', 'item': BASE},
            {'@type': 'ListItem', 'position': 2, 'name': cat, 'item': BASE + 'c/%s/' % catid},
            {'@type': 'ListItem', 'position': 3, 'name': name, 'item': url}]},
    }, ensure_ascii=False, separators=(',', ':'))
    meta = []
    if site.get('a'):
        meta.append('    <div><dt>Added</dt><dd dir="ltr">%s</dd></div>' % esc(site['a']))
    if site.get('r'):
        meta.append('    <div><dt>Traffic rank</dt><dd dir="ltr">%s</dd></div>' % f"{site['r']:,}")
    meta.append('    <div><dt>In this category</dt><dd dir="ltr">%s of %s</dd></div>' % (f"{pos:,}", f"{total:,}"))
    rel = '\n'.join(REL_ITEM % (site_slug(o['u'], o['n']), esc(o['n']),
                                esc((o.get('d') or '')[:88]), esc(domain_of(o['u'])))
                    for o in related)
    page = SITE_HEAD
    for k, v in (('__TITLE__', esc(title)), ('__DESC__', esc(desc)), ('__URL__', url),
                 ('__OG__', BASE + 'og.png'), ('__CSS__', cssver), ('__LD__', ld),
                 ('__CATID__', catid), ('__CATNAME__', esc(cat)), ('__NAME__', esc(name)),
                 ('__TEXT__', esc(text)), ('__LINK__', esc(site['u'])), ('__DOMAIN__', esc(dom)),
                 ('__SLUG__', site_slug(site['u'], name)), ('__PRICING__', esc(price)),
                 ('__META__', '\n'.join(meta)), ('__RELATED__', rel),
                 ('__POS__', f"{pos:,}"), ('__TOTAL__', f"{total:,}"), ('__FAV__', favver)):
        page = page.replace(k, v)
    return page


OSS_URLS = set()


def build_site_pages(cats, sites, members, price, cssver, favver):
    global OSS_URLS
    """Every entry gets its own page. Deterministic: no build stamp, no date, so a
    rebuild that changes nothing changes no file."""
    out_root = ROOT / 's'
    shutil.rmtree(out_root, ignore_errors=True)
    catname = {i: c['name'] for i, c in enumerate(cats)}
    catid = {i: c['id'] for i, c in enumerate(cats)}
    count = 0
    total_bytes = 0
    # two different products can share a name; the page title has to stay unique
    seen_names = {}
    for s_ in sites:
        k = (s_['n'] or '').strip().lower()
        seen_names[k] = seen_names.get(k, 0) + 1
    for i, site in enumerate(sites):
        ci = site['c'][0] if site.get('c') else None
        if ci is None or ci not in catname:
            ci = None
        name = site['n']
        if ci is None:
            pool, cat, cid = [], 'Other', 'other'
        else:
            pool = sorted(members.get(ci, []), key=lambda j: (sites[j]['n'].lower(), sites[j]['n']))
            cat, cid = catname[ci], catid[ci]
        pos = pool.index(i) + 1 if i in pool else 0
        total = len(pool) if pool else 0
        related = []
        if pool and i in pool:
            at = pool.index(i)
            # the eight that follow it in the category, wrapping round: a full row
            # even for the entry that sorts first
            after = pool[at + 1:] + pool[:at]
            related = [sites[j] for j in after[:8]]
        pv = price.get(norm_url(site['u']))
        html_text = site_page(site, cat, cid, pos, total, related,
                              PRICE_WORD.get(pv, 'Not confirmed'), cssver, favver,
                              dup=seen_names.get((name or '').strip().lower(), 0) > 1)
        d = out_root / site_slug(site['u'], name)
        d.mkdir(parents=True, exist_ok=True)
        (d / 'index.html').write_text(html_text, encoding='utf-8')
        count += 1
        total_bytes += len(html_text.encode('utf-8'))
    print('wrote %d site pages, %.1f MB total, %.0f bytes each on average'
          % (count, total_bytes / 1048576.0, total_bytes / max(1, count)))
    return count, total_bytes


SAVED_PAGE = """<!doctype html>
<html lang="en" dir="ltr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Saved sites | AKRAM / INDEX</title>
<meta name="description" content="The sites you saved from the AKRAM / INDEX, with a link you can share.">
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="__BASE__saved/">
<meta property="og:title" content="Saved sites | AKRAM / INDEX">
<meta property="og:description" content="A personal list of design resources from the index.">
<meta property="og:type" content="website">
<meta property="og:url" content="__BASE__saved/">
<meta property="og:image" content="__BASE__og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B0B0C">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<script src="../theme.js"></script>
<link rel="stylesheet" href="../style.css?v=__CSS__">
</head>
<body data-page="saved" data-base="../">
<header class="top">
  <a class="mark" href="../" aria-label="AKRAM / INDEX, home" dir="ltr"><span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span></a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <a class="saved-btn" href="../saved/" aria-label="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span><span class="saved-n" hidden></span></a>
    <a class="home-btn news-btn" href="../news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2z"/><path d="M10.4 6.2h3.4v6.2h-3.4"/><path d="M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
  </div>
</header>
<main class="saved-main" dir="ltr" lang="en"><!-- the copy in this block is English even when the page is in Arabic, so its direction comes from the text, not from the shell: otherwise a full stop jumps to the start of the sentence and a leading number lands at the end -->
  <p class="site-crumb"><a href="../">Index</a> <span aria-hidden="true">/</span> <span>Saved</span></p>
  <h1 class="site-title">Saved sites</h1>
  <p class="saved-note" id="saved-note">__COUNT_LINE__</p>
  <div class="saved-bar">
    <button class="btn-visit" id="share" type="button">Share this list</button>
    <button class="btn-save" id="clear" type="button" hidden>Clear the list</button>
  </div>
  <div class="saved-share" id="sharebox" hidden>
    <input id="shareurl" readonly value="" aria-label="Share link">
    <button class="btn-save" id="copy" type="button">Copy link</button>
  </div>
  <p class="saved-note" id="share-note" hidden>A link carries the list itself: whoever opens it sees these sites and can add them to their own list. Nothing is sent anywhere.</p>
  <div id="import" hidden>
    <p class="saved-note" id="import-note"></p>
    <ul class="saved-list" id="import-list"></ul>
    <p class="saved-bar"><button class="btn-visit" id="import-add" type="button">Add these to my list</button></p>
  </div>
  <ul class="saved-list" id="saved-list"></ul>
  <p class="saved-empty" id="saved-empty" hidden>Nothing saved yet. <a href="../">Browse the index</a> and tap the star on any site.</p>
  <footer class="foot"><p class="foot-a">By akram</p></footer>
</main>
<script src="../fav.js?v=__FAV__"></script>
<script src="../saved.js?v=__SAVED__"></script>
</body>
</html>
"""


def build_saved_page(cssver, favver, savedver, total_sites):
    page = (SAVED_PAGE.replace('__BASE__', BASE).replace('__CSS__', cssver)
            .replace('__FAV__', favver).replace('__SAVED__', savedver)
            .replace('__COUNT_LINE__', 'Saved in this browser. Sign in and the same list follows your account. The index holds %s sites to save from.' % f"{total_sites:,}"))
    d = ROOT / 'saved'
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(page, encoding='utf-8')
    print('wrote saved/index.html')



OSS_RE = re.compile(r'open[ -]?source|\u0645\u0641\u062a\u0648\u062d \u0627\u0644\u0645\u0635\u062f\u0631', re.I)


def open_source_urls(sites):
    """The index records "open source" only in the curated alternatives copy, so
    the flag is read from there and mapped onto the sites by name. One source for
    the fact, shared by the compare page and the category filter."""
    try:
        from alternatives_data import ALT
    except Exception:
        return set()
    def norm(n):
        n = re.sub(r'\s*\([^)]*\)\s*', ' ', n or '')
        return re.sub(r'\s+', ' ', n).strip().lower()
    flagged = set()
    for tool, spec in ALT.items():
        blob = ' '.join([str(spec.get('best_en') or ''), str(spec.get('best_ar') or '')])
        for name, why_en, why_ar in spec.get('alts', []):
            blob += ' ' + str(why_en or '') + ' ' + str(why_ar or '')
        if OSS_RE.search(blob):
            flagged.add(norm(tool))
            for name, why_en, why_ar in spec.get('alts', []):
                if OSS_RE.search('%s %s' % (why_en or '', why_ar or '')):
                    flagged.add(norm(name))
    return {norm_url(s['u']) for s in sites if norm(s['n']) in flagged}


MANIFEST = {
    "name": "AKRAM / INDEX",
    "short_name": "INDEX",
    "description": "A working index of design resources, searchable in one keystroke.",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#0B0B0C",
    "theme_color": "#6D3BD6",
    "dir": "auto",
    "lang": "en",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    ],
}

SW = """/* The cache name is the build id, so a new deploy can never be served out of
   the previous build's cache. Navigations are network-first: online you always
   get what the server has, offline you get the shell. */
var BUILD = '%(build)s';
var CACHE = 'idx-' + BUILD;
var CORE = ['%(base)s', '%(base)sstyle.css', '%(base)sapp.js', '%(base)sfav.js',
            '%(base)stheme.js', '%(base)sfavicon.svg', '%(base)sicon-192.png',
            '%(base)sicon-512.png', '%(base)smanifest.webmanifest'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(CORE.map(function (u) {
      return c.add(new Request(u, {cache: 'reload'})).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.map(function (k) {
      return k === CACHE ? null : caches.delete(k);
    }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  /* the build stamp and the data pointer must never come from a cache */
  if (/version\.json|data-current\.txt/.test(url.pathname)) return;
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(function (res) {
      var copy = res.clone();
      caches.open(CACHE).then(function (c) { c.put(req, copy); });
      return res;
    }).catch(function () {
      return caches.match(req).then(function (hit) {
        return hit || caches.match('%(base)s');
      });
    }));
    return;
  }
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) {
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); });
      }
      return res;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
"""


def write_pwa(build_id):
    """The manifest, the worker, and the icons the launcher needs."""
    m = dict(MANIFEST)
    (ROOT / 'manifest.webmanifest').write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n',
                                               encoding='utf-8')
    (ROOT / 'sw.js').write_text(SW % {'build': build_id, 'base': BASE}, encoding='utf-8')
    print('  pwa: manifest and worker for build %s' % build_id)


PRICE_BAR_NO_NOTE = ('<div class="pbar" id="pricebar" data-static="1">\n'
             '  <div class="seg pseg" role="group" aria-label="Filter by pricing">\n'
             '%s\n  </div>\n'
             '</div>')

PRICE_BAR = ('<div class="pbar" id="pricebar" data-static="1">\n'
             '  <div class="seg pseg" role="group" aria-label="Filter by pricing">\n'
             '%s\n  </div>\n'
             '  <p class="pnote" dir="ltr">%s</p>\n'
             '</div>')


def price_bar(cat_idx, members, sites, price, oss=None):
    """The served filter bar: real counts from the pricing records, and a line
    that says plainly how much of the category is actually recorded."""
    counts = {'all': 0, 'free': 0, 'paid': 0, 'freemium': 0, 'unknown': 0}
    for i in members.get(cat_idx, []):
        counts['all'] += 1
        pv = price.get(norm_url(sites[i]['u']))
        counts[pv if pv in PRICE_WORD else 'unknown'] += 1
    opts = [('all', 'All', counts['all']), ('free', 'Free', counts['free']),
            ('paid', 'Paid', counts['paid'])]
    if counts['freemium']:
        opts.append(('freemium', 'Free tier', counts['freemium']))
    if counts['unknown']:
        opts.append(('unknown', 'Not confirmed', counts['unknown']))
    oss_n = sum(1 for i in members.get(cat_idx, []) if norm_url(sites[i]['u']) in (oss or set()))
    buttons = []
    for key, label, n in opts:
        buttons.append('    <button class="seg-b%s" type="button" data-price="%s" aria-pressed="%s">'
                       '<span class="pb-l">%s</span><span class="pb-n" dir="ltr">%s</span></button>'
                       % (' is-on' if key == 'all' else '', key,
                          'true' if key == 'all' else 'false', label, f"{n:,}"))
    recorded = counts['free'] + counts['paid'] + counts['freemium']
    # a bar whose every count is zero is a control that only looks functional:
    # twelve categories have no recorded price at all, so they get no bar
    if not recorded and not oss_n:
        return ''
    if oss_n:
        buttons.append('    <button class="seg-b" type="button" data-oss="1" aria-pressed="false">'
                       '<span class="pb-l">Open source</span><span class="pb-n" dir="ltr">%s</span></button>'
                       % f"{oss_n:,}")
    note = ''
    if counts['unknown'] and counts['unknown'] < counts['all']:
        note = ('Pricing is recorded for %s of %s sites here. %s not confirmed.'
                % (f"{recorded:,}", f"{counts['all']:,}", f"{counts['unknown']:,}"))
    if not note:
        return PRICE_BAR_NO_NOTE % ('\n'.join(buttons),)
    return PRICE_BAR % ('\n'.join(buttons), note)


def fill_counts(html, sites, cats):
    """The description and the link-preview copy carry the same numbers as the
    page, so they are filled from the data on every build, never left baked in."""
    n, c = f"{len(sites):,}", str(len(cats))
    html = re.sub(r'A working index of [\d,]+ design resources across \d+ categories',
                  'A working index of %s design resources across %s categories' % (n, c), html)
    html = re.sub(r'[\d,]+ sites across \d+ categories, searchable in one keystroke',
                  '%s sites across %s categories, searchable in one keystroke' % (n, c), html)
    return html


def read_template():
    """The root page is served and is also the template for every category page.

    Anything the build injects into it - the build stamp, the panel button, the
    panel and gate scripts, the new-this-week block - would otherwise be inherited
    by all 55 category pages, at the wrong relative depth, and three separate bugs
    came from exactly that. This strips every injected piece before anything is
    derived, and says so if it finds one, so a new injection cannot leak silently.
    Add any future injection to this list.
    """
    html = strip_vcheck((ROOT / 'index.html').read_text(encoding='utf-8'))
    leaked = []
    if re.search(r'<button class="pnl-t"', html):
        leaked.append('the panel button')
        html = re.sub(r'<button class="pnl-t".*?</button>\s*', '', html, flags=re.S)
    if re.search(r'<script[^>]*gate\.js', html):
        leaked.append('the gate script')
        html = re.sub(r'<script[^>]*gate\.js[^>]*></script>\s*', '', html, flags=re.S)
    if re.search(r'<script[^>]*panel\.js', html):
        leaked.append('the panel script')
        html = re.sub(r'<script[^>]*panel\.js[^>]*></script>\s*', '', html, flags=re.S)
    if re.search(r'<section class="nw"', html):
        leaked.append('the new-this-week block')
        html = re.sub(r'<section class="nw".*?</section>\s*', '<!--new:week-->\n    ', html,
                      count=1, flags=re.S)
    if leaked:
        print('  template: stripped %s that a previous build injected' % ', '.join(leaked))
    if '<!--new:week-->' not in html:
        # the marker is the one thing that must survive: the home page needs it
        html = html.replace('    <ol class="list" id="list"', '    <!--new:week-->\n    <ol class="list" id="list"', 1)
    return html


def main():
    global OSS_URLS
    data_name = read_data_name()
    data = json.loads((ROOT / data_name).read_text(encoding='utf-8'))
    cats, sites = data['categories'], data['sites']
    tpl = read_template()
    ver = app_version()
    cssver = css_version()
    favver = fav_version()
    savedver = saved_version()
    price = load_pricing()
    started = time.time()
    try:
        write_pwa(datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S'))
    except Exception as exc:
        print('  pwa skipped: %s' % exc)
    # compare runs before the category pages: its facts are the one place the
    # open-source flag is recorded, and the category filter reads them
    try:
        import importlib.util as _ilu4
        _sp4 = _ilu4.spec_from_file_location('compare',
                                             os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          'compare.py'))
        _mod4 = _ilu4.module_from_spec(_sp4)
        _sp4.loader.exec_module(_mod4)
        _mod4.build(cssver, favver)
        _cmp = json.load(open(os.path.join(ROOT, 'compare', 'index.json'), encoding='utf-8'))
        OSS_URLS = {norm_url(v['u']) for k, v in (_cmp.get('items') or {}).items() if v.get('o') and v.get('u')}
        print('  open source: %d tools across the index' % len(OSS_URLS))
    except Exception as exc:
        OSS_URLS = set()
        print('  compare page skipped: %s' % exc)

    members = {}
    for i, s in enumerate(sites):
        for c in s['c']:
            members.setdefault(c, []).append(i)

    def row(i, cat_name=''):
        s = sites[i]
        dom = domain_of(s['u'])
        pv = price.get(norm_url(s['u']))
        if pv in PRICE_WORD:
            chip = '<span class="chip chip-p">%s</span>' % PRICE_WORD[pv]
        else:
            chip = '<span class="chip" hidden aria-hidden="true"></span>'
        slug = site_slug(s['u'], s['n'])
        # the site itself is still the whole click target; the two controls after
        # it are the only extra stops: save it, or open its page in the index
        return ('<li class="row in">'
                '<a class="row-main" href="%s" rel="noopener" target="_blank">'
                '<span class="row-n">%s</span><span class="row-d">%s</span>%s'
                '<span class="row-u">%s</span></a>'
                '<span class="row-x">'
                '<button class="row-fav" type="button" data-fav="%s" data-n="%s" data-d="%s" '
                'data-s="%s" data-c="%s" data-label="%s" aria-pressed="false" aria-label="Save %s" title="Save %s">'
                '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg></button>'
                '<a class="row-more" href="../../s/%s/" aria-label="Details for %s" title="Details for %s">'
                '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.1"/><path d="M8 7.3v3.6M8 5.1v.1"/></svg></a>'
                '</span></li>') % (esc(s['u']), esc(s['n']), esc(s['d']), chip, esc(dom),
                                   esc(s['u']), esc(s['n']), esc(s['d']), slug, esc(cat_name),
                                   esc(s['n']), esc(s['n']), esc(s['n']), slug, esc(s['n']), esc(s['n']))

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
        page = re.sub(r'fav\.js(\?v=[0-9a-z]+)?', 'fav.js?v=' + favver, page)
        page = re.sub(r'style\.css(\?v=[0-9a-z]+)?', 'style.css?v=' + cssver, page)
        for a in ['news/', 'saved/', 'style.css', 'app.js', 'fav.js', 'theme.js', 'favicon.svg', 'bricolage-latin.woff2',
                  'bricolage-latin-ext.woff2', 'jbmono-latin.woff2', 'jbmono-latin-ext.woff2',
                  'plex-arabic-400.woff2', 'plex-arabic-600.woff2', 'og.png',
                  'manifest.webmanifest', 'pwa.js', 'icon-192.png', 'icon-512.png']:
            page = page.replace('href="%s' % a, 'href="../../%s' % a).replace('src="%s' % a, 'src="../../%s' % a)
        # the header's home control has to leave the category, not reload it
        page = page.replace('<a class="home-btn" href="./"', '<a class="home-btn" href="../../"')
        page = re.sub(r'<nav class="rail"[^>]*>.*?</nav>',
                      '<nav class="rail" id="rail" aria-label="Categories">\n' + sidebar(c['id'], '../../') + '\n</nav>',
                      page, flags=re.S)
        page = re.sub(r'<ol class="list" id="list"[^>]*>.*?</ol>',
                      price_bar(idx, members, sites, price, OSS_URLS) + '\n<ol class="list" id="list" data-static="1">\n'
                      + '\n'.join(row(i, c['name']) for i in idn) + '\n</ol>',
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
        page = page.replace('<!--new:week-->', '')
        page = fill_counts(page, sites, cats)
        (d / 'index.html').write_text(page.replace('</head>', vcheck('../../')), encoding='utf-8')
        written += 1

    # the root landing page doubles as the template: keep its served numbers honest too
    root = tpl
    root = re.sub(r'(<span id="num">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(sites):,}" + m.group(2), root, count=1)
    root = re.sub(r'(<span id="foot-n">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(sites):,}" + m.group(2), root, count=1)
    root = re.sub(r'(<span id="foot-c">)[^<]*(</span>)', lambda m: m.group(1) + f"{len(cats):,}" + m.group(2), root, count=1)
    root = re.sub(r'app\.js(\?v=[0-9a-z]+)?', 'app.js?v=' + ver, root)
    root = re.sub(r'fav\.js(\?v=[0-9a-z]+)?', 'fav.js?v=' + favver, root)
    root = re.sub(r'style\.css(\?v=[0-9a-z]+)?', 'style.css?v=' + cssver, root)
    try:
        import importlib.util as _ilu5
        _sp5 = _ilu5.spec_from_file_location('new_week',
                                             os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          'new_week.py'))
        _mod5 = _ilu5.module_from_spec(_sp5)
        _sp5.loader.exec_module(_mod5)
        root = root.replace('<!--new:week-->', _mod5.block(sites, cats))
        print('  new this week: %d entries in the last seven days' % _mod5.page(cssver, favver, sites, cats))
    except Exception as exc:
        print('  new-this-week skipped: %s' % exc)
        root = root.replace('<!--new:week-->', '')
    root = fill_counts(root, sites, cats)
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
    # written every build: the stamp has to move with the deploy
    (ROOT / 'index.html').write_text(root.replace('</head>', vcheck('')), encoding='utf-8')
    write_404(root, len(cats))

    if (ROOT / 'news.json').exists():
        build_news_page(root)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm.append('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>' % (BASE, today))
    if (ROOT / 'news.json').exists():
        sm.append('  <url><loc>%snews/</loc><lastmod>%s</lastmod><changefreq>hourly</changefreq><priority>0.7</priority></url>' % (BASE, today))
    for c in cats:
        sm.append('  <url><loc>%sc/%s/</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>' % (BASE, c['id'], today))
    sm.append('  <url><loc>%snew/</loc><lastmod>%s</lastmod><changefreq>daily</changefreq><priority>0.6</priority></url>' % (BASE, today))
    sm.append('  <url><loc>%sprivacy/</loc><lastmod>%s</lastmod><changefreq>yearly</changefreq><priority>0.2</priority></url>' % (BASE, today))
    sm.append('  <url><loc>%ssaved/</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>0.4</priority></url>' % (BASE, today))
    for site in sites:
        sm.append('  <url><loc>%ss/%s/</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>'
                  % (BASE, site_slug(site['u'], site['n']), today))
    sm.append('</urlset>')
    (ROOT / 'sitemap.xml').write_text('\n'.join(sm) + '\n', encoding='utf-8')
    (ROOT / 'version.json').write_text(json.dumps({'build': BUILD}) + '\n', encoding='utf-8')
    page_count, page_bytes = build_site_pages(cats, sites, members, price, cssver, favver)
    build_saved_page(cssver, favver, savedver, len(sites))
    print('wrote %d category pages, %d sitemap urls, data=%s, app.js=%s' % (written, len(sm) - 3, data_name, ver))
    # the alternatives pages are part of the site, not a separate step: this runs
    # last so a rebuild by the hourly action regenerates them too, instead of
    # quietly dropping them from the sitemap and from the tool pages
    try:
        import importlib.util as _ilu
        _sp = _ilu.spec_from_file_location('build_alternatives',
                                           os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                        'build_alternatives.py'))
        _mod = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(_mod)
        _mod.main()
    except Exception as exc:
        print('  alternatives pages skipped: %s' % exc)
    # the account and privacy pages: part of the build, so the hourly action
    # regenerates them instead of dropping them
    try:
        import importlib.util as _ilu2
        _sp2 = _ilu2.spec_from_file_location('account_pages',
                                             os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          'account_pages.py'))
        _mod2 = _ilu2.module_from_spec(_sp2)
        _sp2.loader.exec_module(_mod2)
        _mod2.build(cssver, favver, account_version(), firebase_config(), BASE)
    except Exception as exc:
        print('  account page skipped: %s' % exc)
    # oss.json: the open-source flag the compare page already publishes, in the
    # form the category filter needs. Written from that file so there is one
    # source for the fact, not two that can drift apart.
    try:
        _cmp = json.load(open(os.path.join(ROOT, 'compare', 'index.json'), encoding='utf-8'))
        _urls = {}
        for _k, _v in (_cmp.get('items') or {}).items():
            if _v.get('o') and _v.get('u'):
                _urls[norm_url(_v['u'])] = 1
        _oss = {'generated': _cmp.get('generated'), 'count': len(_urls), 'urls': _urls}
        open(os.path.join(ROOT, 'oss.json'), 'w', encoding='utf-8').write(
            json.dumps(_oss, ensure_ascii=False, separators=(',', ':')) + '\n')
        print('  open source filter: %d tools' % len(_urls))
    except Exception as exc:
        print('  oss.json skipped: %s' % exc)
    # the side panel is on every page, so it goes last: it writes panel.json and
    # injects its button and script into every page that exists by then
    try:
        import importlib.util as _ilu3
        _sp3 = _ilu3.spec_from_file_location('panel',
                                             os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          'panel.py'))
        _mod3 = _ilu3.module_from_spec(_sp3)
        _sp3.loader.exec_module(_mod3)
        print('  side panel on %d pages' % _mod3.build(data))
    except Exception as exc:
        print('  side panel skipped: %s' % exc)
    print('built in %.1fs; site pages %.1f MB of the repo' % (time.time() - started, page_bytes / 1048576.0))

if __name__ == '__main__':
    import sys
    if '--logos' in sys.argv:
        # fetch the outlets' marks only, no page build
        fetch_logos()
        sys.exit(0)
    if '--news' in sys.argv:
        fetch_news()
    main()
