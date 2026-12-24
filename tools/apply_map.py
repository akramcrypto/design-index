#!/usr/bin/env python3
"""Apply a hand-written category map to entries sitting in "Other".

    python3 tools/apply_map.py /tmp/map1.txt [--apply]

The map is one line per entry:  Name|cat-id[,cat-id]

Names are matched case-insensitively against entries that currently sit only in
Other. A name that matches nothing is reported rather than silently ignored, so
a typo in the map does not look like a successful run.
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mapfile')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    cats = data['categories']
    idx = {c['id']: i for i, c in enumerate(cats)}
    other = idx['other']

    wanted = {}
    for line in open(a.mapfile, encoding='utf-8'):
        line = line.strip()
        if not line or '|' not in line:
            continue
        n, cs = line.split('|', 1)
        ids = [c.strip() for c in cs.split(',') if c.strip()]
        bad = [c for c in ids if c not in idx]
        if bad:
            print('unknown category %s for %s' % (bad, n))
            continue
        wanted[n.strip().lower()] = ids

    rows = [s for s in data['sites'] if s.get('c') == [other]]
    moved, seen = 0, set()
    for s in rows:
        import re as _re
        key = _re.sub(r'\s*\([^)]*\)\s*$', '', (s.get('n') or '').strip()).lower()
        ids = wanted.get(key)
        if not ids:
            continue
        s['c'] = sorted({idx[c] for c in ids})
        moved += 1
        seen.add(key)
    missing = [k for k in wanted if k not in seen]
    print('%d entries moved, %d map lines matched nothing' % (moved, len(missing)))
    for k in missing[:20]:
        print('  no match: %s' % k)

    if not a.apply:
        print('dry run; pass --apply to write')
        return 0

    for c in cats:
        c['n'] = 0
    for s in data['sites']:
        for k in s.get('c') or []:
            cats[k]['n'] += 1
    print('other now %d' % cats[other]['n'])

    out = 'sites-%d.json' % len(data['sites'])
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
