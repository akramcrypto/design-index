#!/usr/bin/env python3
"""Deal with entries whose URL no longer lands on the product.

    python3 tools/prune_redirects.py [--apply] [--show N]

A row can rot in three ways: the domain expires and someone else takes it, the
product moves to a new domain, or the URL was never a site to begin with (an
image on a CDN, a file, an app listing). The link sweep recorded where every URL
actually ends up, so this reads that and decides per row:

  repoint  the destination still carries the product's own name, host or path,
           so the row keeps its entry and gets the new URL
  drop     the destination has nothing to do with the product (a construction
           company, a calculator blog, a casino), or the URL is a file rather
           than a site

Nothing is guessed from the final page's content; the test is whether any word
of the entry's name, its old host or its old path survives in the new URL.
"""
import argparse, json, os, re, sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = '/tmp/link_sweep.json'
ASSET = re.compile(r'\.(png|jpe?g|gif|webp|svg|pdf|zip|mp4|mov|mp3|ico)(\?|$)', re.I)
STOP = {'www', 'com', 'net', 'org', 'io', 'app', 'co', 'ai', 'so', 'dev', 'the', 'and',
        'for', 'with', 'your', 'free', 'online', 'get', 'www2', 'site', 'web'}


def host(u):
    h = (urlsplit(u).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def words(*parts):
    out = set()
    for p in parts:
        for w in re.split(r'[^a-z0-9]+', (p or '').lower()):
            if len(w) >= 3 and w not in STOP:
                out.add(w)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show', type=int, default=25)
    a = ap.parse_args()

    cache = json.load(open(CACHE))
    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))

    repoint, drop = [], []
    for s in data['sites']:
        r = cache.get(s['u'])
        if not r or not r.get('ok'):
            continue
        final = r.get('final') or s['u']
        if host(final) == host(s['u']):
            continue
        if ASSET.search(urlsplit(final).path) or 'amazonaws.com' in host(final):
            drop.append((s, final, 'the URL is a file, not a site'))
            continue
        mine = words(s['n'], s['u'].replace('https://', '').replace('http://', ''), urlsplit(s['u']).path)
        theirs = words(final.replace('https://', '').replace('http://', ''))
        if mine & theirs:
            repoint.append((s, final))
        else:
            drop.append((s, final, 'the destination is unrelated'))

    print('%d entries leave their host: %d repoint, %d drop' % (len(repoint) + len(drop), len(repoint), len(drop)))
    for s, f, why in drop[:a.show]:
        print('  drop  %-32s %-38s -> %-46s %s' % (s['n'][:32], s['u'][:38], f[:46], why))
    for s, f in repoint[:a.show]:
        print('  move  %-32s %-38s -> %s' % (s['n'][:32], s['u'][:38], f[:52]))

    if not a.apply:
        print('dry run; pass --apply to write')
        return 0

    gone = {s['u'] for s, _, _ in drop}
    newurl = {s['u']: f for s, f in repoint}
    kept = []
    for s in data['sites']:
        if s['u'] in gone:
            continue
        if s['u'] in newurl:
            s = dict(s)
            s['u'] = newurl[s['u']].rstrip('/') if newurl[s['u']].rstrip('/') else s['u']
        kept.append(s)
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
    print('wrote %s: %d sites (%d dropped, %d repointed)' % (out, len(kept), len(drop), len(repoint)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
