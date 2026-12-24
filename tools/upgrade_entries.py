#!/usr/bin/env python3
"""Replace stand-in entries with the product's own site where one exists.

    python3 tools/upgrade_entries.py --kind github [--apply]

A GitHub repository listed instead of the product it belongs to is a stand-in:
the repository knows its own homepage, so we ask the API for it, check that the
homepage resolves, and swap the URL. Entries with no homepage stay where they
are; the label is what tells the reader what they are looking at.

Runs dry unless --apply is passed, and rewrites the data file the way
add_sites.py does, so the builder picks it up.
"""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urlunsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_urls import check

UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
URL_CACHE = '/tmp/url_check.json'
_UC = None
_ULOCK = __import__('threading').Lock()


def uc_load():
    global _UC
    if _UC is None:
        try:
            _UC = json.load(open(URL_CACHE))
        except Exception:
            _UC = {}
    return _UC


def fast_check(u):
    c = uc_load()
    if u in c:
        return c[u]
    r = subprocess.run(['curl', '-sSL', '-o', '/dev/null', '--max-time', '12',
                        '--compressed', '-A', UA, '-w', '%{http_code} %{url_effective}', u],
                       capture_output=True, text=True)
    code, _, final = (r.stdout or '').strip().partition(' ')
    res = {'ok': code.startswith('2'), 'code': code, 'final': final or u}
    if not res['ok'] and code in ('403', '429', '000'):
        full = check(u)
        res = {'ok': full['ok'], 'code': full.get('code'), 'final': full.get('final') or u}
    with _ULOCK:
        c[u] = res
        json.dump(dict(c), open(URL_CACHE, 'w'))
    return res


def norm(u):
    u = (u or '').strip()
    if not u:
        return ''
    if not re.match(r'^https?://', u, re.I):
        u = 'https://' + u.lstrip('/')
    try:
        s = urlsplit(u)
        h = (s.hostname or '').lower()
    except ValueError:
        return ''
    h = h[4:] if h.startswith('www.') else h
    if not h:
        return ''
    return urlunsplit(('https', h, (s.path or '').rstrip('/'), '', ''))


def host(u):
    h = (urlsplit(u).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def gh_repo(u):
    p = urlsplit(u).path.strip('/').split('/')
    return (p[0], p[1]) if len(p) >= 2 else (None, None)


CACHE = '/tmp/gh_home.json'
_CACHE = None
_LOCK = __import__('threading').Lock()


def cache_load():
    global _CACHE
    if _CACHE is None:
        try:
            _CACHE = json.load(open(CACHE))
        except Exception:
            _CACHE = {}
    return _CACHE


def cache_save():
    with _LOCK:
        if _CACHE is not None:
            json.dump(dict(_CACHE), open(CACHE, 'w'))


def gh_home(owner, repo):
    c = cache_load()
    key = '%s/%s' % (owner, repo)
    if key in c:
        return c[key]
    r = subprocess.run(['gh', 'api', 'repos/%s/%s' % (owner, repo),
                        '--jq', '[.homepage, .description, .name, .archived] | @tsv'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        c[key] = None
        cache_save()
        return None
    # a repo with no homepage still yields a leading empty field, so keep the
    # tabs intact: strip only the trailing newline
    parts = (r.stdout or '').rstrip('\n').split('\t')
    while len(parts) < 4:
        parts.append('')
    out = {'home': parts[0].strip(), 'desc': parts[1].strip(), 'name': parts[2].strip(),
           'archived': parts[3].strip() == 'true'}
    c[key] = out
    cache_save()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kind', default='github', choices=['github'])
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--workers', type=int, default=24)
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']
    hosts = {host(s['u']) for s in sites}

    targets = [s for s in sites if host(s['u']) == 'github.com' and urlsplit(s['u']).path.count('/') >= 2]
    print('%d github entries' % len(targets))

    def look(s):
        o, r = gh_repo(s['u'])
        return s, (gh_home(o, r) if o and r else None)

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        got = list(ex.map(look, targets))

    cand, nohome, archived = [], [], []
    for s, info in got:
        if info is None:
            nohome.append(s)
            continue
        if info['archived']:
            archived.append(s)
        home = norm(info['home'])
        if not home or host(home) in ('github.com', '') or host(home) == host(s['u']):
            nohome.append(s)
            continue
        cand.append((s, home, info))

    print('%d have a homepage to try, %d have none, %d archived' % (len(cand), len(nohome), len(archived)))

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        checked = list(ex.map(lambda c: (c, fast_check(c[1])), cand))

    swaps, dead, dup = [], [], []
    for (s, home, info), res in checked:
        if not res['ok']:
            dead.append((s, home, res.get('code')))
            continue
        final = norm(res.get('final') or home)
        if host(final) in hosts:
            dup.append((s, final))
            continue
        hosts.add(host(final))
        swaps.append((s, final))

    print('%d swaps, %d dead homepages, %d already in the index' % (len(swaps), len(dead), len(dup)))
    for s, home, code in dead[:15]:
        print('  dead  %-46s -> %-40s %s' % (s['u'][:46], home[:40], code))
    for s, final in dup[:15]:
        print('  dup   %-46s -> %s' % (s['u'][:46], final[:60]))
    for s, final in swaps[:15]:
        print('  swap  %-46s -> %s' % (s['u'][:46], final[:60]))

    if not a.apply:
        print('\ndry run; pass --apply to write')
        return 0

    for s, final in swaps:
        s['u'] = final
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
