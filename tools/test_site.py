#!/usr/bin/env python3
"""Check the deployed site, not the working copy.

Run it after a deploy:  python3 tools/test_site.py
Every check below is an assertion about what a visitor actually receives.
A fix that matters gets a check here so it cannot come back.
"""
import argparse, html, json, random, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://akramcrypto.github.io/design-index/'
UA = 'akram-index-test/1.0 (+site self-check)'
FAILS = []
PASSES = 0
CACHE = {}


def fetch(path, tries=2):
    """One page, cache-busted, with the retries a flaky CDN needs."""
    url = path if path.startswith('http') else BASE + path
    sep = '&' if '?' in url else '?'
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url + sep + 'cb=%d' % int(time.time() * 1000),
                                         headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                return r.status, body
        except urllib.error.HTTPError as e:
            return e.code, b''
        except Exception:
            if attempt == tries - 1:
                return 0, b''
            time.sleep(1)
    return 0, b''


def text(path):
    if path not in CACHE:
        code, body = fetch(path)
        CACHE[path] = (code, body.decode('utf-8', 'replace'))
    return CACHE[path]


def check(name, ok, detail=''):
    global PASSES
    if ok:
        PASSES += 1
        print('  ok   %s' % name)
    else:
        FAILS.append((name, detail))
        print('  FAIL %s%s' % (name, (' - ' + detail) if detail else ''))


def fmt(n):
    return f"{n:,}"


def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--sample', type=int, default=40)
    args = ap.parse_args()
    BASE = args.base if args.base.endswith('/') else args.base + '/'

    print('testing %s\n' % BASE)

    # ---------------------------------------------------------------- data
    code, name = text('data-current.txt')
    data_name = name.strip() or 'sites.json'
    code, raw = text(data_name)
    data = json.loads(raw) if code == 200 and raw.strip().startswith('{') else {'sites': [], 'categories': []}
    sites, cats = data['sites'], data['categories']
    n_sites, n_cats = len(sites), len(cats)
    print('data: %s sites, %s categories (from %s)' % (fmt(n_sites), fmt(n_cats), data_name))

    print('\n-- sitemap')
    code, sm = text('sitemap.xml')
    check('sitemap.xml is served', code == 200, 'status %s' % code)
    locs = re.findall(r'<loc>([^<]+)</loc>', sm)
    alt_urls = [u for u in locs if '/alternatives/' in u]
    # root, news, new, categories, saved, privacy, one per site, the alternatives set
    expect = 1 + 1 + 1 + n_cats + 1 + 1 + n_sites + len(alt_urls)
    check('sitemap lists every page', len(locs) == expect, '%d urls, expected %d' % (len(locs), expect))
    check('sitemap carries the alternatives pages', len(alt_urls) >= 5 and
          any(u.rstrip('/').endswith('/alternatives') for u in alt_urls), '%d alternatives urls' % len(alt_urls))
    check('sitemap urls are absolute', all(u.startswith(BASE) for u in locs),
          [u for u in locs if not u.startswith(BASE)][:1].__str__())
    check('sitemap carries the saved page', (BASE + 'saved/') in locs)
    site_locs = [u for u in locs if '/s/' in u]
    check('sitemap carries a page per site', len(site_locs) == n_sites,
          '%d site urls' % len(site_locs))
    check('sitemap urls are unique', len(set(locs)) == len(locs))

    # ---------------------------------------------------------------- index
    print('\n-- index')
    code, index = text('')
    check('index.html is served', code == 200, 'status %s' % code)
    check('index title', '<title>Index' in index and 'AKRAM / INDEX' in index)
    m = re.search(r'<meta name="description" content="([^"]*)"', index)
    check('index description counts come from the data',
          bool(m) and fmt(n_sites) in m.group(1) and fmt(n_cats) in m.group(1),
          m.group(1) if m else 'no description')
    check('index ships one row per category',
          len(re.findall(r'<li class="crow">', index)) == n_cats,
          '%d rows' % len(re.findall(r'<li class="crow">', index)))
    check('index served count is the data count',
          ('<span id="num">%s</span>' % fmt(n_sites)) in index)
    check('index footer counts are the data counts',
          ('<span id="foot-n">%s</span>' % fmt(n_sites)) in index and
          ('<span id="foot-c">%s</span>' % fmt(n_cats)) in index)
    check('index has the saved link', 'saved-btn' in index and 'href="saved/"' in index)
    check('index loads the favourites module', 'fav.js?v=' in index)
    check('index carries a build stamp', '<meta name="build"' in index)

    # the stamp on a page must equal version.json, or every visit reloads
    code, ver = text('version.json')
    vbuild = (json.loads(ver).get('build') if code == 200 and ver.strip().startswith('{') else '')
    mm = re.search(r'<meta name="build" content="([^"]*)"', index)
    check('build stamp matches version.json', bool(mm) and mm.group(1) == vbuild,
          '%s vs %s' % (mm.group(1) if mm else '?', vbuild))

    # ---------------------------------------------------------------- assets
    print('\n-- assets')
    for asset in ('fav.js', 'saved.js', 'app.js', 'style.css'):
        code, _ = text(asset)
        check('%s is served' % asset, code == 200, 'status %s' % code)
    _, css = text('style.css')
    check('copy guard: user-select is off outside fields', 'user-select:none' in css)
    check('style.css has no rule without a selector',
          not re.search(r'^\s*\{', css, re.M), 'a declaration block lost its selector')
    _, app = text('app.js')
    check('copy guard is wired in app.js', 'noCopyGuard' in app)
    check('app.js carries no frozen counts',
          '8,949' not in app and '8,387' not in app and '39 categories' not in app)
    _, fav = text('fav.js')
    _, sv = text('saved.js')
    check('favourites key is the stored list', "idx-saved" in fav)
    check('share link carries the list in the fragment', "'#/l/'" in sv or '#/l/' in sv)
    check('nothing in the client posts the list anywhere',
          not re.search(r'fetch\([^)]*idx-saved', fav + sv) and 'XMLHttpRequest' not in fav + sv)

    # ---------------------------------------------------------------- category pages
    print('\n-- %d category pages' % n_cats)
    cat_problems = []
    cat_rows = {}
    for c in cats:
        code, page = text('c/%s/' % c['id'])
        if code != 200:
            cat_problems.append('%s: status %s' % (c['id'], code))
            continue
        rows = len(re.findall(r'<li class="row in">', page))
        cat_rows[c['id']] = rows
        if rows != c['n']:
            cat_problems.append('%s: %d rows, data says %d' % (c['id'], rows, c['n']))
        # a filter bar is served only where there is something to filter: a bar
        # whose every count is zero is a control that cannot do anything
        has_bar = 'id="pricebar"' in page
        if has_bar:
            for price in ('all', 'free', 'paid'):
                if 'data-price="%s"' % price not in page:
                    cat_problems.append('%s: no %s filter' % (c['id'], price))
            if 'Not confirmed' in page and 'data-price="unknown"' not in page:
                cat_problems.append('%s: names an unknown count with no way to pick it' % c['id'])
        else:
            if re.search(r'Pricing is recorded for 0 of', page):
                cat_problems.append('%s: shows the zero-pricing line with no bar' % c['id'])
        cat_bars = cat_bars if 'cat_bars' in dir() else {}
        cat_bars[c['id']] = has_bar
        if ('<link rel="canonical" href="%sc/%s/">' % (BASE, c['id'])) not in page:
            cat_problems.append('%s: canonical is wrong' % c['id'])
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
        try:
            obj = json.loads(ld.group(1))
            if obj.get('numberOfItems') != c['n']:
                cat_problems.append('%s: json-ld says %s items' % (c['id'], obj.get('numberOfItems')))
        except Exception:
            cat_problems.append('%s: json-ld does not parse' % c['id'])
        if 'class="row-fav"' not in page or 'class="row-more"' not in page:
            cat_problems.append('%s: a row is missing its save or details control' % c['id'])
        if ('data-c="%s"' % html.escape(c['name'], quote=True)) not in page:
            cat_problems.append('%s: saved rows do not carry their category' % c['id'])
        if '<a class="row-main" href=' not in page:
            cat_problems.append('%s: rows lost their direct link' % c['id'])
        if 'data-price="all"' in page:
            m2 = re.search(r'data-price="all"[^>]*>.*?<span class="pb-n" dir="ltr">([\d,]+)</span>', page, re.S)
            if not m2 or m2.group(1) != fmt(c['n']):
                cat_problems.append('%s: the All count is not the category count' % c['id'])
    check('every category page is right', not cat_problems, '; '.join(cat_problems[:4]))
    check('some category pages carry the filter bar', any(cat_bars.values()))
    check('a category with no recorded facts gets no empty bar', not all(cat_bars.values()))

    # the filter counts have to add up, or the bar is lying
    bad_sum = []
    for c in cats[:8]:
        code, page = text('c/%s/' % c['id'])
        nums = dict(re.findall(r'data-price="([a-z]+)"[^>]*>.*?<span class="pb-n" dir="ltr">([\d,]+)</span>', page, re.S))
        total = sum(int(v.replace(',', '')) for k, v in nums.items() if k != 'all')
        if nums.get('all') and total != int(nums['all'].replace(',', '')):
            bad_sum.append('%s: %s vs %s' % (c['id'], total, nums['all']))
    check('filter counts add up to the category', not bad_sum, '; '.join(bad_sum))

    # ---------------------------------------------------------------- site pages
    print('\n-- site pages (%d sampled)' % args.sample)
    slugs = sorted(set(re.findall(r'href="\.\./\.\./(s/[a-z0-9-]+/)"', text('c/stock-photos/')[1])))
    rnd = random.Random(20261221)
    picks = [s for s in slugs]
    all_slugs = sorted(set(re.findall(r'<loc>%ss/([a-z0-9-]+)/</loc>' % re.escape(BASE), sm)))
    # a fixed pick can also come up in the random draw; the same page twice is
    # not a duplicate title, so the sample is de-duplicated before it is fetched
    sample = list(dict.fromkeys(picks[:6] + [ 's/%s/' % s for s in rnd.sample(all_slugs, min(args.sample, len(all_slugs))) ]))
    titles, problems, worst = [], [], (0, '')
    for slug in sample:
        code, page = text(slug)
        if code != 200:
            problems.append('%s: status %s' % (slug, code))
            continue
        size = len(page.encode('utf-8'))
        if size > worst[0]:
            worst = (size, slug)
        t = re.search(r'<title>([^<]+)</title>', page)
        if not t or not t.group(1).strip():
            problems.append('%s: no title' % slug)
        else:
            titles.append(t.group(1))
        if ('<link rel="canonical" href="%s%s">' % (BASE, slug)) not in page:
            problems.append('%s: canonical is not self' % slug)
        if '<meta name="description" content=""' in page:
            problems.append('%s: empty description' % slug)
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
        try:
            obj = json.loads(ld.group(1))
            if obj.get('@type') != 'WebPage' or 'breadcrumb' not in obj:
                problems.append('%s: json-ld is not a WebPage with a breadcrumb' % slug)
        except Exception:
            problems.append('%s: json-ld does not parse' % slug)
        if '<h1 class="site-title">' not in page:
            problems.append('%s: no heading' % slug)
        if 'class="btn-visit"' not in page or 'target="_blank"' not in page:
            problems.append('%s: no outbound link' % slug)
        if '<li><a href="../../s/' not in page:
            problems.append('%s: no related sites' % slug)
        if '<meta name="build"' in page:
            problems.append('%s: carries a build stamp, so every deploy rewrites it' % slug)
    check('sampled site pages are complete', not problems, '; '.join(problems[:4]))
    check('titles are unique across the sample', len(set(titles)) == len(titles),
          '%d titles, %d unique' % (len(titles), len(set(titles))))
    check('a site page stays lean', worst[0] < 12000, 'largest sampled %d bytes (%s)' % worst)

    # the first entry in a category used to show only five neighbours
    first = re.search(r'href="\.\./\.\./(s/[a-z0-9-]+/)"', text('c/stock-photos/')[1])
    if first:
        code, page = text(first.group(1))
        related = page.count('<li><a href="../../s/')
        check('a site page lists eight neighbours', related == 8, '%d related links' % related)

    # a row's details link has to land on the page the build wrote
    row = re.search(r'<a class="row-more" href="\.\./\.\./(s/[a-z0-9-]+/)"', text('c/stock-photos/')[1])
    if row:
        code, page = text(row.group(1))
        check('a row details link resolves', code == 200, 'status %s for %s' % (code, row.group(1)))
        check('the page it lands on is the same site',
              ('<link rel="canonical" href="%s%s">' % (BASE, row.group(1))) in page)

    # ---------------------------------------------------------------- saved page
    print('\n-- saved page')
    code, saved = text('saved/')
    check('saved/ is served', code == 200, 'status %s' % code)
    check('saved page has the list container', 'id="saved-list"' in saved)
    check('saved page loads both scripts', 'saved.js?v=' in saved and 'fav.js?v=' in saved)
    check('saved page can take a shared list', 'id="import"' in saved)
    check('saved page canonical', ('<link rel="canonical" href="%ssaved/">' % BASE) in saved)

    # ---------------------------------------------------------------- account and privacy
    print('\n-- account and privacy')
    code, acct = text('account/')
    check('account page is served', code == 200, 'status %s' % code)
    check('account page has the account block', 'id="acct"' in acct)
    check('account page is not indexed', 'name="robots" content="noindex' in acct)
    check('account page carries the same header', 'class="saved-btn"' in acct)
    # the page must say which state it is in, and with no config it has to say so
    # in the markup itself, because no script runs on it at all
    if 'window.__FB__' in acct:
        check('account page states its real state', 'data-state="loading"' in acct)
    else:
        check('account page says sign-in is not set up',
              'data-state="unconfigured"' in acct and 'Sign-in is not set up' in acct)
    if 'window.__FB__' in acct:
        check('a config present means account.js is loaded', 'account.js?v=' in acct)
        check('the injected config carries no private key',
              'private_key' not in acct and 'serviceAccount' not in acct)
    else:
        check('no config means no Firebase script on the page', 'account.js' not in acct)

    code, priv = text('privacy/')
    check('privacy page is served', code == 200, 'status %s' % code)
    check('privacy page says what is stored', 'Firestore' in priv)
    check('privacy page says how to delete it', 'Delete what is stored' in priv)
    sm = text('sitemap.xml')[1] or ''
    check('privacy page is in the sitemap', (BASE + 'privacy/') in sm)
    check('the account page is kept out of the sitemap', (BASE + 'account/') not in sm)

    # ---------------------------------------------------------------- the rest of the site
    print('\n-- news and 404')
    code, news = text('news/')
    check('news page is served', code == 200, 'status %s' % code)
    check('news page still has cards', 'class="ncard"' in news)
    code, body404 = fetch(BASE + 'nope-404-check/')
    check('a missing page answers 404', code == 404, 'status %s' % code)
    code, own404 = text('404.html')
    check('the 404 page carries the same header', 'class="saved-btn"' in own404)

    # ---------------------------------------------------------------- every page loads its stylesheet
    # A page can answer 200, carry a stylesheet link and still render as bare
    # HTML if that link is one level too deep: the alternatives hub shipped that
    # way. Each page's own depth decides how many ../ its asset paths need.
    print('\n-- asset paths match each page\'s depth')
    def depth_of(path):
        # /alternatives/ is served by alternatives/index.html: one level down
        return len([p for p in path.split('/') if p])
    for label, path in (('the alternatives hub', 'alternatives/'),
                        ('an alternative page', 'alternatives/figma/'),
                        ('the news page', 'news/'),
                        ('the saved page', 'saved/'),
                        ('the account page', 'account/'),
                        ('the privacy page', 'privacy/')):
        code, body = text(path)
        m = re.search(r'href="([^"]*?)style\.css', body)
        ups = m.group(1).count('../') if m else -1
        check('%s links its stylesheet at the right depth' % label,
              ups == depth_of(path), 'needs %d ../, has %s' % (depth_of(path), ups))

    print('\n-- robots.txt')
    code, rb = fetch('robots.txt')
    check('robots.txt is served', code == 200, 'status %s' % code)
    check('robots.txt allows crawling', 'Allow: /' in rb.decode('utf-8', 'replace'))
    check('robots.txt names the sitemap', (BASE + 'sitemap.xml') in rb.decode('utf-8', 'replace'))

    print('\n-- the saved page is personal, not indexable')
    code, saved = text('saved/')
    check('the saved page is kept out of search results', 'noindex' in saved)
    check('the saved page no longer claims the list lives only in this browser',
          'kept in this browser' not in saved.lower())

    print('\n-- new this week')
    code, home_html = text('./')
    check('the home page shows the new-this-week block', 'id="new-week"' in home_html)
    code, cat_html = text('c/design-tools/')
    check('a category page does not carry the home page\'s block', 'id="new-week"' not in cat_html)
    code, new_html = text('new/')
    check('the new page is served', code == 200, 'status %s' % code)
    check('the new page groups entries under a real day', 'class="nw-day"' in new_html)

    print('\n%d checks passed, %d failed' % (PASSES, len(FAILS)))
    if FAILS:
        for name, detail in FAILS:
            print('  FAIL %s: %s' % (name, detail))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
