#!/usr/bin/env python3
"""Check whether URLs really resolve, the way a person would see them.

    python3 tools/check_urls.py urls.txt          # one URL per line
    python3 tools/check_urls.py urls.txt --json

Two passes. First a plain HTTP request with browser headers, which settles most
sites in milliseconds. Anything that does not come back 2xx goes through headless
Chrome, because a lot of good sites answer 403 or 429 to a script (Getty, Adobe
Stock, Skillshare, Gamma) and load perfectly in a browser.

A URL counts as alive when the HTTP pass is 2xx, or when Chrome renders a page
with a title and a body. A domain that has lapsed into a parking page is caught
by the title check and reported, not silently kept.
"""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
PARKED = re.compile(r'(domain (is )?for sale|buy this domain|parked|coming soon|'
                    r'expired|hugedomains|sedo\.com|afternic|page not found|'
                    r'\b404\b|not found|access denied|site not found)', re.I)
CHALLENGE = re.compile(r'(just a moment|attention required|checking your browser|'
                       r'verifying you are human|ddos protection)', re.I)


def http_pass(url):
    args = ['curl', '-sSL', '--max-time', '20', '--compressed', '-A', UA,
            '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            '-H', 'Accept-Language: en-US,en;q=0.9',
            '-H', 'Sec-Fetch-Mode: navigate', '-H', 'Sec-Fetch-Site: none',
            '-o', '/dev/null', '-w', '%{http_code} %{url_effective}', url]
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=35).stdout.strip()
    except subprocess.TimeoutExpired:
        return 'timeout', url
    code, _, final = out.partition(' ')
    return code, final or url


def chrome_pass(url):
    args = ['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
            '--virtual-time-budget=9000', '--timeout=20000', '--dump-dom', url]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        return False, url, ''
    dom = r.stdout or ''
    t = re.search(r'<title[^>]*>(.*?)</title>', dom, re.S | re.I)
    title = re.sub(r'\s+', ' ', t.group(1)).strip() if t else ''
    if CHALLENGE.search(title):
        # the site's own edge answered with a bot challenge: the domain is live
        return 'challenge', url, title[:90]
    alive = len(dom) > 600 and bool(title) and not PARKED.search(title)
    return ('ok' if alive else 'no'), url, title[:90]


def check(url):
    code, final = http_pass(url)
    if code.startswith('2'):
        return {'u': url, 'ok': True, 'how': 'http', 'code': code, 'final': final}
    state, final2, title = chrome_pass(url)
    # a challenge page only proves the domain is live when the server answered
    ok = state == 'ok' or (state == 'challenge' and code not in ('000', 'timeout'))
    return {'u': url, 'ok': ok, 'how': 'chrome' if state != 'challenge' else 'challenge',
            'code': code, 'final': final2, 'title': title}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('list')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--workers', type=int, default=6)
    a = ap.parse_args()
    urls = [l.strip() for l in open(a.list) if l.strip() and not l.startswith('#')]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(check, urls))
    ok = [r for r in rows if r['ok']]
    if a.json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print('%-5s %-7s %-8s %-52s %s' % ('ok' if r['ok'] else 'DEAD', r['how'],
                                               r['code'], r['u'][:52], r.get('title', '')))
        print('\n%d checked, %d alive, %d dead' % (len(rows), len(ok), len(rows) - len(ok)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
