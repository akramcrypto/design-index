#!/usr/bin/env python3
"""Resolve Product Hunt post rows to the product's own site.

    python3 tools/resolve_ph.py [--apply] [--limit N]

A Product Hunt post is a stand-in: the page itself is a JavaScript shell, so the
post is loaded in headless Chrome and the outbound link the page offers is read
from the rendered DOM. A resolved link only replaces the row when it answers and
is not already in the index; otherwise the row keeps its "(Product Hunt)" label.
"""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urlunsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upgrade_entries import fast_check

MAP = '/tmp/ph_map.json'


def host(u):
    h = (urlsplit(u).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def norm(u):
    u = (u or '').strip()
    if not u.lower().startswith(('http://', 'https://')):
        return ''
    try:
        s = urlsplit(u)
        h = (s.hostname or '').lower()
    except ValueError:
        return ''
    h = h[4:] if h.startswith('www.') else h
    if not h:
        return ''
    return urlunsplit(('https', h, (s.path or '').rstrip('/'), '', ''))


def outbound(url):
    r = subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                        '--virtual-time-budget=9000', '--timeout=20000', '--dump-dom', url],
                       capture_output=True, text=True, timeout=60)
    dom = r.stdout or ''
    links = re.findall(r'href="(https?://[^"]+)"', dom)
    for l in links:
        h = host(l)
        if h and 'producthunt.com' not in h and not h.startswith('ph-files') and h not in (
                'fonts.googleapis.com', 'cdn.producthunt.com', 'www.googletagmanager.com'):
            return norm(l)
    return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=6)
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']
    rows = [s for s in sites if host(s['u']) == 'producthunt.com']
    if a.limit:
        rows = rows[:a.limit]
    print('%d product hunt rows' % len(rows))

    try:
        cache = json.load(open(MAP))
    except Exception:
        cache = {}

    todo = [s['u'] for s in rows if s['u'] not in cache]
    if todo:
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            for u, res in zip(todo, ex.map(outbound, todo)):
                cache[u] = res
        json.dump(cache, open(MAP, 'w'), indent=1)
    print('%d resolved so far' % sum(1 for v in cache.values() if v))

    urls = {norm(s['u']) for s in sites}
    hosts = {host(s['u']) for s in sites}
    swaps, dead, dup, none = [], [], [], []
    for s in rows:
        target = cache.get(s['u'], '')
        if not target:
            none.append(s)
            continue
        res = fast_check(target)
        if not res['ok']:
            dead.append((s, target, res.get('code')))
            continue
        final = norm(res.get('final') or target)
        if host(final) in hosts or final in urls:
            dup.append((s, final))
            continue
        hosts.add(host(final))
        urls.add(final)
        swaps.append((s, final))

    print('%d swaps, %d dead targets, %d already in the index, %d with no link found'
          % (len(swaps), len(dead), len(dup), len(none)))
    for s, t in swaps[:10]:
        print('  swap %-46s -> %s' % (s['u'][:46], t[:60]))
    for s, t, c in dead[:6]:
        print('  dead %-46s -> %-40s %s' % (s['u'][:46], t[:40], c))

    if not a.apply or not swaps:
        print('dry run; pass --apply to write')
        return 0

    for s, final in swaps:
        s['u'] = final
        s['n'] = re.sub(r'\s*\(Product Hunt\)$', '', s['n'])
    out = 'sites-%d.json' % len(sites)
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s with %d swaps' % (out, len(swaps)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
