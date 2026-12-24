#!/usr/bin/env python3
"""Audit the deployed site: counts agreeing with the data, internal links that
resolve, and the numbers every surface shows.

    python3 tools/audit.py [--base URL] [--limit N]

Prints one line per problem and a summary. Nothing is fixed here; this is the
finding pass, so the fixes can be made and then re-checked with the same script.
"""
import argparse, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'replace'), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, '', url
    except Exception:
        return 0, '', url


def head(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': UA}, method='GET')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, url
    except Exception:
        return 0, url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://akramcrypto.github.io/design-index/')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    base = a.base if a.base.endswith('/') else a.base + '/'

    problems = []

    # 1. the sitemap is the list of what the site publishes
    st, sm, _ = get(base + 'sitemap.xml')
    if st != 200:
        problems.append('sitemap answers %s' % st)
        sm = ''
    urls = re.findall(r'<loc>([^<]+)</loc>', sm)
    print('sitemap: %d urls (status %s)' % (len(urls), st))

    # 2. counts: the home page, the data file and the sitemap have to agree
    st, home, _ = get(base + '?cb=1')
    m = re.search(r'id="num"[^>]*>([\d,]+)<', home)
    home_n = m.group(1) if m else '?'
    m = re.search(r'id="foot-n"[^>]*>([\d,]+)<', home)
    foot_n = m.group(1) if m else '?'
    m = re.search(r'(\d+) categories', home)
    home_cats = m.group(1) if m else '?'
    site_pages = sum(1 for u in urls if '/s/' in u)
    cats = sum(1 for u in urls if '/c/' in u)
    print('home: %s sites, %s categories, footer %s | sitemap: %d site pages, %d categories'
          % (home_n, home_cats, foot_n, site_pages, cats))
    if home_n.replace(',', '') != str(site_pages):
        problems.append('home says %s sites, sitemap has %d site pages' % (home_n, site_pages))
    if home_cats != str(cats):
        problems.append('home says %s categories, sitemap has %d' % (home_cats, cats))
    if foot_n != home_n:
        problems.append('footer says %s, header says %s' % (foot_n, home_n))

    # 3. every internal link on the pages a visitor actually lands on
    pages = ['', 'news/', 'saved/', '404.html', 'c/browser-games/', 'c/other/']
    pages += [urlsplit(u).path.replace('/design-index/', '') for u in urls if '/s/' in u][:12]
    if a.limit:
        pages = pages[:a.limit]
    internal, external = set(), set()
    for p in pages:
        st, html, _ = get(base + p)
        if st != 200:
            problems.append('page %s answers %s' % (p or '/', st))
            continue
        html = re.sub(r'<script[\s\S]*?</script>', ' ', html)
        html = re.sub(r'<style[\s\S]*?</style>', ' ', html)
        for href in re.findall(r'href="([^"]+)"', html):
            if href.startswith('#') or href.startswith('mailto:'):
                continue
            full = urljoin(base + p, href)
            if full.startswith(base):
                internal.add(full.split('#')[0])
            elif full.startswith('http'):
                external.add(full)
    print('links on %d pages: %d internal, %d external' % (len(pages), len(internal), len(external)))

    with ThreadPoolExecutor(max_workers=12) as ex:
        for u, (st, final) in zip(internal, ex.map(head, internal)):
            if st != 200:
                problems.append('internal link %s answers %s' % (u.replace(base, '/'), st))

    # 4. external links: dead ones, and ones that leave the product's own host
    def check_ext(u):
        st, final = head(u)
        return u, st, final

    ext = sorted(external)
    with ThreadPoolExecutor(max_workers=16) as ex:
        results = list(ex.map(check_ext, ext))
    dead = [r for r in results if r[1] == 0 or r[1] >= 400]
    moved = [r for r in results if r[2] and urlsplit(r[2]).hostname and
             urlsplit(r[2]).hostname.replace('www.', '') != urlsplit(r[0]).hostname.replace('www.', '')]
    print('external: %d checked, %d dead, %d leave the original host' % (len(results), len(dead), len(moved)))
    for u, st, _ in dead[:15]:
        problems.append('dead external link %s (%s)' % (u, st))

    print('\n%d problems' % len(problems))
    for p in problems[:40]:
        print('  ' + p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
