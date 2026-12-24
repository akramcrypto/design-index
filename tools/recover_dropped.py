#!/usr/bin/env python3
"""Second chance for rows that a fast sweep called dead.

    python3 tools/recover_dropped.py --from HEAD~1 [--apply]

Compares the current data file with an older revision, takes the entries that
disappeared, and probes each one slowly (few at a time, two attempts, a long
timeout). Anything that answers is put back where it was, with its categories,
and the counts are recomputed. A site that a burst of sockets called dead is not
dead, and dropping a famous site is worse than keeping a slow one.
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
CACHE = '/tmp/recover_probe.json'


def probe(u, tries=2):
    for n in range(tries):
        r = subprocess.run(['curl', '-sSL', '-o', '/dev/null', '--max-time', '20', '--compressed',
                            '-A', UA, '-w', '%{http_code}', u], capture_output=True, text=True)
        code = (r.stdout or '').strip()
        if code and code not in ('000',):
            return code
        time.sleep(1.0)
    return '000'


def load_cache():
    try:
        return json.load(open(CACHE))
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='rev', default='HEAD~1')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--budget', type=float, default=0)
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    cur = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    oldname = subprocess.run(['git', 'show', '%s:data-current.txt' % a.rev], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip() or name
    old = json.loads(subprocess.run(['git', 'show', '%s:%s' % (a.rev, oldname)], cwd=ROOT,
                                    capture_output=True, text=True).stdout)
    have = {s['u'] for s in cur['sites']}
    gone = [s for s in old['sites'] if s['u'] not in have]
    print('%d entries disappeared between %s and now' % (len(gone), a.rev))

    cache = load_cache()
    todo = [s['u'] for s in gone if s['u'] not in cache]
    t0 = time.time()

    def one(u):
        if a.budget and time.time() - t0 > a.budget:
            return
        cache[u] = probe(u)
        json.dump(cache, open(CACHE, 'w'))
        if cache[u] != '000':
            print('  alive %-6s %s' % (cache[u], u), flush=True)

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(one, todo))

    alive = [s for s in gone if cache.get(s['u'], '000') != '000']
    print('probed %d, alive %d, still gone %d'
          % (len(todo), len(alive), sum(1 for s in gone if cache.get(s['u'], '000') == '000')))
    if not a.apply or not alive:
        return 0
    cur['sites'].extend(alive)
    for c in cur['categories']:
        c['n'] = 0
    for s in cur['sites']:
        for k in s.get('c') or []:
            cur['categories'][k]['n'] += 1
    out = 'sites-%d.json' % len(cur['sites'])
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(cur, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('restored %d entries, wrote %s (%d sites)' % (len(alive), out, len(cur['sites'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
