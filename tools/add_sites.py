#!/usr/bin/env python3
"""Add a batch of candidate sites to the data file, but only the ones that
resolve.

    python3 tools/add_sites.py /tmp/batch1.json [--dry]

A batch is a JSON array of {"n": name, "u": url, "d": description,
"c": ["category-id", ...]}.

Every candidate is checked against the live site before it is kept: the URL is
requested the way a browser would, redirects are followed, and anything that
does not end on a 2xx is dropped and listed. Candidates are also dropped when
the host or the name is already in the index, so one product cannot enter twice
under two domains.

On success the data file is rewritten as sites-<count>.json and data-current.txt
points at it, which is what the builder reads.
"""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urlunsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
TRACK = re.compile(r'^(utm_|fbclid|gclid|ref|ref_src|mc_cid|mc_eid)')


def data_path():
    p = os.path.join(ROOT, 'data-current.txt')
    name = open(p).read().strip() if os.path.exists(p) else 'sites.json'
    return os.path.join(ROOT, name), name


def norm_host(u):
    h = (urlsplit(u).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def norm_url(u):
    u = (u or '').strip()
    if not u:
        return ''
    if not re.match(r'^https?://', u, re.I):
        u = 'https://' + u.lstrip('/')
    s = urlsplit(u)
    q = '&'.join(p for p in s.query.split('&') if p and not TRACK.match(p))
    path = s.path.rstrip('/')
    return urlunsplit(('https', norm_host(u), path, q, ''))


def name_key(n):
    return re.sub(r'[^a-z0-9]', '', (n or '').lower())


def check(url):
    """Return (ok, final_url, status). A browser-like GET, following redirects."""
    args = ['curl', '-sSL', '--max-time', '25', '--compressed',
            '-A', UA, '-H', 'Accept: text/html,application/xhtml+xml',
            '-H', 'Accept-Language: en-US,en;q=0.9',
            '-o', '/dev/null', '-w', '%{http_code} %{url_effective}', url]
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=40).stdout.strip()
    except subprocess.TimeoutExpired:
        return False, url, 'timeout'
    parts = out.split(' ', 1)
    code = parts[0] if parts else '000'
    final = parts[1] if len(parts) > 1 else url
    return code.startswith('2'), final, code


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args()

    path, name = data_path()
    data = json.load(open(path, encoding='utf-8'))
    cats = data['categories']
    sites = data['sites']
    idx = {c['id']: i for i, c in enumerate(cats)}

    seen_host, seen_name = {}, {}
    for s in sites:
        seen_host.setdefault(norm_host(s['u']), s)
        seen_name.setdefault(name_key(s['n']), s)

    batch = json.load(open(a.batch, encoding='utf-8'))
    before = {c['id']: 0 for c in cats}
    for s in sites:
        for k in s.get('c') or []:
            before[cats[k]['id']] += 1

    cands, dropped, seen_this = [], [], set()
    for b in batch:
        n, u, d = (b.get('n') or '').strip(), norm_url(b.get('u')), (b.get('d') or '').strip()
        ids = b.get('c') or []
        if not n or not u or not d or not ids:
            dropped.append({'u': u or b.get('u'), 'why': 'incomplete'})
            continue
        bad = [i for i in ids if i not in idx]
        if bad:
            dropped.append({'u': u, 'why': 'unknown category %s' % ','.join(bad)})
            continue
        h = norm_host(u)
        if h in seen_host:
            dropped.append({'u': u, 'why': 'already in the index as %s' % seen_host[h]['u']})
            continue
        if name_key(n) in seen_name:
            dropped.append({'u': u, 'why': 'name already in the index'})
            continue
        if h in seen_this:
            dropped.append({'u': u, 'why': 'twice in this batch'})
            continue
        seen_this.add(h)
        cands.append({'n': n, 'u': u, 'd': d, 'c': ids})

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(lambda c: (c, check(c['u'])), cands))

    accepted = []
    for c, (ok, final, code) in results:
        if not ok:
            dropped.append({'u': c['u'], 'why': 'HTTP %s' % code})
            continue
        fh = norm_host(final)
        if fh and fh != norm_host(c['u']):
            if fh in seen_host:
                dropped.append({'u': c['u'], 'why': 'redirects to an existing entry %s' % seen_host[fh]['u']})
                continue
            c['u'] = norm_url(final)
            c['redirect'] = final
        c['c'] = [idx[i] for i in c['c']]
        accepted.append(c)

    print(json.dumps({'tested': len(cands), 'accepted': len(accepted), 'dropped': len(dropped)},
                     indent=1))
    for d in dropped:
        print('  dropped %-55s %s' % (d['u'][:55], d['why']))
    for c in accepted:
        print('  ok      %-55s %s' % (c['u'][:55], c['n']))
    if a.dry:
        return 0

    for c in accepted:
        entry = {'n': c['n'], 'u': c['u'], 'd': c['d'], 'c': c['c'], 'a': '2026-12-24'}
        sites.append(entry)

    after = {c['id']: 0 for c in cats}
    for s in sites:
        for k in s.get('c') or []:
            after[cats[k]['id']] += 1
    for c in cats:
        c['n'] = after[c['id']]

    data['sites'] = sites
    new_name = 'sites-%d.json' % len(sites)
    out = os.path.join(ROOT, new_name)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(new_name + '\n')
    if os.path.abspath(out) != os.path.abspath(path):
        os.remove(path)

    print('\ndata %s -> %s, %d sites' % (name, new_name, len(sites)))
    for c in sorted(cats, key=lambda c: before[c['id']]):
        if after[c['id']] != before[c['id']]:
            print('  %-24s %5d -> %5d' % (c['id'], before[c['id']], after[c['id']]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
