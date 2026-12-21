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


def _thumb(img, source):
    if img:
        return ('<span class="nthumb"><img src="%s" alt="" width="480" height="270" loading="lazy" '
                'decoding="async" referrerpolicy="no-referrer" '
                'onerror="this.parentNode.classList.add(\'nthumb-ph\');this.remove()"></span>') % esc(img)
    return '<span class="nthumb nthumb-ph" aria-hidden="true">' + NLOGO + '</span>'


NLOGO = '<svg class="nlogo" viewBox="0 0 64 64" aria-hidden="true"><rect x="14" y="14" width="8" height="36" rx="4" fill="#FF4A1C"/><rect x="27" y="14" width="8" height="36" rx="4" fill="#EDEAE3"/><rect x="40" y="14" width="8" height="24" rx="4" fill="#EDEAE3"/></svg>'


NMORE_CSS = (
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
                  'plex-arabic-400.woff2', 'plex-arabic-600.woff2']:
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
                        '<script type="application/ld+json">%s</script>\n%s</head>' % (BASE, ld, nmore), 1)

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
                esc(it['u']), _thumb(it.get('i', ''), it['s']),
                esc(it['t']), esc(it['s']), when, esc(it['s']), esc(it['s'])))
        body.append('</ul>')

    sources = ', '.join(sorted({it['s'] for it in items}))
    page = head + """
<body data-news="1">
<header class="top">
  <a class="mark" href="../" aria-label="AKRAM / INDEX, home">
    <span class="mark-a">AKRAM</span><span class="mark-s">/</span><span class="mark-b">INDEX</span>
  </a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
    <kbd id="hint">/</kbd>
  </div>
  <div class="ctl">
    <a class="home-btn" href="../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
    <button class="shuffle" id="shuffle" type="button" title="Open a random site" aria-label="Open a random site">
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 4h3l6 8h3M2 12h3l2.2-3M11 1.5L14 4l-3 2.5M11 9.5L14 12l-3 2.5"/></svg>
      <span>Shuffle</span>
    </button>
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
          home: 'Home', shuffle: 'Shuffle', langLabel: 'Switch language',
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
          shuffle: '\u0639\u0634\u0648\u0627\u0626\u064a',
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
    var shb = document.querySelector('.shuffle span'); if (shb) shb.textContent = t('shuffle');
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

  // shuffle reads the index only when it is asked for
  document.getElementById('shuffle').addEventListener('click', function () {
    var meta = document.querySelector('meta[name="sites-src"]');
    var src = (meta && meta.getAttribute('content')) || 'sites.json';
    fetch('../' + src).then(function (r) { return r.json(); }).then(function (d) {
      var sites = d.sites || [];
      var pick = sites[Math.floor(Math.random() * sites.length)];
      if (pick && pick.u) window.open(pick.u, '_blank', 'noopener');
      else location.href = '../';
    }).catch(function () { location.href = '../'; });
  });
})();
</script>
<script>
(function () {
  var NLOGO_JS = '<svg class="nlogo" viewBox="0 0 64 64" aria-hidden="true"><rect x="14" y="14" width="8" height="36" rx="4" fill="#FF4A1C"/><rect x="27" y="14" width="8" height="36" rx="4" fill="#EDEAE3"/><rect x="40" y="14" width="8" height="24" rx="4" fill="#EDEAE3"/></svg>';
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
      : '<span class="nthumb nthumb-ph" aria-hidden="true">' + NLOGO_JS + '</span>';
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
                .replace('__FIRST__', str(NEWS_FIRST_PAGE)))
    (ROOT / 'news').mkdir(exist_ok=True)
    (ROOT / 'news' / 'index.html').write_text(page, encoding='utf-8')
    print('wrote news/index.html with %d items' % len(items))
    return page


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
        for a in ['news/', 'style.css', 'app.js', 'theme.js', 'favicon.svg', 'bricolage-latin.woff2',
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

    if (ROOT / 'news.json').exists():
        build_news_page(root)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm.append('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>' % (BASE, today))
    if (ROOT / 'news.json').exists():
        sm.append('  <url><loc>%snews/</loc><lastmod>%s</lastmod><changefreq>hourly</changefreq><priority>0.7</priority></url>' % (BASE, today))
    for c in cats:
        sm.append('  <url><loc>%sc/%s/</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>' % (BASE, c['id'], today))
    sm.append('</urlset>')
    (ROOT / 'sitemap.xml').write_text('\n'.join(sm) + '\n', encoding='utf-8')
    print('wrote %d category pages, %d sitemap urls, data=%s, app.js=%s' % (written, len(cats) + 1, data_name, ver))

if __name__ == '__main__':
    import sys
    if '--news' in sys.argv:
        fetch_news()
    main()
