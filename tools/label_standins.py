#!/usr/bin/env python3
"""Finish the stand-in pass: drop the ones that duplicate a real entry, label
the rest so the reader knows what they are looking at.

    python3 tools/label_standins.py [--apply]

A GitHub repository whose own homepage is already in the index is the same
product listed twice, so the repository row goes. Everything else that is not a
site of its own (a repository, a Product Hunt post, a store listing, a Figma
community file) keeps its place and says so in the name.
"""
import argparse, json, os, sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = '/tmp/gh_home.json'

SUFFIX = [
    ('github.com', ' (GitHub repo)'),
    ('gist.github.com', ' (gist)'),
    ('producthunt.com', ' (Product Hunt)'),
    ('apps.apple.com', ' (iOS app)'),
    ('play.google.com', ' (Android app)'),
    ('chromewebstore.google.com', ' (Chrome extension)'),
    ('chrome.google.com', ' (Chrome extension)'),
    ('figma.com', ' (Figma file)'),
    ('x.com', ' (X profile)'),
    ('twitter.com', ' (X profile)'),
    ('notion.so', ' (Notion page)'),
]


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
    return '%s%s' % (h, (s.path or '').rstrip('/'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']
    cache = json.load(open(CACHE))

    urls = {norm(s['u']) for s in sites}
    hosts = {host(s['u']) for s in sites}

    drop, label, counts = [], [], {}
    for s in sites:
        h = host(s['u'])
        suffix = next((x[1] for x in SUFFIX if h == x[0] or (x[0] == 'figma.com' and h == 'figma.com' and '/community' in s['u'])), None)
        if not suffix:
            continue
        if h == 'github.com' and urlsplit(s['u']).path.count('/') >= 2:
            p = urlsplit(s['u']).path.strip('/').split('/')
            info = cache.get('%s/%s' % (p[0], p[1])) or {}
            home = norm(info.get('home') or '')
            if home and home in urls:
                drop.append(s)
                counts['github -> duplicate of an existing entry'] = counts.get('github -> duplicate of an existing entry', 0) + 1
                continue
        if s['n'].endswith(suffix):
            continue
        label.append((s, suffix))
        counts['labelled ' + suffix.strip()] = counts.get('labelled ' + suffix.strip(), 0) + 1

    print('drop %d, label %d' % (len(drop), len(label)))
    for k, v in sorted(counts.items()):
        print('  %-46s %d' % (k, v))
    if not a.apply:
        print('dry run; pass --apply to write')
        return 0

    gone = {id(s) for s in drop}
    for s, suffix in label:
        s['n'] = s['n'] + suffix
    kept = [s for s in sites if id(s) not in gone]
    data['sites'] = kept

    cats = data['categories']
    for c in cats:
        c['n'] = 0
    for s in kept:
        for k in s.get('c') or []:
            cats[k]['n'] += 1

    out = 'sites-%d.json' % len(kept)
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s: %d sites (was %d)' % (out, len(kept), len(sites)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
