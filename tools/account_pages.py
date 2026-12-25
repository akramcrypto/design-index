#!/usr/bin/env python3
"""The account page and the privacy page.

Both are plain static pages like the rest of the site; the account page loads
account.js as a module, and only gets a Firebase config when tools/firebase_config.json
exists. Without that file the page still renders and says plainly that sign-in is
not switched on, and no other page changes at all.
"""
import html
import json
import os

HEAD = """<!doctype html>
<html lang="en" dir="ltr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__DESC__">
__ROBOTS__
<link rel="canonical" href="__URL__">
<meta property="og:title" content="__TITLE__">
<meta property="og:description" content="__DESC__">
<meta property="og:type" content="website">
<meta property="og:url" content="__URL__">
<meta property="og:image" content="__OG__">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B0B0C">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<script src="../theme.js"></script>
<link rel="stylesheet" href="../style.css?v=__CSS__">
</head>
<body data-page="__PAGE__" data-base="../">
<header class="top">
  <a class="mark" href="../" aria-label="AKRAM / INDEX, home" dir="ltr"><span class="mark-a" aria-hidden="true">αƙɾαɱ ʅɱ</span></a>
  <div class="find">
    <svg class="find-i" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>
    <input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Search every site" aria-label="Search every site">
  </div>
  <div class="ctl">
    <a class="home-btn" href="../" aria-label="Home"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span>Home</span></a>
    <a class="saved-btn" href="../saved/" aria-label="Saved sites"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg><span>Saved</span><span class="saved-n" hidden></span></a>
    <a class="home-btn news-btn" href="../news/" aria-label="News"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.2 3.6h8.2v8.8H2.2z"/><path d="M10.4 6.2h3.4v6.2h-3.4"/><path d="M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4"/></svg><span>News</span></a>
    <button class="lang" id="lang" type="button" aria-label="Switch language" title="Switch language">AR</button>
  </div>
</header>
<main class="site-main" dir="ltr">
__BODY__
  <footer class="foot">
    <p class="foot-a">By akram</p>
    <p class="foot-m"><a href="../privacy/">Privacy</a></p>
  </footer>
</main>
<script src="../fav.js?v=__FAV__"></script>
__SCRIPTS__
</body>
</html>
"""

ACCOUNT_BODY = """  <p class="site-crumb"><a href="../">Index</a> <span aria-hidden="true">/</span> <span>Account</span></p>
  <h1 class="site-title">My account</h1>
  <div id="acct" class="acct" data-state="loading">
    <div class="acct-who" data-who></div>
    <p class="acct-note" data-note></p>
    <div class="acct-acts">
      <button class="btn-visit" type="button" data-signin hidden>Sign in with Google</button>
      <button class="btn-save" type="button" data-signout hidden>Sign out</button>
      <button class="btn-save acct-del" type="button" data-delete hidden>Delete what is stored</button>
    </div>
    <div class="acct-saved" data-saved-block hidden>
      <h2 class="rel-h">Saved with this account</h2>
      <ul class="saved-list" data-list></ul>
    </div>
  </div>
  <p class="alt-lead">Signing in is optional. The index works exactly the same without it, and the list stays in this browser. <a href="../privacy/">What is stored, and how to delete it</a>.</p>"""

PRIVACY_BODY = """  <p class="site-crumb"><a href="../">Index</a> <span aria-hidden="true">/</span> <span>Privacy</span></p>
  <h1 class="site-title">Privacy</h1>
  <p class="alt-lead">Plain version: the index is a static site. Nothing is tracked, there are no analytics, and if you never sign in, nothing you do here leaves your browser.</p>

  <h2 class="alt-h">If you do not sign in</h2>
  <p class="alt-best">Your saved sites are kept in this browser's own storage, on this device. No request carries them anywhere. Clearing site data deletes them.</p>

  <h2 class="alt-h">If you sign in with Google</h2>
  <p class="alt-best">Google tells this site your name, email address and profile photo, and a stable account id. That is all that is asked for, and it is used for one thing: to show you your own list and to know which list is yours.</p>
  <p class="alt-best">Your saved sites are stored in Google Cloud Firestore, in a document that only your account can read or write. The rules on the database refuse every other request, including listing the collection or reading anyone else's document.</p>
  <p class="alt-best">No analytics, no advertising, no sharing with anyone else. There is no server of mine in the middle: the browser talks to Google directly.</p>

  <h2 class="alt-h">Deleting it</h2>
  <p class="alt-best">Sign in, open the account page and press "Delete what is stored". That removes the document from Firestore. Your browser copy stays until you clear it on the saved page. You can also revoke this site's access from your Google account's security page at any time.</p>

  <h2 class="alt-h">What is public</h2>
  <p class="alt-best">The Firebase web configuration in the page source is public by design; it identifies the project, it does not grant access. The database rules are what protect the data.</p>

  <p class="alt-best"><a href="../account/">Back to the account page</a></p>"""


def build(cssver, favver, acctver, cfg, base):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # with no config the page must read honestly even though no script runs, so the
    # state is written into the markup instead of waiting for account.js
    acct_body = ACCOUNT_BODY
    if not cfg:
        acct_body = (ACCOUNT_BODY
                     .replace('data-state="loading"', 'data-state="unconfigured"')
                     .replace('<p class="acct-note" data-note></p>',
                              '<p class="acct-note" data-note>Sign-in is not set up on this copy '
                              'of the site yet. Everything you save stays in this browser.</p>'))

    for slug, title, desc, body, page, robots, scripts in (
        ('account', 'My account | AKRAM / INDEX',
         'Sign in with Google and keep your saved design resources with your account.',
         acct_body, 'account', '<meta name="robots" content="noindex,follow">',
         ('<script type="module" src="../account.js?v=%s"></script>' % acctver) if cfg else ''),
        ('privacy', 'Privacy | AKRAM / INDEX',
         'What the index stores, where, why, and how to delete it.',
         PRIVACY_BODY, 'privacy', '', ''),
    ):
        page_html = (HEAD
                     .replace('__TITLE__', html.escape(title))
                     .replace('__DESC__', html.escape(desc))
                     .replace('__URL__', base + slug + '/')
                     .replace('__OG__', base + 'og.png')
                     .replace('__CSS__', cssver)
                     .replace('__FAV__', favver)
                     .replace('__ROBOTS__', robots)
                     .replace('__PAGE__', page)
                     .replace('__BODY__', body)
                     .replace('__SCRIPTS__', scripts))
        if cfg and slug == 'account':
            page_html = page_html.replace(
                '</head>',
                '<script>window.__FB__ = %s;</script>\n</head>'
                % json.dumps(cfg, separators=(',', ':')))
        d = os.path.join(root, slug)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(page_html)

    # the saved page points at the account only when sign-in is actually switched on
    if cfg:
        sp = os.path.join(root, 'saved', 'index.html')
        if os.path.exists(sp):
            h = open(sp, encoding='utf-8').read()
            if 'acct-hint' not in h:
                hint = ('<p class="acct-hint"><a href="../account/">Sign in to keep this list '
                        'with your account, on every device</a></p>')
                h = h.replace('<footer class="foot">', hint + '\n  <footer class="foot">', 1)
                open(sp, 'w', encoding='utf-8').write(h)
    print('  account page: %s, privacy page written' % ('sign-in on' if cfg else 'no firebase config, sign-in off'))
