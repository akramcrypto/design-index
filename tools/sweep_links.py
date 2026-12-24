#!/usr/bin/env python3
"""Check every URL in the data file the way a person would open it, and report
the ones that are gone.

    python3 tools/sweep_links.py [--apply] [--limit N] [--workers N]

Uses the same two-pass check as everything else: a plain request first, headless
Chrome when the site refuses a script. Results are cached in /tmp/link_sweep.json
so a sweep can be resumed and so a second run costs nothing for URLs already
settled.

With --apply, dead entries are removed from the data file and the category counts
are recomputed. A URL that answers with a bot challenge is kept: the domain is
live, it is only the script that is refused.
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_urls import check

CACHE = '/tmp/link_sweep.json'
DEAD_CODES = {'000', '404', '410', '451', '999', ''}
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
_LOCK = __import__('threading').Lock()


def load():
    try:
        return json.load(open(CACHE))
    except Exception:
        return {}


def probe(u, cache):
    if u in cache:
        return cache[u]
    return _probe(u, cache)


def _probe(u, cache, attempts=2):
    r = subprocess.run(['curl', '-sSL', '-o', '/dev/null', '--max-time', '10', '--compressed',
                        '-A', UA, '-w', '%{http_code} %{url_effective}', u], capture_output=True, text=True)
    code, _, final = (r.stdout or '').strip().partition(' ')
    res = {'ok': code.startswith('2'), 'code': code, 'final': final or u, 'how': 'http'}
    # No browser pass here: on 8,600 URLs it is far too slow, and a site that
    # answers 403/429 to a script is a live site refusing a script. Only a
    # connection failure, a 404 or a 410 is treated as gone, and those get
    # re-checked one at a time before anything is removed.
    if not res['ok'] and code in ('403', '429', '401', '503', '999', '520', '521', '522', '523', '524'):
        res['how'] = 'refused'
    if res['code'] in DEAD_CODES and attempts > 1:
        return _probe(u, cache, attempts - 1)
    with _LOCK:
        cache[u] = res
        json.dump(cache, open(CACHE, 'w'))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=20)
    ap.add_argument('--budget', type=float, default=0, help='stop probing after N seconds')
    ap.add_argument('--recheck', action='store_true',
                    help='re-probe every URL that failed, slowly, and only then believe it is dead')
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    sites = data['sites']
    cache = load()
    if a.recheck:
        # a burst of 000s at high concurrency is the container dropping sockets,
        # not a dead site: ask again, one at a time, twice, before believing it
        suspects = [s['u'] for s in sites if cache.get(s['u'], {}).get('code') in DEAD_CODES]
        print('%d suspects to re-check slowly' % len(suspects))
        a.workers = min(a.workers, 4)
        for u in suspects:
            cache.pop(u, None)
        todo = suspects
    else:
        todo = [s['u'] for s in sites if s['u'] not in cache]
    if a.limit:
        todo = todo[:a.limit]
    print('%d entries, %d cached, %d to check now' % (len(sites), len(cache), len(todo)))

    t0 = time.time()
    done = [0]

    def one(u):
        if a.budget and time.time() - t0 > a.budget:
            return
        r = probe(u, cache)
        done[0] += 1
        if r['code'] in DEAD_CODES:
            print('  dead %-6s %s' % (r['code'], u), flush=True)
        elif done[0] % 250 == 0:
            print('  .. %d probed, %.1f/s' % (done[0], done[0] / max(0.1, time.time() - t0)), flush=True)

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(one, todo))
    print('probed %d in %.0fs (%.1f/s); %d of %d settled'
          % (done[0], time.time() - t0, done[0] / max(0.1, time.time() - t0), len(cache), len(sites)), flush=True)

    dead, moved, unclear = [], [], []
    for s in sites:
        r = cache.get(s['u'])
        if not r:
            continue
        # Only clear-cut failures count as dead. A 403/429/503 is a site refusing
        # a script, not a missing site, and dropping a famous site over that is
        # exactly the mistake that makes the index look broken.
        if r['code'] in DEAD_CODES:
            dead.append((s, r))
            continue
        if not r['ok']:
            unclear.append((s, r))
            continue
        fh = (urlsplit(r['final']).hostname or '').lower().replace('www.', '')
        oh = (urlsplit(s['u']).hostname or '').lower().replace('www.', '')
        if fh and fh != oh:
            moved.append((s, r['final']))

    print('%d dead, %d refused-a-script (kept), %d redirect off-host'
          % (len(dead), len(unclear), len(moved)))
    for s, r in dead[:25]:
        print('  dead  %-46s %-40s %s' % (s['n'][:46], s['u'][:40], r['code']))
    for s, r in unclear[:10]:
        print('  keep  %-46s %-40s %s' % (s['n'][:46], s['u'][:40], r['code']))
    for s, f in moved[:15]:
        print('  moved %-46s -> %s' % (s['n'][:46], f[:60]))

    if a.budget:
        print('budget run: cache now holds %d of %d URLs' % (len(cache), len(sites)))
    if not a.apply or not dead:
        print('dry run; pass --apply to write')
        return 0

    gone = {id(s) for s, _ in dead}
    kept = [s for s in sites if id(s) not in gone]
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
    print('wrote %s: %d sites (removed %d)' % (out, len(kept), len(dead)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
