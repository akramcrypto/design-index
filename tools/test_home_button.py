#!/usr/bin/env python3
"""Click the header's home control on every page type, at every width, the way a
person does: a real mouse press at the centre of the button.

    python3 tools/test_home_button.py [--base URL]

A page that opens the wrong place when you press "home" is the kind of thing that
reads as broken, so this drives the deployed site rather than reading markup.
"""
import argparse, json, subprocess, sys, time, urllib.request

try:
    import websocket
except ImportError:
    print('websocket-client is required')
    sys.exit(2)

PORT = 9371
WIDTHS = [360, 390, 1440]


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

    def click(self, x, y):
        self.cmd('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=1)
        self.cmd('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', clickCount=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    a = ap.parse_args()
    base = a.base if a.base.endswith('/') else a.base + '/'

    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-homebtn-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails = 0
    rows = 0
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        for width in WIDTHS:
            tab.cmd('Emulation.setDeviceMetricsOverride', width=width, height=900,
                    deviceScaleFactor=1, mobile=width < 700)
            tab.cmd('Page.navigate', url=base + '?cb=%d' % time.time())
            time.sleep(2.2)
            # a real site page, taken from the sitemap so the URL is absolute
            try:
                sm = urllib.request.urlopen(base + 'sitemap.xml', timeout=25).read().decode('utf-8', 'replace')
                import re as _re
                cands = [u for u in _re.findall(r'<loc>([^<]+)</loc>', sm) if '/s/' in u]
                site = cands[0] if cands else None
            except Exception:
                site = None
            paths = [('home', ''), ('category', 'c/most-searched/'), ('news', 'news/'),
                     ('saved', 'saved/'), ('404', '404.html')]
            if site:
                paths.append(('site', site.replace(base, '')))
            for name, path in paths:
                tab.cmd('Page.navigate', url=base + path + ('&' if '?' in path else '?') + 'cb=%d' % time.time())
                time.sleep(1.8)
                box = tab.js("""(function(){var a=document.querySelector('.ctl .home-btn:not(.news-btn):not(.saved-btn)');
                    if(!a) return 'none'; var b=a.getBoundingClientRect();
                    if(b.width<4||b.height<4) return 'invisible';
                    return JSON.stringify({href:a.getAttribute('href'), x:Math.round(b.x+b.width/2), y:Math.round(b.y+b.height/2)})})()""")
                rows += 1
                if not box or not box.startswith('{'):
                    fails += 1
                    print('FAIL %-4d %-9s no home control (%s)' % (width, name, box))
                    continue
                b = json.loads(box)
                tab.click(b['x'], b['y'])
                time.sleep(1.8)
                after = tab.js('location.pathname + location.hash')
                home = after.rstrip('/') == base.rstrip('/').replace('https://akramcrypto.github.io', '') or after in ('/', '')
                ok = after.startswith(base.replace('https://akramcrypto.github.io', '')) and home
                if not ok:
                    fails += 1
                print('%-4s %-4d %-9s href=%-10s -> %s' % ('ok' if ok else 'FAIL', width, name, b['href'], after))
    finally:
        proc.terminate()
    print('\n%d presses, %d did not land on the home page' % (rows, fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
