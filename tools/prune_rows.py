#!/usr/bin/env python3
"""Remove rows that are not sites at all: an image used as a URL, a malformed
marketplace link, an exact duplicate URL, and anything a re-check finds dead.

    python3 tools/prune_rows.py [--apply]

Prints every row it removes, with the reason, so the removal can be reported
line by line rather than as a count.
"""
import argparse, json, os, re, sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_urls import check

IMG = re.compile(r'\.(png|jpe?g|gif|svg|webp|ico|bmp)$', re.I)
RECHECK = ['https://icons.mono.company', 'https://supergameasset.com']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']

    drop = {}
    for s in sites:
        p = urlsplit(s['u']).path or ''
        if IMG.search(p):
            drop[id(s)] = 'image used as a URL'
    for s in sites:
        u = s['u']
        if 'marketplace.visualstudio.com' in u and 'itemName' not in u:
            drop[id(s)] = 'malformed marketplace link'
    seen = set()
    for s in sites:
        if s['u'] in seen and id(s) not in drop:
            drop[id(s)] = 'exact duplicate URL'
        seen.add(s['u'])
    for u in RECHECK:
        hit = [s for s in sites if s['u'].rstrip('/') == u.rstrip('/')]
        for s in hit:
            res = check(u)
            if not res['ok']:
                drop[id(s)] = 're-check: HTTP %s' % res.get('code')
            else:
                print('kept %-40s still answers %s' % (u, res.get('code')))

    for s in sites:
        if id(s) in drop:
            print('drop %-46s %-34s %s' % (s['n'][:46], s['u'][:34], drop[id(s)]))
    print('%d rows to remove of %d' % (len(drop), len(sites)))

    if not a.apply:
        print('dry run; pass --apply to write')
        return 0

    kept = [s for s in sites if id(s) not in drop]
    data['sites'] = kept
    for c in data['categories']:
        c['n'] = 0
    for s in kept:
        for k in s.get('c') or []:
            data['categories'][k]['n'] += 1

    out = 'sites-%d.json' % len(kept)
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s: %d sites' % (out, len(kept)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
