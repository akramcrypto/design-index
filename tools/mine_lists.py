#!/usr/bin/env python3
"""Mine curated lists for candidate sites the index does not have yet.

    python3 tools/mine_lists.py --out /tmp/cands.json [--limit 600]

Fetches the README of each list in SOURCES, pulls every markdown link, throws
away the noise (badges, sponsor links, github repos, socials, docs anchors), and
keeps the ones whose host is not already in the index. The result is a JSON list
of {"n","u","source"} for a human to judge and describe, not something that goes
straight into the data file.
"""
import argparse, json, os, re, subprocess, sys
from urllib.parse import urlsplit, urlunsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCES = [
    ('design-resources-for-developers',
     'https://raw.githubusercontent.com/bradtraversy/design-resources-for-developers/master/readme.md'),
    ('awesome-design-tools',
     'https://raw.githubusercontent.com/goabstract/Awesome-Design-Tools/main/README.md'),
    ('awesome-design',
     'https://raw.githubusercontent.com/gztchan/awesome-design/master/README.md'),
    ('awesome-stock-resources',
     'https://raw.githubusercontent.com/neutraltone/awesome-stock-resources/master/README.md'),
    ('awesome-design-systems',
     'https://raw.githubusercontent.com/alexpate/awesome-design-systems/main/README.md'),
    ('awesome-creative-coding',
     'https://raw.githubusercontent.com/terkelg/awesome-creative-coding/master/readme.md'),
    ('awesome-css',
     'https://raw.githubusercontent.com/awesome-css-group/awesome-css/master/README.md'),
    ('awesome-a11y',
     'https://raw.githubusercontent.com/brunopulis/awesome-a11y/main/README.md'),
    ('awesome-figma',
     'https://raw.githubusercontent.com/davoox/awesome-figma/main/README.md'),
    ('awesome-gamedev',
     'https://raw.githubusercontent.com/Calinou/awesome-gamedev/master/README.md'),
    ('magictools',
     'https://raw.githubusercontent.com/ellisonleao/magictools/master/README.md'),
    ('awesome-react-components',
     'https://raw.githubusercontent.com/brillout/awesome-react-components/master/README.md'),
    ('frontend-dev-bookmarks',
     'https://raw.githubusercontent.com/dypsilon/frontend-dev-bookmarks/master/README.md'),
    ('free-design-resources',
     'https://raw.githubusercontent.com/AnanthaRajuC/Free-Design-Resources/master/README.md'),
    ('awesome-webcomponents',
     'https://raw.githubusercontent.com/webcomponents/awesome-webcomponents/main/README.md'),
    ('awesome-dashboard',
     'https://raw.githubusercontent.com/obazoud/awesome-dashboard/master/README.md'),
    ('css-protips',
     'https://raw.githubusercontent.com/AllThingsSmitty/css-protips/master/README.md'),
]

BAD_HOST = re.compile(r'^(github\.com|gist\.github\.com|raw\.githubusercontent\.com|'
                      r'img\.shields\.io|badgen\.net|travis-ci\.org|twitter\.com|x\.com|'
                      r'facebook\.com|linkedin\.com|youtube\.com|medium\.com|reddit\.com|'
                      r'amazon\.[a-z.]+|patreon\.com|opencollective\.com|'
                      r'discord\.(gg|com)|t\.me|bit\.ly|youtu\.be)$')
BAD_PATH = re.compile(r'\.(png|jpe?g|gif|svg|webp|css|js|json|yml|yaml|md)$', re.I)


DISCOVER = ['awesome design', 'awesome ui', 'awesome fonts', 'awesome icons',
            'awesome illustration', 'awesome css', 'awesome accessibility',
            'awesome figma', 'awesome mockup', 'awesome color', 'awesome 3d',
            'awesome animation', 'awesome design system', 'awesome web design',
            'awesome frontend', 'awesome creative']


def discover():
    """Find more curated lists through GitHub's own search, so the miner is not
    limited to the repos I happen to remember."""
    out = []
    seen = set()
    for q in DISCOVER:
        url = ('https://api.github.com/search/repositories?q=' + q.replace(' ', '+') +
               '+in:name&sort=stars&order=desc&per_page=4')
        r = subprocess.run(['curl', '-sSL', '--max-time', '30', url], capture_output=True, text=True)
        try:
            items = json.loads(r.stdout or '{}').get('items', [])
        except Exception:
            continue
        for it in items:
            full = it.get('full_name')
            if not full or full in seen or it.get('stargazers_count', 0) < 300:
                continue
            seen.add(full)
            for br in ('main', 'master'):
                raw = 'https://raw.githubusercontent.com/%s/%s/README.md' % (full, br)
                head = subprocess.run(['curl', '-sSL', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '20', raw],
                                      capture_output=True, text=True).stdout.strip()
                if head == '200':
                    out.append((full.replace('/', '-').lower(), raw))
                    break
    return out



def norm(u):
    u = u.strip().rstrip('.,);')
    if not u.lower().startswith(('http://', 'https://')):
        return None
    s = urlsplit(u)
    h = (s.hostname or '').lower()
    h = h[4:] if h.startswith('www.') else h
    if not h or BAD_HOST.match(h) or BAD_PATH.search(s.path or ''):
        return None
    if (h == 'github.io' or h.endswith('.github.io')) and '/awesome' in (s.path or '').lower():
        return None
    return urlunsplit(('https', h, (s.path or '').rstrip('/'), '', ''))


def fetch(url):
    r = subprocess.run(['curl', '-sSL', '--max-time', '45', url], capture_output=True, text=True)
    return r.stdout or ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/tmp/candidates.json')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--discover', action='store_true')
    a = ap.parse_args()

    data = json.load(open(os.path.join(ROOT, open(os.path.join(ROOT, 'data-current.txt')).read().strip()),
                          encoding='utf-8'))
    have = set()
    for s in data['sites']:
        h = (urlsplit(s['u']).hostname or '').lower()
        have.add(h[4:] if h.startswith('www.') else h)

    global SOURCES
    if a.discover:
        extra = discover()
        print('discovered %d extra lists' % len(extra))
        SOURCES = SOURCES + extra
    LINK = re.compile(r'\[([^\]\n]{2,90})\]\((https?://[^)\s]+)\)')
    seen, out, per_source = set(), [], {}
    for name, url in SOURCES:
        text = fetch(url)
        n_new = 0
        for label, link in LINK.findall(text):
            u = norm(link)
            if not u:
                continue
            h = urlsplit(u).hostname
            if h in have or h in seen:
                continue
            seen.add(h)
            out.append({'n': re.sub(r'`|\*|_', '', label).strip()[:80], 'u': u, 'source': name})
            n_new += 1
        per_source[name] = {'bytes': len(text), 'new': n_new}
    if a.limit:
        out = out[:a.limit]
    json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(per_source, indent=1))
    print('\n%d candidates written to %s' % (len(out), a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
