import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []
for dirpath, dirnames, files in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', 'tools', 'assets')]
    for fn in files:
        if not fn.endswith('.html'):
            continue
        p = os.path.join(dirpath, fn)
        rel = os.path.relpath(p, ROOT)
        depth = 0 if os.path.dirname(rel) == '' else len(os.path.dirname(rel).split(os.sep))
        html = open(p, encoding='utf-8').read()
        m = re.search(r'href="([^"]*?)style\.css', html)
        if not m:
            continue
        got = m.group(1).count('../')
        if got != depth:
            bad.append((rel, depth, got))
print('pages with a wrong stylesheet depth:', len(bad))
for b in bad[:15]:
    print(b)
