#!/usr/bin/env python3
"""What the index costs on a cheap Android phone over a slow connection.

    python3 tools/perf_probe.py [--base URL]

Throttles the CPU to a quarter speed and the network to Slow 4G, loads the home
page, a category page, a site page and the news page, and reports the time until
the page has real rows on screen (not just a painted shell), plus the bytes moved
and the layout cost once rows are there.
"""
import argparse, json, subprocess, sys, time, urllib.request

try:
    import websocket
except ImportError:
    print('websocket-client is required')
    sys.exit(2)

PORT = 9341


class Tab:
    def __init__(self, port):
        for _ in range(80):
            try:
                data = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port))
                pages = [t for t in data if t.get('type') == 'page']
                if pages:
                    self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=60)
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


PROBE = r"""(function(){
  var t=performance.timing, n=performance.getEntriesByType('navigation')[0]||{};
  var res=performance.getEntriesByType('resource')||[];
  var bytes=res.reduce(function(a,r){return a+(r.transferSize||0)},0);
  var rows=document.querySelectorAll('#list .row, .ncard-a').length;
  var fcp=0;
  (performance.getEntriesByName('first-contentful-paint')||[]).forEach(function(e){fcp=e.startTime});
  return JSON.stringify({rows:rows, dcl:Math.round(n.domContentLoadedEventEnd||0), load:Math.round(n.loadEventEnd||0),
    fcp:Math.round(fcp), bytes:bytes, reqs:res.length,
    dom:document.getElementsByTagName('*').length});
})()"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    a = ap.parse_args()
    base = a.base if a.base.endswith('/') else a.base + '/'
    cb = '?cb=%d' % int(time.time())

    proc = subprocess.Popen(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                             '--remote-debugging-port=%d' % PORT,
                             '--user-data-dir=/tmp/cdp-perf-%d' % PORT, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        tab = Tab(PORT)
        tab.cmd('Page.enable')
        tab.cmd('Network.enable')
        tab.cmd('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True)
        tab.cmd('Emulation.setCPUThrottlingRate', rate=4)
        tab.cmd('Network.emulateNetworkConditions', offline=False, latency=150,
                downloadThroughput=int(1.6 * 1024 * 1024 / 8), uploadThroughput=int(750 * 1024 / 8),
                connectionType='cellular4g')
        tab.cmd('Network.setCacheDisabled', cacheDisabled=True)

        pages = [('home', ''), ('category', 'c/most-searched/'), ('news', 'news/'), ('saved', 'saved/')]
        for name, path in pages:
            tab.cmd('Page.navigate', url=base + path + cb)
            t0 = time.time()
            first = None
            data = {}
            last = {}
            while time.time() - t0 < 30:
                time.sleep(0.25)
                try:
                    d = json.loads(tab.js(PROBE) or '{}')
                except Exception:
                    continue
                if d:
                    last = d
                if d.get('rows') and first is None:
                    first = time.time() - t0
                if first and d.get('load'):
                    data = d
                    break
                data = d
            print('%-9s rows %-4s first rows %-5s FCP %-6s DCL %-6s load %-6s %6.0f KB %3d reqs %4d nodes'
                  % (name, data.get('rows'), ('%.1fs' % first) if first else 'none',
                     ('%dms' % data['fcp']) if data.get('fcp') else '-',
                     ('%dms' % data['dcl']) if data.get('dcl') else '-',
                     ('%dms' % data['load']) if data.get('load') else '-',
                     (data.get('bytes') or 0) / 1024.0, data.get('reqs') or 0, data.get('dom') or 0))
    finally:
        proc.terminate()


if __name__ == '__main__':
    main()
