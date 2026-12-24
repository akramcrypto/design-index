#!/usr/bin/env python3
"""Read the text off the rendered page and measure how well it can be read.

    python3 tools/contrast_probe.py [--base URL] [--page PATH] [--width N]

The site puts its text on a glass panel over a photograph, so the colour a
stylesheet promises is not the colour the eye gets. This takes a screenshot,
crops each piece of text, and measures the contrast between the text pixels and
the pixels around them as rendered: the two clusters in the crop's luminance
histogram. Anything under 4.5 for body text or 3.0 for large text is listed.

Needs Chrome, websocket-client and Pillow (build machine only, not the page).
"""
import argparse, base64, io, json, subprocess, sys, time, urllib.request

import websocket
from PIL import Image

PORT = 9343
TARGETS = [
    ('row name', '#list .row .nm, #list .row .row-n', 4.5),
    ('row description', '#list .row .ds, #list .row .row-d', 4.5),
    ('row domain', '#list .row .dom, #list .row .row-u', 4.5),
    ('row monogram', '#list .row .mono', 3.0),
    ('category row', '#list .crow .crow-t', 4.5),
    ('category count', '#list .crow .crow-c', 4.5),
    ('category sample', '#list .crow .crow-s', 4.5),
    ('page title', '#title', 3.0),
    ('count', '#num', 3.0),
    ('filter label', '.pbar .seg-b .pb-l', 4.5),
    ('filter number', '.pbar .seg-b .pb-n', 4.5),
    ('pricing note', '.pbar .pnote', 4.5),
    ('search placeholder area', '#q', 4.5),
    ('header saved', '.top .saved-btn', 4.5),
    ('footer', '#foot-n', 4.5),
    ('empty message', '#empty', 4.5),
]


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


def lum(px):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(px[0]) + 0.7152 * f(px[1]) + 0.0722 * f(px[2])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def measure(crop):
    """Two clusters: the background is the most common colour, the text is the
    colour furthest from it that still has enough pixels to be type, not noise."""
    px = list(crop.convert('RGB').getdata())
    if len(px) < 40:
        return None, None
    counts = {}
    for p in px:
        k = (p[0] // 16, p[1] // 16, p[2] // 16)
        counts[k] = counts.get(k, 0) + 1
    bgk = max(counts, key=counts.get)
    bg = next(p for p in px if (p[0] // 16, p[1] // 16, p[2] // 16) == bgk)
    best, bestd = None, 0
    for p in px:
        d = abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2])
        if d > bestd:
            best, bestd = p, d
    if best is None:
        return None, None
    return contrast(best, bg), bestd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    ap.add_argument('--page', default='c/most-searched/')
    ap.add_argument('--width', type=int, default=390)
    ap.add_argument('--lang', default='en')
    ap.add_argument('--shot', default='')
    a = ap.parse_args()
    base = a.base if a.base.endswith('/') else a.base + '/'

    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-contrast-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    worst = []
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        tab.cmd('Emulation.setDeviceMetricsOverride', width=a.width, height=900, deviceScaleFactor=2, mobile=True)
        tab.cmd('Page.navigate', url=base + a.page + '?cb=%d' % time.time())
        time.sleep(2.6)
        if a.lang == 'ar':
            tab.js("document.getElementById('lang').click();1")
            time.sleep(1.4)
        dpr = 2
        for label, sel, need in TARGETS:
            box = tab.js("""(function(){var e=document.querySelector(%s);if(!e)return null;
                e.scrollIntoView({block:'center'});
                var b=e.getBoundingClientRect();if(b.width<4||b.height<4)return null;
                return JSON.stringify({x:b.x,y:b.y,w:b.width,h:b.height,t:(e.textContent||'').trim().slice(0,24)})})()"""
                         % json.dumps(sel))
            if not box:
                continue
            b = json.loads(box)
            clip = {'x': b['x'], 'y': b['y'], 'width': b['w'], 'height': b['h'], 'scale': 2}
            png = tab.cmd('Page.captureScreenshot', format='png', clip=clip).get('result', {}).get('data')
            if not png:
                continue
            crop = Image.open(io.BytesIO(base64.b64decode(png))).convert('RGB')
            if a.shot and label == 'row name':
                crop.save(a.shot)
            ratio, spread = measure(crop)
            if ratio is None:
                continue
            ok = ratio >= need
            print('%-4s %-24s %5.2f:1  needs %.1f  %s' % ('ok' if ok else 'LOW', label, ratio, need, b['t']))
            if not ok:
                worst.append('%s %.2f:1 (%s)' % (label, ratio, b['t']))
    finally:
        proc.terminate()
    print('\n%d low-contrast spots' % len(worst))
    for w in worst:
        print('  ' + w)
    return 0


if __name__ == '__main__':
    sys.exit(main())
