#!/usr/bin/env python3
"""Layout checks on the deployed site: the header and the pricing bar at every
width the site is used at, on every page type.

Needs Chrome and the websocket-client package (both are on the build machine, not
in the page). Run it after a deploy:

    python3 tools/test_layout.py
    python3 tools/test_layout.py --base http://localhost:8000/ --shots /tmp/shots

Each row is one page at one width: the search field's width, whether anything in
the header or the filter bar is cut off, and whether the page scrolls sideways.
"""
import argparse, json, os, subprocess, sys, time, urllib.request

try:
    import websocket
except ImportError:
    print('websocket-client is required: pip install websocket-client')
    sys.exit(2)

WIDTHS = [320, 360, 390, 430, 600, 720, 768, 1024, 1440]
MIN_SEARCH = 200     # a search field narrower than this is not usable
PORT = 9337

MEASURE = r"""
(() => {
  const vw = window.innerWidth;
  const box = (el) => { const b = el.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width)}; };
  const cut = (el, b) => b.r > vw + 0.5 || b.l < -0.5 ||
        (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflowX !== 'visible');
  const ctl = {
    home: !!document.querySelector('.ctl .home-btn:not(.news-btn):not(.saved-btn)'),
    saved: !!document.querySelector('.ctl .saved-btn'),
    news: !!document.querySelector('.ctl .news-btn'),
    lang: !!document.querySelector('#lang'),
    search: !!document.querySelector('#q')
  };
  const bg = getComputedStyle(document.body, '::before');
  const bgInfo = { position: bg.position, attachment: bg.backgroundAttachment,
                   image: (bg.backgroundImage || '').indexOf('bg-') > -1 };
  const q = document.querySelector('#q');
  const out = { vw: vw, scrollW: document.documentElement.scrollWidth, q: q ? box(q) : null, ctl: ctl, bg: bgInfo,
                headerH: 0, header: [], pbar: [], problems: [] };
  const top = document.querySelector('.top');
  if (top) {
    out.headerH = Math.round(top.getBoundingClientRect().height);
    top.querySelectorAll('a, button, input, .find').forEach((el) => {
      const b = box(el);
      if (cut(el, b)) out.problems.push('header ' + el.tagName.toLowerCase() + '.' + el.className + ' at ' + b.r);
    });
  }
  const seg = document.querySelector('.pbar .pseg');
  /* On a phone the chips sit on one line that scrolls under the thumb, so a chip
     past the edge is reachable rather than cut off. What still has to hold: the
     strip itself fits the screen, it really does scroll, and the page never
     scrolls sideways. */
  const stripScrolls = !!seg && seg.scrollWidth > seg.clientWidth + 1;
  out.strip = seg ? { scrolls: stripScrolls, w: box(seg).w, sw: seg.scrollWidth, cw: seg.clientWidth } : null;
  document.querySelectorAll('.pbar .seg-b').forEach((el) => {
    const b = box(el);
    out.pbar.push({ t: el.textContent.trim().slice(0, 20), r: b.r });
    if (!stripScrolls && cut(el, b)) out.problems.push('filter ' + el.textContent.trim() + ' at ' + b.r);
    if (stripScrolls && b.w > vw + 0.5) out.problems.push('filter chip wider than the screen: ' + el.textContent.trim());
  });
  if (seg) {
    const b = box(seg);
    if (b.r > vw + 0.5 || b.l < -0.5) out.problems.push('filter bar runs off at ' + b.r);
    if (b.w < 80) out.problems.push('filter strip collapsed to ' + b.w + 'px');
  }
  if (out.scrollW > vw + 1) out.problems.push('page scrolls sideways: ' + out.scrollW);
  return JSON.stringify(out);
})()
"""


class Tab:
    def __init__(self, port):
        for _ in range(60):
            try:
                data = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port))
                pages = [t for t in data if t.get('type') == 'page']
                if pages:
                    self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=30)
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

    def evaluate(self, expr):
        res = self.cmd('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)
        return res.get('result', {}).get('result', {}).get('value')


def first_site_path(base):
    sm = urllib.request.urlopen(base + 'sitemap.xml').read().decode('utf-8', 'replace')
    import re
    m = re.search(r'<loc>[^<]*?(s/[a-z0-9-]+/)</loc>', sm)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    ap.add_argument('--shots', default='')
    args = ap.parse_args()
    base = args.base if args.base.endswith('/') else args.base + '/'

    site = first_site_path(base)
    pages = [('home', ''), ('category', 'c/most-searched/'), ('site', site or ''),
             ('saved', 'saved/'), ('news', 'news/'), ('404', '404.html')]
    pages = [(n, p) for n, p in pages if p or n == 'home']

    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-layout-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails = 0
    rows = 0
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        for width in WIDTHS:
            tab.cmd('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=False)
            for name, path in pages:
                url = base + path + ('&' if '?' in path else '?') + 'cb=%d' % time.time()
                tab.cmd('Page.navigate', url=url)
                time.sleep(1.4)
                data = json.loads(tab.evaluate(MEASURE))
                problems = list(data['problems'])
                bgd = data['bg']
                if bgd['position'] != 'fixed':
                    problems.append('background is not a fixed layer (%s)' % bgd['position'])
                if bgd['attachment'] == 'fixed':
                    problems.append('background-attachment:fixed is back')
                if not bgd['image']:
                    problems.append('no background image')
                missing = [k for k, v in data['ctl'].items() if not v]
                if missing:
                    problems.append('header is missing ' + ', '.join(missing))
                qw = data['q']['w'] if data['q'] else 0
                if qw < MIN_SEARCH:
                    problems.append('search field only %dpx' % qw)
                if data['headerH'] > 150:
                    problems.append('header %dpx tall' % data['headerH'])
                rows += 1
                ok = not problems
                if not ok:
                    fails += 1
                print('%-4s %-9s %4dpx  search %3dpx  header %3dpx  %s' % (
                    'ok' if ok else 'FAIL', name, width, qw, data['headerH'],
                    '' if ok else '; '.join(problems[:3])))
                if args.shots and width in (320, 360, 390, 430):
                    shot = os.path.join(args.shots, '%s-%d.png' % (name, width))
                    tab.cmd('Emulation.setDeviceMetricsOverride', width=width, height=820,
                            deviceScaleFactor=2, mobile=False)
                    time.sleep(0.4)
                    png = tab.cmd('Page.captureScreenshot', format='png').get('result', {}).get('data')
                    if png:
                        import base64
                        open(shot, 'wb').write(base64.b64decode(png))
                    tab.cmd('Emulation.setDeviceMetricsOverride', width=width, height=900,
                            deviceScaleFactor=1, mobile=False)
                    time.sleep(0.2)
    finally:
        proc.terminate()

    # the search field has to survive the index boot: typing before the data is
    # ready used to be wiped by the routing pass that runs when it lands
    tab = None
    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-layout-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        tab.cmd('Emulation.setDeviceMetricsOverride', width=1440, height=900, deviceScaleFactor=1, mobile=False)
        tab.cmd('Page.navigate', url=base + '?cb=%d' % time.time())
        time.sleep(0.3)
        tab.evaluate("document.getElementById('q').focus(); 1")
        tab.cmd('Input.insertText', text='gradient')
        time.sleep(3.4)
        typed = tab.evaluate("document.getElementById('q').value")
        found = tab.evaluate("document.querySelectorAll('#list .row').length")
        rows += 1
        if typed != 'gradient' or not found:
            fails += 1
            print('FAIL typed search after the index boot  field %r, %s rows' % (typed, found))
        else:
            print('ok   typed search after the index boot  field %r, %d rows' % (typed, found))

        # the saved list's star and details have to be styled like the row ones,
        # not fall back to the browser's default button
        tab.cmd('Page.navigate', url=base + '?cb=%d' % time.time())
        time.sleep(1.4)
        tab.evaluate("localStorage.setItem('idx-saved', JSON.stringify([{u:'https://alistapart.com/',n:'A List Apart',d:'',c:'',s:''}])); 1")
        tab.cmd('Page.navigate', url=base + 'saved/?cb=%d' % time.time())
        time.sleep(1.8)
        ctl = tab.evaluate("(function(){var b=document.querySelector('.sv-x .row-fav');if(!b)return null;"
                           "var r=b.getBoundingClientRect();var s=getComputedStyle(b);var g=b.querySelector('svg');"
                           "return JSON.stringify({w:Math.round(r.width),bg:s.backgroundColor,"
                           "svg:g?Math.round(g.getBoundingClientRect().width):0})})()")
        rows += 1
        good = False
        if ctl:
            c = json.loads(ctl)
            good = c['w'] >= 28 and c['svg'] >= 12 and c['bg'] in ('rgba(0, 0, 0, 0)', 'transparent')
        if good:
            print('ok   saved page controls are styled  %s' % ctl)
        else:
            fails += 1
            print('FAIL saved page controls are unstyled  %s' % ctl)
    finally:
        proc.terminate()

    print('\n%d page-width combinations checked, %d failed' % (rows, fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
