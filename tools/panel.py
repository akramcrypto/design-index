#!/usr/bin/env python3
"""The side panel: one floating glass rail on every page, with the account card
pinned to the bottom.

    python3 tools/panel.py

Run at the end of tools/build_static.py, after every page is written, because it
touches all of them. It does two things:

1. Writes /panel.json once: the sections, every category with its count, the site
   totals, and the public Firebase web config when the build has one. The panel
   is on 8,400+ pages, so the markup lives in this one file instead of being
   duplicated into each page.
2. Injects the toggle button and the script tag into every HTML page, with the
   right relative prefix for that page's depth. Idempotent: the markers are
   stripped first, so a rebuild replaces the block instead of stacking another.

Nothing here decides what the panel shows at runtime; that is panel.js.
"""
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://akramcrypto.github.io/design-index/'

START = '<!--pnl:start-->'
END = '<!--pnl:end-->'

SECTIONS = [
    ('Home', '', 'home'),
    ('News', 'news/', 'news'),
    ('Saved', 'saved/', 'star'),
    ('Alternatives', 'alternatives/', 'swap'),
    ('Compare', 'compare/', 'cmp'),
]


def _hash(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:8]


def panel_version():
    return _hash(os.path.join(ROOT, 'panel.js'))


def gate_version():
    return _hash(os.path.join(ROOT, 'gate.js'))


def _firebase():
    p = os.path.join(ROOT, 'tools', 'firebase_config.json')
    if not os.path.exists(p):
        return None
    try:
        cfg = json.load(open(p, encoding='utf-8'))
    except Exception:
        return None
    need = ('apiKey', 'authDomain', 'projectId', 'appId')
    if not all(cfg.get(k) for k in need):
        return None
    return cfg


def write_json(data):
    cats = data['categories']
    sites = data['sites']
    out_cats = []
    for i, c in enumerate(cats):
        if c.get('parent') is not None:
            continue
        out_cats.append({'name': c['name'], 'href': 'c/%s/' % c['id'], 'n': f"{c['n']:,}"})
        for ch in cats:
            if ch.get('parent') == i:
                out_cats.append({'name': ch['name'], 'href': 'c/%s/' % ch['id'],
                                 'n': f"{ch['n']:,}", 'child': True})
    sections = []
    for label, href, icon in SECTIONS:
        # a link to a page the build has not made yet would be a 404 in the menu
        if href and not os.path.exists(os.path.join(ROOT, href, 'index.html')):
            continue
        sections.append({'label': label, 'href': href, 'icon': icon})
    payload = {
        'sections': sections,
        'cats': out_cats,
        'counts': {'sites': f"{len(sites):,}", 'cats': f"{len(cats):,}"},
    }
    fb = _firebase()
    if fb:
        payload['fb'] = fb
        # the card's script gets a version, so a browser that cached an earlier
        # build of it cannot keep running that one
        payload['pv'] = _hash(os.path.join(ROOT, 'panel-auth.js'))
    path = os.path.join(ROOT, 'panel.json')
    body = json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n'
    if not os.path.exists(path) or open(path, encoding='utf-8').read() != body:
        open(path, 'w', encoding='utf-8').write(body)
    return payload


def _prefix(path):
    """'../../' for c/stock-photos/index.html, '' for index.html."""
    rel = os.path.relpath(path, ROOT)
    depth = len(os.path.dirname(rel).split(os.sep)) if os.path.dirname(rel) else 0
    if os.path.dirname(rel) == '':
        depth = 0
    return '../' * depth


def inject(ver, gver=''):
    block_re = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)
    btn_re = re.compile(r'<button class="pnl-t".*?</button>\s*', re.S)
    scr_re = re.compile(r'<script type="module" src="[^"]*panel\.js[^"]*"></script>\s*', re.S)
    gate_re = re.compile(r'<script src="[^"]*gate\.js[^"]*"></script>\s*', re.S)
    written = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', 'tools', 'assets')]
        for fn in filenames:
            if not fn.endswith('.html'):
                continue
            path = os.path.join(dirpath, fn)
            html = open(path, encoding='utf-8').read()
            if '<header class="top">' not in html:
                continue
            up = _prefix(path)
            html = block_re.sub('', html)
            html = btn_re.sub('', html)
            html = scr_re.sub('', html)
            # a page derived from the root template inherits that page's relative
            # paths, so the gate tag is stripped and rewritten at this page's depth
            html = gate_re.sub('', html)
            btn = ('<button class="pnl-t" id="pnl-t" type="button" aria-expanded="false" '
                   'aria-controls="pnl" aria-label="Open menu" data-up="%s" data-json="%spanel.json">'
                   '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 4.6h10.8M2.6 8h10.8M2.6 11.4h7"/></svg>'
                   '<span class="pnl-t-l">Menu</span></button>' % (up, up))
            html = html.replace('<header class="top">', '<header class="top">\n' + btn, 1)
            # the sign-in screen loads first, in the head: it has to register its
            # click listener before fav.js does, or the star saves anyway
            if gver:
                gate_tag = '<script src="%sgate.js?v=%s"></script>\n' % (up, gver)
                html = html.replace('</head>', gate_tag + '</head>', 1)
            scr = ('%s<script type="module" src="%spanel.js?v=%s"></script>\n%s'
                   % (START, up, ver, END))
            html = html.replace('</body>', scr + '</body>', 1)
            open(path, 'w', encoding='utf-8').write(html)
            written += 1
    return written


def build(data):
    write_json(data)
    return inject(panel_version(), gate_version())


if __name__ == '__main__':
    d = json.loads(open(os.path.join(ROOT, 'sites.json'), encoding='utf-8').read())
    print('panel: %d pages' % build(d))
