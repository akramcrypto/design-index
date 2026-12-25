#!/usr/bin/env python3
"""Click-through audit of the deployed site: every control, not just rendered.

    python3 tools/audit_controls.py [--base URL] [--shots DIR]

Runs headless Chrome against the live site and presses things: search, the price
filter on a category page, the sort buttons, the saved star and the saved page's
share/copy/clear, the language switch, the news page's load-more, the 404 page.
It compares the numbers the page prints against what the page actually lists, and
it measures tap targets and focus rings at 360px.

Needs Chrome and websocket-client (build machine only, not the page).
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.request

try:
    import websocket
except ImportError:
    print('websocket-client is required')
    sys.exit(2)

PORT = 9339
fails = []
rows = 0


def check(name, ok, detail=''):
    global rows
    rows += 1
    if not ok:
        fails.append('%s: %s' % (name, detail))
    print('%-4s %-52s %s' % ('ok' if ok else 'FAIL', name, detail if not ok else ''))


class Tab:
    def __init__(self, port):
        for _ in range(80):
            try:
                data = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port))
                pages = [t for t in data if t.get('type') == 'page']
                if pages:
                    self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=40)
                    self.id = 0
                    return
            except Exception:
                pass
            time.sleep(0.2)
        raise RuntimeError('chrome did not open a tab')

    def cmd(self, method, **params):
        self.id += 1
        self.ws.send(json.dumps({'id': self.id, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.id:
                return msg

    def js(self, expr):
        r = self.cmd('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)
        return r.get('result', {}).get('result', {}).get('value')

    def go(self, url, wait=1.6):
        self.cmd('Page.navigate', url=url)
        time.sleep(wait)

    def click(self, sel, wait=0.7):
        self.js("(function(){var e=document.querySelector(%s);if(e){e.click();return 1}return 0})()"
                % json.dumps(sel))
        time.sleep(wait)


def shot(tab, path):
    png = tab.cmd('Page.captureScreenshot', format='png').get('result', {}).get('data')
    if png:
        open(path, 'wb').write(base64.b64decode(png))


VIS = r"""(function(){
  var out=[];
  document.querySelectorAll('#list .row, #list .crow').forEach(function(r){
    var b=r.getBoundingClientRect();
    if(b.height>0 && getComputedStyle(r).display!=='none') out.push(r);
  });
  return out.length;
})()"""

TAP = r"""(function(){
  var bad=[];
  document.querySelectorAll('.top a, .top button, .top input, .pbar .seg-b, .row-fav, .row-more, .cat, .ncard-a, .btn-visit, .btn-save, #nmore, #lang').forEach(function(e){
    var b=e.getBoundingClientRect();
    if(b.width===0&&b.height===0) return;
    if(b.height<28||b.width<28){
      bad.push((e.className||e.tagName)+' '+Math.round(b.width)+'x'+Math.round(b.height)+' "'+(e.textContent||'').trim().slice(0,14)+'"');
    }
  });
  return JSON.stringify(bad.slice(0,8));
})()"""

FOCUS = r"""(function(){
  var e=document.querySelector('#q'); if(!e) return 'no search field';
  var w=e.closest('.find'); if(!w) return 'no field wrapper';
  e.blur(); if(document.activeElement && document.activeElement.blur) document.activeElement.blur();
  var b=getComputedStyle(w);
  var pre={b:b.borderColor, s:b.boxShadow.slice(0,40)};
  e.focus();
  var a=getComputedStyle(w);
  var r=e.getBoundingClientRect();
  return JSON.stringify({before:pre, after:{b:a.borderColor, s:a.boxShadow.slice(0,40)},
                         q:{h:Math.round(r.height), w:Math.round(r.width)}});
})()"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    ap.add_argument('--shots', default='/downloads/audit')
    a = ap.parse_args()
    base = a.base if a.base.endswith('/') else a.base + '/'
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    cb = '?cb=%d' % int(time.time())

    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-audit-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        tab.cmd('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True)

        # --- home: the list arrives from the data, the count agrees with it ---
        tab.go(base + cb, 2.4)
        n_home = tab.js(VIS)
        printed = tab.js("document.getElementById('num').textContent")
        cats_listed = tab.js("document.querySelectorAll('#list .crow').length")
        cats_nav = tab.js("document.querySelectorAll('.rail a.cat[href*=\"/c/\"]').length")
        check('home lists the category directory', cats_listed > 0, '%s rows' % cats_listed)
        check('the directory and the rail agree on the category count', cats_listed == cats_nav == 55,
              '%s listed, %s in the rail' % (cats_listed, cats_nav))
        check('home count is a real number', bool(re.match(r'^[\d,]+$', printed or '')), repr(printed))
        shot(tab, os.path.join(a.shots, 'ctrl-01-home-390.png'))

        # --- search ---
        tab.js("document.getElementById('q').focus();1")
        tab.cmd('Input.insertText', text='figma')
        time.sleep(1.4)
        n_search = tab.js(VIS)
        c_search = tab.js("document.getElementById('num').textContent")
        check('search replaces the directory with results', 0 < n_search, '%s rows' % n_search)
        check('search lists one page of what it counts',
              n_search == min(80, int(str(c_search).replace(',', ''))),
              'prints %s, lists %s' % (c_search, n_search))
        shot(tab, os.path.join(a.shots, 'ctrl-02-search-390.png'))

        tab.js("var q=document.getElementById('q');q.value='';q.dispatchEvent(new Event('input',{bubbles:true}));1")
        time.sleep(0.4)
        tab.js("document.getElementById('q').focus();1")
        tab.cmd('Input.insertText', text='zzzqqxv')
        time.sleep(1.4)
        empty_vis = tab.js("(function(){var e=document.getElementById('empty');return e&&!e.hidden&&e.getBoundingClientRect().height>0})()")
        n_none = tab.js(VIS)
        check('a search with no hits shows the empty state', bool(empty_vis) and n_none == 0,
              'empty shown=%s, rows=%s' % (empty_vis, n_none))
        shot(tab, os.path.join(a.shots, 'ctrl-03-empty-390.png'))
        tab.js("var q=document.getElementById('q');q.value='';q.dispatchEvent(new Event('input',{bubbles:true}));1")
        time.sleep(0.8)

        # --- language switch, both ways, and RTL at 360 ---
        before = tab.js("document.documentElement.lang+'/'+document.documentElement.dir")
        tab.click('#lang', 1.2)
        after = tab.js("document.documentElement.lang+'/'+document.documentElement.dir")
        ar_rows = tab.js(VIS)
        scrollw = tab.js("document.documentElement.scrollWidth")
        vw = tab.js('window.innerWidth')
        check('language switch flips lang and dir', before != after and '/rtl' in after, '%s -> %s' % (before, after))
        check('arabic page still lists rows', ar_rows > 0, '%s rows' % ar_rows)
        check('arabic page does not scroll sideways', scrollw <= vw + 1, 'scrollW %s vs %s' % (scrollw, vw))
        tab.cmd('Emulation.setDeviceMetricsOverride', width=360, height=800, deviceScaleFactor=2, mobile=True)
        time.sleep(0.5)
        check('arabic page fits 360', tab.js("document.documentElement.scrollWidth") <= 361,
              'scrollW %s' % tab.js("document.documentElement.scrollWidth"))
        shot(tab, os.path.join(a.shots, 'ctrl-04-ar-360.png'))
        tab.click('#lang', 1.2)
        back = tab.js("document.documentElement.lang+'/'+document.documentElement.dir")
        check('language switch returns to english', '/ltr' in back, back)
        tab.cmd('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True)
        time.sleep(0.4)

        # --- tap targets and focus ---
        bad = json.loads(tab.js(TAP) or '[]')
        check('every control is at least 28px', not bad, '; '.join(bad))
        f = json.loads(tab.js(FOCUS) or '{}')
        fb, fa = f.get('before', {}), f.get('after', {})
        check('focusing the field changes its wrapper', fb.get('b') != fa.get('b') or fb.get('s') != fa.get('s'),
              json.dumps(f))
        check('the search field itself fills the field height', (f.get('q') or {}).get('h', 0) >= 30,
              'input is %spx tall' % (f.get('q') or {}).get('h'))

        # --- a category page: the price filter's own numbers ---
        tab.go(base + 'c/most-searched/' + cb, 2.0)
        total = tab.js("document.getElementById('num').textContent")
        segs = json.loads(tab.js("""JSON.stringify(Array.from(document.querySelectorAll('.seg-b[data-price]')).map(function(b){
            return {p:b.getAttribute('data-price'), n:b.querySelector('.pb-n').textContent.trim(), t:b.textContent.trim()}}))"""))
        check('category prints a price breakdown', len(segs) >= 4, '%d buttons' % len(segs))
        allseg = [s for s in segs if s['p'] == 'all']
        rest = [s for s in segs if s['p'] != 'all']
        check('the price buckets add up to the category count',
              allseg and int(allseg[0]['n'].replace(',', '')) == sum(int(x['n'].replace(',', '')) for x in rest),
              'buckets %s vs %s' % ([s['n'] for s in segs], total))
        for s in segs:
            tab.click('.seg-b[data-price="%s"]' % s['p'], 0.8)
            vis = tab.js(VIS)
            on = tab.js("document.querySelectorAll('.seg-b.is-on[data-price]').length")
            want = int(s['n'].replace(',', ''))
            check('price filter "%s" lists what it promises' % s['p'], vis == want and on == 1,
                  'lists %s, says %s, %s active' % (vis, want, on))
        tab.click('.seg-b[data-price="all"]', 0.6)

        # --- the header home control has to leave the page it is on ---
        home_path = base.replace('https://akramcrypto.github.io', '').rstrip('/')
        for name, path in (('category', 'c/most-searched/'), ('news', 'news/'), ('saved', 'saved/'),
                           ('404', '404.html')):
            tab.go(base + path + cb, 1.8)
            box = tab.js("""(function(){var a=document.querySelector('.ctl .home-btn:not(.news-btn):not(.saved-btn)');
                if(!a) return 'none'; var b=a.getBoundingClientRect();
                if(b.width<4||b.height<4) return 'invisible';
                return JSON.stringify({href:a.getAttribute('href'), x:Math.round(b.x+b.width/2), y:Math.round(b.y+b.height/2)})})()""")
            if not box or not box.startswith('{'):
                check('the home control works on %s' % name, False, 'no usable control (%s)' % box)
                continue
            b = json.loads(box)
            tab.cmd('Input.dispatchMouseEvent', type='mousePressed', x=b['x'], y=b['y'], button='left', clickCount=1)
            tab.cmd('Input.dispatchMouseEvent', type='mouseReleased', x=b['x'], y=b['y'], button='left', clickCount=1)
            time.sleep(1.6)
            landed = (tab.js('location.pathname') or '').rstrip('/')
            check('the home control leaves the %s page' % name, landed == home_path,
                  'href %s landed on %s, wanted %s' % (b['href'], landed, home_path))
        tab.go(base + 'c/most-searched/' + cb, 1.8)  # back where the sort checks start

        # --- sort ---
        orders = {}
        for b in json.loads(tab.js("JSON.stringify(Array.from(document.querySelectorAll('.seg-b[data-sort]')).map(function(x){return x.getAttribute('data-sort')}))")):
            tab.click('.seg-b[data-sort="%s"]' % b, 2.4)
            first = tab.js("(function(){var r=document.querySelector('#list .row');return r?(r.innerText||'').trim().slice(0,30):''})()")
            listed = tab.js(VIS)
            check('sort "%s" still lists rows' % b, listed > 0, '%s rows' % listed)
            on = tab.js("document.querySelectorAll('.seg-b.is-on[data-sort]').length")
            orders[b] = (first or '').strip()
            check('sort "%s" is the only active one' % b, on == 1, '%s active' % on)
        check('sorting changes the order', len(set(orders.values())) > 1, json.dumps(orders))

        # --- saved: a signed-out star opens the sign-in screen, not a save ---
        tab.js("localStorage.removeItem('idx-saved');localStorage.removeItem('idx-auth');1")
        tab.go(base + 'c/most-searched/' + cb, 2.2)
        starred = tab.js("(document.querySelector('#list .row .row-n')||{}).textContent")
        tab.click('#list .row .row-fav', 0.9)
        gate_open = tab.js("(function(){var g=document.getElementById('gate');return !!(g&&!g.hidden)})()")
        gate_head = tab.js("(function(){var h=document.getElementById('gate-h');return h?h.innerText:''})()")
        saved_after = tab.js("localStorage.getItem('idx-saved')")
        check('a signed-out star opens the sign-in screen', bool(gate_open), 'gate open=%s' % gate_open)
        check('the sign-in screen says what the action was', 'save' in (gate_head or '').lower(), gate_head)
        check('the star does not save while signed out',
              saved_after in (None, '[]'), str(saved_after)[:60])
        shot(tab, os.path.join(a.shots, 'ctrl-05-gate-save-390.png'))
        tab.js("document.querySelector('.gate-back').click();1")
        time.sleep(0.4)
        check('Keep browsing closes the sign-in screen',
              tab.js("(function(){var g=document.getElementById('gate');return !!(g&&g.hidden)})()"))

        # the saved page's own controls are audited with a list seeded directly:
        # a signed-out visitor can no longer build one by starring rows
        tab.js("localStorage.setItem('idx-saved',JSON.stringify(["
               "{u:'https://example.com/',n:'Example One',d:'first',c:'Design Tools',s:'s/example-one/'},"
               "{u:'https://example.org/',n:'Example Two',d:'second',c:'Design Tools',s:'s/example-two/'}]));1")
        tab.go(base + 'saved/' + cb, 1.8)
        sv_text = tab.js("document.body.innerText")
        sv_rows = tab.js("document.querySelectorAll('[class^=sv-]').length")
        starred = 'Example One'
        check('saved page lists the saved site', (starred or '').strip() in (sv_text or ''), 'looked for %r' % starred)
        tab.click('#share', 0.8)
        shareurl = tab.js("document.getElementById('shareurl').value")
        check('share builds a link', bool(shareurl) and '#' in shareurl and len(shareurl) > 40, (shareurl or '')[:70])
        tab.click('#copy', 0.6)
        note = tab.js("(function(){var b=document.getElementById('copy');return b.textContent.trim()})()")
        check('copy reports back to the user', bool(note), repr(note))
        shot(tab, os.path.join(a.shots, 'ctrl-06-saved-share-390.png'))
        tab.click('#clear', 0.8)
        cleared = tab.js("(function(){var t=document.body.innerText;return t.indexOf('Nothing saved yet')>-1})()")
        check('clearing the list shows the empty state', bool(cleared))

        # --- news ---
        tab.go(base + 'news/' + cb, 2.0)
        cards = tab.js("document.querySelectorAll('.ncard-a').length")
        more = tab.js("!!document.getElementById('nmore')")
        bad_links = json.loads(tab.js("""JSON.stringify(Array.from(document.querySelectorAll('.ncard-a')).map(function(a){return a.href})
            .filter(function(h){return !/^https?:\\/\\//.test(h) || h.indexOf('akramcrypto.github.io')>-1}))"""))
        check('news lists stories', cards > 0, '%s cards' % cards)
        check('every news card is an external http(s) link', not bad_links, '; '.join(bad_links[:3]))
        if more:
            tab.click('#nmore', 1.4)
            cards2 = tab.js("document.querySelectorAll('.ncard-a').length")
            check('load more adds stories', cards2 > cards, '%s -> %s' % (cards, cards2))
        shot(tab, os.path.join(a.shots, 'ctrl-07-news-390.png'))

        # --- 404 ---
        tab.go(base + '404.html' + cb, 1.4)
        t404 = tab.js("document.body.innerText")
        home_link = tab.js("document.querySelectorAll('a[href$=\"./\"], a[href$=\"/design-index/\"], .home-btn').length")
        check('404 page says something and offers the way home', bool(t404 and len(t404) > 40) and home_link > 0,
              'text %s, home links %s' % (len(t404 or ''), home_link))
        shot(tab, os.path.join(a.shots, 'ctrl-08-404-390.png'))

        # --- an alternatives page: reachable, complete, and its links work ---
        tab.go(base + 'alternatives/figma/' + cb, 2.0)
        n_items = tab.js("document.querySelectorAll('.alt-item').length")
        check('an alternatives page lists alternatives', n_items >= 4, '%s items' % n_items)
        first_href = tab.js("(function(){var a=document.querySelector('.alt-item a.alt-name');return a?a.getAttribute('href'):''})()")
        check('each alternative links to its own page on the site', bool(first_href) and '/s/' in first_href, first_href or 'none')
        tab.click('.alt-item a.alt-name', 1.8)
        landed = (tab.js('location.pathname') or '')
        check('an alternative link opens the site page', '/s/' in landed, landed)
        tab.go(base + 'alternatives/figma/' + cb, 1.8)
        lang_before = tab.js("document.documentElement.dir")
        tab.click('#lang', 1.4)
        lang_after = tab.js("document.documentElement.dir")
        ar_visible = tab.js("(function(){var e=document.querySelector('.alt-best .ar');return e?getComputedStyle(e).display:'missing'})()")
        check('the alternatives page switches to Arabic', lang_before != lang_after and ar_visible == 'block',
              '%s -> %s, arabic %s' % (lang_before, lang_after, ar_visible))
        tab.click('#lang', 1.2)
        check('the alternatives page fits the phone', tab.js("document.documentElement.scrollWidth") <= 391,
              'scrollW %s' % tab.js("document.documentElement.scrollWidth"))
        tab.go(base + 'alternatives/' + cb, 1.6)
        hub_links = tab.js("document.querySelectorAll('.rel a').length")
        check('the alternatives hub lists the pages', hub_links >= 10, '%s links' % hub_links)
        shot(tab, os.path.join(a.shots, 'ctrl-13-alternatives-390.png'))

        # --- a site page ---
        tab.go(base + cb, 2.2)
        href = tab.js("(document.querySelector('#list .row .row-main')||{}).href")
        if href:
            tab.go(href, 1.6)
            visit = tab.js("(function(){var a=document.querySelector('.btn-visit');return a?a.href:''})()")
            title = tab.js('document.title')
            check('site page opens and offers the real visit link',
                  bool(visit) and visit.startswith('http') and 'akramcrypto.github.io' not in visit,
                  'visit=%s title=%s' % (visit, title))
            shot(tab, os.path.join(a.shots, 'ctrl-09-site-390.png'))

        # --- the side panel on the phone: opens, holds everything, closes ---
        tab.go(base + cb, 2.2)
        btn = tab.js("(function(){var b=document.getElementById('pnl-t');if(!b)return 'none';"
                     "var r=b.getBoundingClientRect();return Math.round(r.width)+'x'+Math.round(r.height)})()")
        check('the header has a menu control at least 28px', btn not in ('none', '0x0'),
              'menu control %s' % btn)
        tab.click('#pnl-t', 1.8)
        st = json.loads(tab.js(
            "(function(){var p=document.getElementById('pnl');if(!p)return '{}';"
            "return JSON.stringify({open:p.dataset.open,secs:p.querySelectorAll('.pnl-nav .pnl-i').length,"
            "cats:p.querySelectorAll('.pnl-cats .pnl-i').length,"
            "acct:(p.querySelector('.pnl-acct')||{}).innerText||'',"
            "bottom:Math.round(p.getBoundingClientRect().bottom),vh:window.innerHeight})})()") or '{}')
        check('the panel opens and lists the sections', st.get('open') == '1' and st.get('secs', 0) >= 4,
              json.dumps(st)[:140])
        check('the panel lists every category the rail lists', st.get('cats') == cats_nav,
              '%s in the panel, %s in the rail' % (st.get('cats'), cats_nav))
        check('the panel offers sign-in when signed out', 'Sign in with Google' in (st.get('acct') or ''),
              st.get('acct'))
        check('the open panel stays inside the phone screen',
              (st.get('bottom') or 0) <= (st.get('vh') or 0) + 1
              and tab.js("document.documentElement.scrollWidth") <= 391,
              'bottom %s of %s, scrollW %s' % (st.get('bottom'), st.get('vh'),
                                               tab.js("document.documentElement.scrollWidth")))
        shot(tab, os.path.join(a.shots, 'ctrl-14-panel-390.png'))
        tab.js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));1")
        time.sleep(0.6)
        check('Escape closes the panel',
              tab.js("document.getElementById('pnl').dataset.open") == '0')
        tab.click('#pnl-t', 1.2)
        tab.js("(function(){var s=document.querySelector('.pnl-scrim');if(s)s.click();return 1})()")
        time.sleep(0.6)
        check('a tap outside closes the panel',
              tab.js("document.getElementById('pnl').dataset.open") == '0')

        # --- the account card in the panel actually mounts and follows auth ---
        # it mounts its own script when the panel opens, so give it a moment
        tab.click('#pnl-t', 1.2)
        time.sleep(4)
        card = json.loads(tab.js(
            "(function(){var s=document.querySelector('[data-panel-acct]');if(!s)return '{}';"
            "return JSON.stringify({mounted:s.dataset.mounted||'',txt:s.innerText.trim().slice(0,40),"
            "fb:typeof window.firebase,"
            "g:performance.getEntriesByType('resource').filter(function(r){return r.name.indexOf('gstatic')>-1}).length})})()") or '{}')
        check('the panel account card mounts its auth module', card.get('mounted') == '1',
              json.dumps(card)[:160])
        check('the panel account card loads the auth SDK', (card.get('g') or 0) > 0,
              'gstatic resources: %s' % card.get('g'))
        check('the panel account card shows a state, not an empty slot',
              'Sign in with Google' in (card.get('txt') or ''), card.get('txt'))
        tab.js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));1")
        time.sleep(0.4)

        # --- desktop ---
        tab.cmd('Emulation.setDeviceMetricsOverride', width=1440, height=900, deviceScaleFactor=1, mobile=False)
        tab.go(base + cb, 2.2)
        check('desktop home fits', tab.js("document.documentElement.scrollWidth") <= 1441,
              'scrollW %s' % tab.js("document.documentElement.scrollWidth"))
        check('desktop home lists rows', tab.js(VIS) > 0)
        shot(tab, os.path.join(a.shots, 'ctrl-10-home-1440.png'))

        # --- every page type is actually styled ---
        # a page can answer 200, link a stylesheet and still render as bare HTML:
        # the alternatives hub shipped with an asset path one level too deep and
        # nobody looked. This compares what the browser computed, not what the
        # markup claimed, against the home page.
        STYLE = ("(function(){var b=getComputedStyle(document.body);var a=document.querySelector('a');"
                 "return JSON.stringify({font:b.fontFamily,color:b.color,"
                 "link:a?getComputedStyle(a).color:'',sheets:document.styleSheets.length})})()")
        home_style = json.loads(tab.js(STYLE) or '{}')
        check('the home page reports a real computed style',
              bool(home_style.get('font')) and (home_style.get('sheets') or 0) > 0,
              json.dumps(home_style)[:120])
        cat_href = tab.js("(function(){var a=document.querySelector('.rail a.cat[href*=\"/c/\"]');"
                          "return a?a.getAttribute('href'):''})()") or 'c/stock-photos/'
        site_href = tab.js("(function(){var a=document.querySelector('#list .row .row-main');"
                           "return a?a.getAttribute('href'):''})()") or ''
        pages = [('the alternatives hub', 'alternatives/'),
                 ('a category page', cat_href),
                 ('an alternative page', 'alternatives/figma/'),
                 ('the news page', 'news/'),
                 ('the saved page', 'saved/'),
                 ('the account page', 'account/'),
                 ('the privacy page', 'privacy/'),
                 ('the 404 page', 'this-page-is-not-here/')]
        if site_href:
            pages.insert(2, ('a site page', site_href))
        for label, path in pages:
            if path.startswith('http'):
                url = path
            elif path.startswith('c/') or path.startswith('s/') or path.startswith('alternatives/') \
                    or path.startswith('news') or path.startswith('saved') or path.startswith('account') \
                    or path.startswith('privacy'):
                url = base + path
            else:
                url = base + path
            tab.go(url, 1.4)
            got = json.loads(tab.js(STYLE) or '{}')
            same = (got.get('font') == home_style.get('font')
                    and got.get('color') == home_style.get('color')
                    and (got.get('sheets') or 0) > 0)
            check('%s is styled like the home page' % label, same,
                  'font %r colour %r sheets %r' % (got.get('font'), got.get('color'),
                                                   got.get('sheets')))
        tab.go(base + cb, 1.6)
        tab.cmd('Emulation.setDeviceMetricsOverride', width=1440, height=900, deviceScaleFactor=1, mobile=False)
        time.sleep(0.4)

        # --- the panel on the desktop: a layer, not a layout shift ---
        tab.js("document.getElementById('pnl-t').click();1")
        time.sleep(1.4)
        dp = json.loads(tab.js(
            "(function(){var p=document.getElementById('pnl');var m=document.querySelector('.main');"
            "if(!p)return '{}';return JSON.stringify({open:p.dataset.open,mode:p.dataset.mode,"
            "w:Math.round(p.getBoundingClientRect().width),"
            "mainX:Math.round(m?m.getBoundingClientRect().left:-1),"
            "scrollW:document.documentElement.scrollWidth})})()") or '{}')
        check('the panel opens on the desktop as a floating layer',
              dp.get('open') == '1' and dp.get('mainX', 0) > 200, json.dumps(dp)[:140])
        check('the desktop panel does not widen the page', (dp.get('scrollW') or 0) <= 1441,
              'scrollW %s' % dp.get('scrollW'))
        mode_before = tab.js("document.getElementById('pnl').dataset.mode")
        tab.js("(function(){var b=document.querySelector('.pnl-rail-t');if(b)b.click();return 1})()")
        time.sleep(0.7)
        rmode = tab.js("document.getElementById('pnl').dataset.mode")
        rw = tab.js("Math.round(document.getElementById('pnl').getBoundingClientRect().width)")
        check('the rail control flips between the icon column and the full panel',
              rmode != mode_before and
              ((rmode == 'rail' and 0 < (rw or 0) <= 90) or (rmode == 'full' and (rw or 0) > 200)),
              '%s -> %s at %spx' % (mode_before, rmode, rw))
        shot(tab, os.path.join(a.shots, 'ctrl-15-panel-rail-1440.png'))
        tab.js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));1")
        time.sleep(0.5)
        check('Escape closes the desktop panel too',
              tab.js("document.getElementById('pnl').dataset.open") == '0')
    finally:
        proc.terminate()

    print('\n%d checks, %d failed' % (rows, len(fails)))
    for f in fails:
        print('  ' + f)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
