(function () {
  'use strict';

  /* ---------------- state ---------------- */
  var S = { data: null, cats: [], sites: [], favs: new Set(), recent: [], history: [],
            q: '', sort: 'rel', filter: -1, pal: { open: false, cur: 0, list: [] } };
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var main = $('#main');

  /* ---------------- storage ---------------- */
  function load(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  /* ---------------- utils ---------------- */
  function esc(s) { return String(s == null ? '' : s); }
  function domain(u) { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; } }
  function mono(name) {
    var c = String(name).replace(/[^0-9A-Za-z\u00C0-\u024F ]/g, ' ').trim();
    var p = c.split(/\s+/).filter(Boolean);
    if (p.length >= 2) return (p[0][0] + p[1][0]).toUpperCase();
    return (p[0] || String(name)).slice(0, 2).toUpperCase();
  }
  function fmt(n) { return n.toLocaleString('en-US'); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function el(t, c, txt) { var n = document.createElement(t); if (c) n.className = c; if (txt != null) n.textContent = txt; return n; }
  function svg(p) {
    var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 16 16'); s.setAttribute('class', 'go');
    var pp = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    pp.setAttribute('d', p); s.appendChild(pp); return s;
  }
  function mark(node, text, q) {
    if (!q) { node.textContent = text; return; }
    var low = String(text).toLowerCase(), at = low.indexOf(q), from = 0;
    if (at < 0) { node.textContent = text; return; }
    while (at > -1) {
      if (at > from) node.appendChild(document.createTextNode(text.slice(from, at)));
      var m = el('mark'); m.textContent = text.slice(at, at + q.length); node.appendChild(m);
      from = at + q.length; at = low.indexOf(q, from);
    }
    if (from < text.length) node.appendChild(document.createTextNode(text.slice(from)));
  }

  /* ---------------- favorites / recent ---------------- */
  function isFav(id) { return S.favs.has(id); }
  function toggleFav(id, e) {
    if (e) { e.preventDefault(); e.stopPropagation(); }
    if (S.favs.has(id)) S.favs.delete(id); else S.favs.add(id);
    save('ai.favs', Array.from(S.favs));
    paintFavs();
    $$('[data-fav="' + id + '"]').forEach(function (b) {
      var on = S.favs.has(id);
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.title = on ? 'Remove from favorites' : 'Add to favorites';
    });
  }
  function paintFavs() {
    var b = $('#favBadge'), n = S.favs.size;
    b.hidden = n === 0; b.textContent = n > 99 ? '99+' : n;
    var link = $('[data-nav="favorites"]');
    if (link) link.classList.toggle('is-on', n > 0 && location.hash.indexOf('favorites') > -1);
  }
  function pushRecent(id) {
    S.recent = [id].concat(S.recent.filter(function (x) { return x !== id; })).slice(0, 24);
    save('ai.recent', S.recent);
  }
  function pushHistory(q) {
    q = q.trim(); if (q.length < 2) return;
    S.history = [q].concat(S.history.filter(function (x) { return x.toLowerCase() !== q.toLowerCase(); })).slice(0, 8);
    save('ai.history', S.history);
  }

  /* ---------------- search index ---------------- */
  function buildIndex() {
    S.sites.forEach(function (s, i) {
      s.i = i;
      s.dom = domain(s.u);
      s.hay = (s.n + ' ' + s.d + ' ' + s.dom).toLowerCase();
      s.catNames = s.c.map(function (c) { return S.cats[c] ? S.cats[c].name : ''; }).join(' ');
    });
  }
  function score(s, q) {
    var n = s.n.toLowerCase();
    if (n === q) return 1200;
    if (n.indexOf(q) === 0) return 1000 - n.length;
    var w = n.split(/[\s\-_/]+/);
    for (var i = 0; i < w.length; i++) if (w[i].indexOf(q) === 0) return 850 - n.length;
    var p = n.indexOf(q);
    if (p > -1) return 700 - p;
    p = s.dom.indexOf(q);
    if (p > -1) return 500 - p;
    p = s.d.toLowerCase().indexOf(q);
    if (p > -1) return 320 - Math.min(p, 150);
    p = s.catNames.toLowerCase().indexOf(q);
    if (p > -1) return 180;
    return -1;
  }
  function search(q, limit) {
    q = q.trim().toLowerCase();
    if (!q) return [];
    var out = [];
    for (var i = 0; i < S.sites.length; i++) {
      var s = S.sites[i];
      if (s.hay.indexOf(q) === -1 && s.catNames.toLowerCase().indexOf(q) === -1) continue;
      var sc = score(s, q);
      if (sc > -1) out.push({ s: s, sc: sc });
    }
    out.sort(function (a, b) { return b.sc - a.sc || a.s.n.localeCompare(b.s.n); });
    var r = out.map(function (x) { return x.s; });
    return limit ? r.slice(0, limit) : r;
  }
  function popularTerms() {
    var stop = {}; ('the and for with your from that this all free best you are our its new app apps site web online tool tools ' +
      'design designs platform create creative make build open source based using help helps find get more most into out up down ' +
      'a an of to in on at is it by or as be can will not no yes').split(' ').forEach(function (w) { stop[w] = 1; });
    var c = Object.create(null);
    S.sites.forEach(function (s) {
      var w = s.n.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/);
      for (var i = 0; i < w.length; i++) {
        var x = w[i];
        if (x.length < 4 || stop[x]) continue;
        c[x] = (c[x] || 0) + 1;
      }
    });
    return Object.keys(c).sort(function (a, b) { return c[b] - c[a]; }).slice(0, 8);
  }

  /* ---------------- collections ---------------- */
  var COLLECTIONS = [
    { slug: 'launch-a-product', t: 'Launch a product', d: 'Builders, mockups, logo, type and photos: the shelf you need the week a product goes out.', cats: ['builders', 'mockup-tools', 'logo-tools', 'typography', 'stock-photos'] },
    { slug: 'build-a-portfolio', t: 'Build a portfolio', d: 'Reference work worth studying, then the type, colour and icons to make yours.', cats: ['inspiration', 'typography', 'color-tools', 'icon-sets'] },
    { slug: 'build-the-interface', t: 'Build the interface', d: 'Component libraries, design systems and icon sets that hold a real product together.', cats: ['uikits', 'design-systems', 'icon-sets', 'for-figma'] },
    { slug: 'illustrate-an-idea', t: 'Illustrate an idea', d: 'Illustration libraries, icon sets and motion tools for when a screenshot is not enough.', cats: ['illustrations', 'icon-sets', 'animation-tools'] },
    { slug: 'research-and-test', t: 'Research and test', d: 'User research, flows, wireframes and prototypes, in the order you actually use them.', cats: ['ux-research', 'user-flow', 'wireframe-tools', 'prototyping'] },
    { slug: 'make-it-move', t: 'Make it move', d: 'Motion, sound and generators for the last ten percent that makes work feel finished.', cats: ['animation-tools', 'sound-audio', 'generators'] },
    { slug: 'ship-with-ai', t: 'Ship with AI', d: 'AI tools that do a real job in a design workflow, plus the generators that save the boring hour.', cats: ['ai', 'generators', 'design-tools'] },
    { slug: 'accessible-by-default', t: 'Accessible by default', d: 'Contrast, testing and accessible components: the checks that should not be an afterthought.', cats: ['accessibility', 'uikits', 'design-systems'] }
  ];
  function catIndex(id) { for (var i = 0; i < S.cats.length; i++) if (S.cats[i].id === id) return i; return -1; }
  function collectionSites(col) {
    var idxs = col.cats.map(catIndex).filter(function (i) { return i > -1; });
    var out = [], seen = Object.create(null);
    for (var i = 0; i < S.sites.length; i++) {
      var s = S.sites[i];
      for (var j = 0; j < s.c.length; j++) {
        if (idxs.indexOf(s.c[j]) > -1 && !seen[s.u]) { seen[s.u] = 1; out.push(s); break; }
      }
    }
    return out.sort(function (a, b) { return a.n.localeCompare(b.n); });
  }
  function collectionBySlug(slug) { for (var i = 0; i < COLLECTIONS.length; i++) if (COLLECTIONS[i].slug === slug) return COLLECTIONS[i]; return null; }

  /* ---------------- components ---------------- */
  function star(id, big) {
    var b = el('button', 'star' + (isFav(id) ? ' is-on' : ''));
    b.setAttribute('data-fav', id);
    b.setAttribute('aria-pressed', isFav(id) ? 'true' : 'false');
    b.setAttribute('aria-label', 'Favorite');
    b.title = isFav(id) ? 'Remove from favorites' : 'Add to favorites';
    b.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.8l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6z"/></svg>';
    b.addEventListener('click', function (e) { toggleFav(id, e); });
    return b;
  }
  function rcard(s, q) {
    var a = el('article', 'rcard');
    var top = el('div', 'rcard-top');
    var tile = el('span', 'mono-tile', mono(s.n));
    var nm = el('a', 'rcard-name'); nm.href = s.u; nm.target = '_blank'; nm.rel = 'noopener noreferrer';
    mark(nm, s.n, q);
    top.appendChild(tile); top.appendChild(nm);
    var d = el('p', 'rcard-desc'); mark(d, s.d || 'No description in the source.', q);
    var foot = el('div', 'rcard-foot');
    var dom = el('span', 'rcard-dom', s.dom);
    foot.appendChild(dom); foot.appendChild(star(s.i));
    a.appendChild(top); a.appendChild(d); a.appendChild(foot);
    a.addEventListener('click', function (e) { if (e.target.closest('a') || e.target.closest('button')) return; openDrawer(s); });
    a.style.cursor = 'pointer';
    return a;
  }
  function rrow(s, q, showCat) {
    var row = el('div', 'rrow');
    row.appendChild(el('span', 'mono-tile', mono(s.n)));
    var mid = el('div', 'rrow-main');
    var nm = el('div', 'rrow-name');
    var nmt = el('span'); mark(nmt, s.n, q); nm.appendChild(nmt);
    if (showCat && s.c.length) nm.appendChild(el('span', 'tag', S.cats[s.c[0]].name));
    mid.appendChild(nm);
    if (s.d) { var ds = el('div', 'rrow-desc'); mark(ds, s.d, q); mid.appendChild(ds); }
    mid.addEventListener('click', function () { openDrawer(s); });
    var meta = el('div', 'rrow-meta');
    meta.appendChild(el('span', 'rrow-dom', s.dom));
    meta.appendChild(star(s.i));
    var go = el('a'); go.href = s.u; go.target = '_blank'; go.rel = 'noopener noreferrer';
    go.setAttribute('aria-label', 'Open ' + s.n + ' in a new tab');
    go.appendChild(svg('M3 13L13 3M5.5 3H13v7.5'));
    row.appendChild(mid); row.appendChild(meta); row.appendChild(go);
    return row;
  }
  function secHead(k, t, n, moreHref, moreText) {
    var h = el('div', 'sec-head');
    var l = el('div');
    l.appendChild(el('p', 'sec-k', k));
    l.appendChild(el('h2', 'sec-t', t));
    h.appendChild(l);
    if (moreHref) { var m = el('a', 'sec-more', moreText || 'See all'); m.href = moreHref; h.appendChild(m); }
    else if (n != null) h.appendChild(el('span', 'sec-n', n));
    return h;
  }
  function catCard(c, i) {
    var a = el('a', 'catcard'); a.href = '#/c/' + c.id;
    var top = el('div', 'catcard-top');
    top.appendChild(el('span', 'catcard-n', pad(i + 1)));
    top.appendChild(el('span', 'catcard-c', fmt(c.n)));
    var t = el('span', 'catcard-t', c.name);
    var samp = el('span', 'catcard-s', sampleNames(i));
    a.appendChild(top); a.appendChild(t); a.appendChild(samp);
    return a;
  }
  var _samples = {};
  function sampleNames(ci) {
    if (_samples[ci]) return _samples[ci];
    var pool = [];
    for (var i = 0; i < S.sites.length; i++) if (S.sites[i].c.indexOf(ci) > -1) pool.push(S.sites[i].n);
    pool.sort(function (a, b) { return a.localeCompare(b); });
    var out = pool.length <= 2 ? pool : [pool[Math.floor(pool.length * 0.25)], pool[Math.floor(pool.length * 0.72)]];
    _samples[ci] = out.join(' · ');
    return _samples[ci];
  }

  /* ---------------- views ---------------- */
  function viewHome() {
    var dated = S.sites.filter(function (s) { return s.a; }).sort(function (a, b) { return b.a.localeCompare(a.a); }).slice(0, 12);
    var f = document.createDocumentFragment();

    var hero = el('section', 'hero');
    hero.appendChild(el('p', 'hero-k', 'The internet, indexed.'));
    var h1 = el('h1'); h1.textContent = 'Everything worth discovering.';
    hero.appendChild(h1);
    var lede = el('p', 'lede', 'Explore thousands of carefully indexed websites, tools, and creative resources.');
    hero.appendChild(lede);

    var hs = el('button', 'hero-search');
    hs.type = 'button';
    hs.setAttribute('aria-label', 'Search ' + fmt(S.sites.length) + ' resources');
    hs.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.4 10.4L14 14"/></svg>';
    var ph = el('span', 'hs-ph', 'Search ' + fmt(S.sites.length) + ' resources…');
    ph.style.cssText = 'flex:1;text-align:left;color:var(--ink3);font-size:15px';
    var kb = el('kbd', null, shortcutLabel());
    hs.appendChild(ph); hs.appendChild(kb);
    hs.addEventListener('click', function () { openPalette(); });
    hero.appendChild(hs);

    var meta = el('div', 'hero-meta');
    meta.appendChild(el('span', 'lbl', 'Popular'));
    var chips = el('div', 'chips');
    popularTerms().slice(0, 6).forEach(function (t) {
      var c = el('a', 'chip', t); c.href = '#/q/' + encodeURIComponent(t); chips.appendChild(c);
    });
    meta.appendChild(chips);
    hero.appendChild(meta);

    var stats = el('div', 'hero-stats');
    [[fmt(S.sites.length), 'resources'], [S.cats.length, 'categories'], [fmt(COLLECTIONS.length), 'collections']].forEach(function (p) {
      var d = el('div', 'stat'); d.appendChild(el('b', null, p[0])); d.appendChild(el('span', null, p[1])); stats.appendChild(d);
    });
    hero.appendChild(stats);
    f.appendChild(hero);

    // recently added
    var s1 = el('section', 'sec');
    s1.appendChild(secHead('Recently added', 'The newest entries on the shelf',
      null, '#/recent', 'See all ' + fmt(S.sites.filter(function (s) { return s.a; }).length)));
    var rail = el('div', 'rail');
    dated.forEach(function (s) { rail.appendChild(rcard(s)); });
    s1.appendChild(rail);
    var note = el('p', 'sec-n');
    note.style.marginTop = '10px';
    note.textContent = 'Dates exist for ' + fmt(S.sites.filter(function (s) { return s.a; }).length) + ' of ' + fmt(S.sites.length) + ' entries; the rest are listed alphabetically.';
    s1.appendChild(note);
    f.appendChild(s1);

    // categories
    var s2 = el('section', 'sec');
    s2.appendChild(secHead('Explore', 'Every category, in its own place', null, '#/categories', 'All ' + S.cats.length));
    var g = el('div', 'catgrid');
    S.cats.slice(0, 12).forEach(function (c, i) { g.appendChild(catCard(c, i)); });
    s2.appendChild(g);
    f.appendChild(s2);

    // collections
    var s3 = el('section', 'sec');
    s3.appendChild(secHead('Collections', 'Grouped for a job, not a folder', null, '#/collections', 'All ' + COLLECTIONS.length));
    var cg = el('div', 'colgrid');
    COLLECTIONS.slice(0, 3).forEach(function (c, i) {
      var a = el('a', 'colcard'); a.href = '#/col/' + c.slug;
      a.appendChild(el('span', 'colcard-n', pad(i + 1)));
      a.appendChild(el('h3', 'colcard-t', c.t));
      a.appendChild(el('p', 'colcard-d', c.d));
      a.appendChild(el('span', 'colcard-c', fmt(collectionSites(c).length) + ' resources'));
      cg.appendChild(a);
    });
    s3.appendChild(cg);
    f.appendChild(s3);

    // random
    var s4 = el('section', 'sec');
    var box = el('div', 'colcard');
    box.style.cursor = 'pointer';
    box.style.minHeight = '0';
    box.appendChild(el('span', 'colcard-n', 'Random discovery'));
    var rn = el('h3', 'colcard-t'); rn.style.fontSize = '20px';
    box.appendChild(rn);
    var rd = el('p', 'colcard-d'); box.appendChild(rd);
    var rc = el('span', 'colcard-c'); box.appendChild(rc);
    function shuffle() {
      var s = S.sites[Math.floor(Math.random() * S.sites.length)];
      rn.textContent = s.n; rd.textContent = s.d || 'No description in the source.';
      rc.textContent = S.cats[s.c[0]].name + ' · ' + s.dom + ' · click for a new one';
      box.onclick = function () { openDrawer(s); };
    }
    shuffle();
    box.addEventListener('click', function (e) { if (e.shiftKey) { shuffle(); } });
    s4.appendChild(box);
    f.appendChild(s4);

    main.textContent = ''; main.appendChild(f);
    document.title = 'AKRAM / INDEX · The internet, indexed.';
  }

  function viewCategories() {
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Browse', 'Categories', fmt(S.cats.length) + ' shelves, ' + fmt(S.sites.length) + ' resources. Every count is computed from the data.', null));
    var g = el('div', 'catgrid');
    S.cats.forEach(function (c, i) { g.appendChild(catCard(c, i)); });
    var sec = el('section', 'sec'); sec.style.paddingTop = '24px';
    sec.appendChild(g); f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = 'Categories · AKRAM / INDEX';
  }

  function pageHead(kicker, title, sub, rightHtml) {
    var h = el('section', 'phead');
    var c = el('p', 'crumb');
    var a = el('a', null, 'Index'); a.href = '#/';
    c.appendChild(a); c.appendChild(el('span', null, '/'));
    c.appendChild(el('b', null, kicker));
    h.appendChild(c);
    var t = el('h1', null, title); h.appendChild(t);
    if (sub) h.appendChild(el('p', 'sub', sub));
    if (rightHtml) { var d = el('div'); d.innerHTML = rightHtml; h.appendChild(d); }
    return h;
  }

  function viewCategory(id) {
    var ci = catIndex(id);
    if (ci < 0) { viewNotFound(); return; }
    var c = S.cats[ci];
    var list = [];
    for (var i = 0; i < S.sites.length; i++) if (S.sites[i].c.indexOf(ci) > -1) list.push(S.sites[i]);
    sortSites(list, S.sort);
    var f = document.createDocumentFragment();
    f.appendChild(pageHead(c.name, c.name, null, null));

    var bar = el('div', 'pbar');
    bar.appendChild(sortSeg());
    var n = el('p', 'result-n'); n.innerHTML = '<b>' + fmt(list.length) + '</b> resources';
    bar.appendChild(n);
    f.appendChild(bar);
    if (S.sort === 'new') f.appendChild(sortNote(list));

    var sec = el('section'); sec.style.paddingTop = '12px';
    var rows = el('div', 'rows');
    var limit = Math.min(list.length, 200);
    for (var j = 0; j < limit; j++) rows.appendChild(rrow(list[j], '', false));
    sec.appendChild(rows);
    if (list.length > limit) {
      var more = el('button', 'btn', 'Show ' + fmt(Math.min(400, list.length - limit)) + ' more');
      more.style.marginTop = '24px';
      more.addEventListener('click', function () {
        var end = Math.min(limit + 400, list.length);
        for (var k = limit; k < end; k++) rows.appendChild(rrow(list[k], '', false));
        limit = end;
        if (limit >= list.length) more.remove();
      });
      sec.appendChild(more);
    }
    f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = c.name + ' · AKRAM / INDEX';
  }

  function sortSites(list, mode) {
    if (mode === 'new') {
      list.sort(function (a, b) {
        if (a.a && b.a) return b.a.localeCompare(a.a);
        if (a.a) return -1;
        if (b.a) return 1;
        return a.n.localeCompare(b.n);
      });
    } else {
      list.sort(function (a, b) { return a.n.localeCompare(b.n); });
    }
    return list;
  }
  function sortSeg() {
    var s = el('div', 'seg');
    [['az', 'A–Z'], ['new', 'Newest']].forEach(function (p) {
      var b = el('button', S.sort === p[0] ? 'is-on' : '', p[1]);
      b.addEventListener('click', function () { S.sort = p[0]; route(); });
      s.appendChild(b);
    });
    return s;
  }
  function sortNote(list) {
    var dated = 0;
    for (var i = 0; i < list.length; i++) if (list[i].a) dated++;
    var p = el('p', 'sec-n');
    p.style.padding = '10px 0 0';
    p.textContent = 'Newest first for the ' + fmt(dated) + ' entries that carry a date. The other ' + fmt(list.length - dated) + ' have none in the source and follow alphabetically.';
    return p;
  }

  function viewSearch(term) {
    var q = (term || '').trim();
    S.q = q;
    var all = q ? search(q) : [];
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Search', q ? 'Results' : 'Search', q ? fmt(all.length) + ' matches for “' + q + '”' : 'Type to search every resource.', null));

    var bar = el('div', 'pbar');
    bar.appendChild(sortSeg());
    var n = el('p', 'result-n'); n.innerHTML = '<b>' + fmt(all.length) + '</b> results';
    bar.appendChild(n);
    f.appendChild(bar);

    if (q && all.length) {
      var counts = Object.create(null);
      all.forEach(function (s) { s.c.forEach(function (c) { counts[c] = (counts[c] || 0) + 1; }); });
      var top = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; }).slice(0, 7);
      var chips = el('div', 'chips'); chips.style.margin = '16px 0 8px';
      var allChip = el('button', 'chip' + (S.filter === -1 ? ' is-on' : ''), 'All categories');
      allChip.addEventListener('click', function () { S.filter = -1; route(); });
      chips.appendChild(allChip);
      top.forEach(function (c) {
        var b = el('button', 'chip' + (S.filter === +c ? ' is-on' : ''), S.cats[c].name + ' ' + counts[c]);
        b.addEventListener('click', function () { S.filter = (+c === S.filter) ? -1 : +c; route(); });
        chips.appendChild(b);
      });
      f.appendChild(chips);
    }

    var list = S.filter > -1 ? all.filter(function (s) { return s.c.indexOf(S.filter) > -1; }) : all;
    if (S.sort !== 'rel') sortSites(list, S.sort);
    if (S.sort === 'new') f.appendChild(sortNote(list));

    if (!q) {
      var e = el('div', 'empty');
      e.appendChild(el('h3', null, 'Search the whole index'));
      e.appendChild(el('p', null, 'Press ' + shortcutLabel() + ' anywhere, or start with one of these.'));
      var ch = el('div', 'chips');
      popularTerms().forEach(function (t) { var a = el('a', 'chip', t); a.href = '#/q/' + encodeURIComponent(t); ch.appendChild(a); });
      e.appendChild(ch); f.appendChild(e);
    } else if (!list.length) {
      var e2 = el('div', 'empty');
      e2.appendChild(el('h3', null, 'Nothing matches “' + q + '”'));
      e2.appendChild(el('p', null, 'Try a shorter word, or one of these.'));
      var ch2 = el('div', 'chips');
      popularTerms().slice(0, 6).forEach(function (t) { var a = el('a', 'chip', t); a.href = '#/q/' + encodeURIComponent(t); ch2.appendChild(a); });
      e2.appendChild(ch2); f.appendChild(e2);
    } else {
      var sec = el('section'); sec.style.paddingTop = '12px';
      var rows = el('div', 'rows');
      var limit = Math.min(list.length, 150);
      for (var i = 0; i < limit; i++) rows.appendChild(rrow(list[i], q.toLowerCase(), true));
      sec.appendChild(rows);
      if (list.length > limit) {
        var more = el('button', 'btn', 'Show more');
        more.style.marginTop = '24px';
        more.addEventListener('click', function () {
          var end = Math.min(limit + 300, list.length);
          for (var k = limit; k < end; k++) rows.appendChild(rrow(list[k], q.toLowerCase(), true));
          limit = end; if (limit >= list.length) more.remove();
        });
        sec.appendChild(more);
      }
      f.appendChild(sec);
    }
    main.textContent = ''; main.appendChild(f);
    document.title = q ? ('“' + q + '” · AKRAM / INDEX') : 'Search · AKRAM / INDEX';
  }

  function viewCollections() {
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Collections', 'Collections', 'Groups built from real categories, for a job rather than a folder.', null));
    var sec = el('section'); sec.style.paddingTop = '24px';
    var g = el('div', 'colgrid');
    COLLECTIONS.forEach(function (c, i) {
      var a = el('a', 'colcard'); a.href = '#/col/' + c.slug;
      a.appendChild(el('span', 'colcard-n', pad(i + 1)));
      a.appendChild(el('h3', 'colcard-t', c.t));
      a.appendChild(el('p', 'colcard-d', c.d));
      a.appendChild(el('span', 'colcard-c', fmt(collectionSites(c).length) + ' resources'));
      g.appendChild(a);
    });
    sec.appendChild(g); f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = 'Collections · AKRAM / INDEX';
  }

  function viewCollection(slug) {
    var col = collectionBySlug(slug);
    if (!col) { viewNotFound(); return; }
    var list = collectionSites(col);
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Collection', col.t, col.d + ' ' + fmt(list.length) + ' resources from ' + col.cats.length + ' categories.', null));
    var sec = el('section'); sec.style.paddingTop = '12px';
    var rows = el('div', 'rows');
    var limit = Math.min(list.length, 200);
    for (var i = 0; i < limit; i++) rows.appendChild(rrow(list[i], '', true));
    sec.appendChild(rows);
    if (list.length > limit) {
      var more = el('button', 'btn', 'Show more'); more.style.marginTop = '24px';
      more.addEventListener('click', function () {
        var end = Math.min(limit + 400, list.length);
        for (var k = limit; k < end; k++) rows.appendChild(rrow(list[k], '', true));
        limit = end; if (limit >= list.length) more.remove();
      });
      sec.appendChild(more);
    }
    f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = col.t + ' · AKRAM / INDEX';
  }

  function viewRecent() {
    var dated = S.sites.filter(function (s) { return s.a; }).sort(function (a, b) { return b.a.localeCompare(a.a); });
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Recently Added', 'Recently added', fmt(dated.length) + ' entries carry a date. The other ' + fmt(S.sites.length - dated.length) + ' have none in the source, so they are not shown here.', null));
    var sec = el('section'); sec.style.paddingTop = '12px';
    var rows = el('div', 'rows');
    var limit = Math.min(dated.length, 200);
    for (var i = 0; i < limit; i++) rows.appendChild(rrow(dated[i], '', true));
    sec.appendChild(rows);
    if (dated.length > limit) {
      var more = el('button', 'btn', 'Show more'); more.style.marginTop = '24px';
      more.addEventListener('click', function () {
        var end = Math.min(limit + 400, dated.length);
        for (var k = limit; k < end; k++) rows.appendChild(rrow(dated[k], '', true));
        limit = end; if (limit >= dated.length) more.remove();
      });
      sec.appendChild(more);
    }
    f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = 'Recently added · AKRAM / INDEX';
  }

  function viewFavorites() {
    var list = Array.from(S.favs).map(function (i) { return S.sites[+i]; }).filter(Boolean);
    var f = document.createDocumentFragment();
    f.appendChild(pageHead('Favorites', 'Favorites', list.length ? fmt(list.length) + ' saved on this device.' : 'Nothing saved yet. The star on any resource keeps it here.', null));
    var sec = el('section'); sec.style.paddingTop = '12px';
    if (!list.length) {
      var e = el('div', 'empty');
      e.appendChild(el('h3', null, 'No favorites yet'));
      e.appendChild(el('p', null, 'Tap the star on any resource. Saved locally in this browser, not on an account.'));
      var a = el('a', 'btn'); a.href = '#/categories'; a.textContent = 'Browse categories'; a.style.marginTop = '18px';
      e.appendChild(a); sec.appendChild(e);
    } else {
      var rows = el('div', 'rows');
      list.forEach(function (s) { rows.appendChild(rrow(s, '', true)); });
      sec.appendChild(rows);
    }
    f.appendChild(sec);
    main.textContent = ''; main.appendChild(f);
    document.title = 'Favorites · AKRAM / INDEX';
  }

  function viewNotFound() {
    main.textContent = '';
    var e = el('div', 'empty');
    e.appendChild(el('h3', null, 'That page does not exist'));
    var a = el('a', 'btn', 'Back to the index'); a.href = '#/'; e.appendChild(a);
    main.appendChild(e);
  }

  /* ---------------- drawer ---------------- */
  var drawer = $('#drawer'), drawerBody = $('#drawerBody'), lastHash = '#/';
  function openDrawer(s) {
    pushRecent(s.i);
    if (location.hash.indexOf('#/r/') !== 0) lastHash = location.hash || '#/';
    try { history.replaceState(null, '', '#/r/' + s.i); } catch (e) {}
    drawerBody.textContent = '';
    var top = el('div', 'dw-top');
    top.appendChild(el('span', 'mono-tile', mono(s.n)));
    var tt = el('div');
    tt.appendChild(el('p', 'dw-k', S.cats[s.c[0]] ? S.cats[s.c[0]].name : 'Resource'));
    tt.appendChild(el('h2', 'dw-t', s.n)); tt.lastChild.id = 'drawerTitle';
    top.appendChild(tt);
    drawerBody.appendChild(top);

    var d = el('p', 'dw-d', s.d || 'The source gives no description for this one.');
    drawerBody.appendChild(d);

    var act = el('div', 'dw-actions');
    var open = el('a', 'btn btn-primary');
    open.href = s.u; open.target = '_blank'; open.rel = 'noopener noreferrer';
    open.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 13L13 3M5.5 3H13v7.5"/></svg> Open site';
    act.appendChild(open);
    var fav = el('button', 'btn' + (isFav(s.i) ? ' is-on' : ''));
    fav.textContent = isFav(s.i) ? 'Saved' : 'Save';
    fav.addEventListener('click', function () {
      toggleFav(s.i);
      fav.textContent = isFav(s.i) ? 'Saved' : 'Save';
      fav.classList.toggle('is-on', isFav(s.i));
    });
    act.appendChild(fav);
    drawerBody.appendChild(act);

    var dl = el('dl', 'dw-meta');
    function pair(k, v) { var w = el('div'); w.appendChild(el('dt', null, k)); w.appendChild(el('dd', null, v)); dl.appendChild(w); }
    pair('Domain', s.dom);
    pair('Categories', s.c.map(function (c) { return S.cats[c].name; }).join(', '));
    if (s.a) pair('Added', s.a);
    drawerBody.appendChild(dl);

    var rel = S.sites.filter(function (x) { return x !== s && x.c.indexOf(s.c[0]) > -1; });
    rel.sort(function (a, b) { return a.n.localeCompare(b.n); });
    var pick = rel.filter(function (_, i) { return i % Math.max(1, Math.floor(rel.length / 6)) === 0; }).slice(0, 6);
    if (pick.length) {
      var box = el('div', 'dw-rel');
      box.appendChild(el('h3', null, 'More in ' + (S.cats[s.c[0]] ? S.cats[s.c[0]].name : 'this category')));
      pick.forEach(function (r) {
        var a = el('a'); a.href = '#';
        a.appendChild(el('span', 'mono-tile', mono(r.n)));
        a.appendChild(el('span', null, r.n));
        a.addEventListener('click', function (e) { e.preventDefault(); openDrawer(r); });
        box.appendChild(a);
      });
      drawerBody.appendChild(box);
    }
    drawer.hidden = false;
    document.body.style.overflow = 'hidden';
  }
  function closeDrawer() {
    drawer.hidden = true; document.body.style.overflow = '';
    if (location.hash.indexOf('#/r/') === 0) { try { history.replaceState(null, '', lastHash); } catch (e) {} }
  }

  /* ---------------- palette ---------------- */
  var palette = $('#palette'), pInput = $('#paletteInput'), pBody = $('#paletteBody');
  function shortcutLabel() { return /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘K' : 'Ctrl K'; }
  function openPalette(prefill) {
    S.pal.open = true; palette.hidden = false; document.body.style.overflow = 'hidden';
    pInput.value = prefill || '';
    renderPalette();
    setTimeout(function () { pInput.focus(); }, 30);
  }
  function closePalette() { S.pal.open = false; palette.hidden = true; document.body.style.overflow = ''; }
  function renderPalette() {
    var q = pInput.value.trim();
    pBody.textContent = '';
    if (!q) {
      if (S.history.length) {
        pBody.appendChild(el('p', 'pgroup', 'Recent searches'));
        S.history.slice(0, 5).forEach(function (h) {
          var it = el('div', 'pitem');
          it.appendChild(el('span', 'pitem-t', h));
          it.addEventListener('click', function () { pInput.value = h; renderPalette(); pInput.focus(); });
          pBody.appendChild(it);
        });
      }
      pBody.appendChild(el('p', 'pgroup', 'Try'));
      popularTerms().forEach(function (t) {
        var it = el('div', 'pitem');
        it.appendChild(el('span', 'pitem-t', t));
        it.addEventListener('click', function () { pInput.value = t; renderPalette(); pInput.focus(); });
        pBody.appendChild(it);
      });
      S.pal.list = [];
      return;
    }
    var res = search(q, 30);
    S.pal.list = res; S.pal.cur = 0;
    if (!res.length) {
      pBody.appendChild(el('p', 'pgroup', 'No matches'));
      var e = el('div', 'pitem'); e.appendChild(el('span', 'pitem-t', 'Nothing for “' + q + '”. Try a shorter word.'));
      pBody.appendChild(e); return;
    }
    pBody.appendChild(el('p', 'pgroup', fmt(res.length) + (res.length === 30 ? '+' : '') + ' results'));
    res.forEach(function (s, i) {
      var it = el('div', 'pitem' + (i === 0 ? ' is-cur' : ''));
      it.appendChild(el('span', 'mono-tile', mono(s.n)));
      var t = el('span', 'pitem-t'); mark(t, s.n, q.toLowerCase()); it.appendChild(t);
      it.appendChild(el('span', 'pitem-d', S.cats[s.c[0]] ? S.cats[s.c[0]].name : ''));
      it.addEventListener('mouseenter', function () { setPalCur(i); });
      it.addEventListener('click', function () { openPalItem(i, false); });
      pBody.appendChild(it);
    });
  }
  function setPalCur(i) {
    var items = $$('.pitem', pBody);
    var real = items.filter(function (x) { return x.querySelector('.mono-tile'); });
    real.forEach(function (x) { x.classList.remove('is-cur'); });
    if (real[i]) { real[i].classList.add('is-cur'); real[i].scrollIntoView({ block: 'nearest' }); }
    S.pal.cur = i;
  }
  function openPalItem(i, details) {
    var s = S.pal.list[i];
    if (!s) return;
    pushHistory(pInput.value);
    closePalette();
    if (details) openDrawer(s);
    else { pushRecent(s.i); window.open(s.u, '_blank', 'noopener'); }
  }

  /* ---------------- router ---------------- */
  function route() {
    var h = location.hash.replace(/^#\/?/, '');
    var parts = h.split('/');
    $$('.nav-links a').forEach(function (a) { a.classList.remove('is-on'); });
    var navKey = '';
    if (!h || h === 'all') { viewHome(); navKey = 'home'; }
    else if (parts[0] === 'c' && parts[1]) { viewCategory(parts[1]); navKey = 'categories'; }
    else if (parts[0] === 'q') { viewSearch(decodeURIComponent(parts.slice(1).join('/') || '')); }
    else if (parts[0] === 'categories') { viewCategories(); navKey = 'categories'; }
    else if (parts[0] === 'collections') { viewCollections(); navKey = 'collections'; }
    else if (parts[0] === 'col' && parts[1]) { viewCollection(parts[1]); navKey = 'collections'; }
    else if (parts[0] === 'recent') { viewRecent(); navKey = 'recent'; }
    else if (parts[0] === 'favorites') { viewFavorites(); navKey = 'favorites'; }
    else if (parts[0] === 'r' && parts[1] != null) {
      viewHome(); navKey = 'home';
      var target = S.sites[+parts[1]];
      if (target) { drawer.hidden = true; openDrawer(target); }
    }
    else viewNotFound();
    if (navKey) { var a = $('[data-nav="' + navKey + '"]'); if (a) a.classList.add('is-on'); }
    paintFavs();
    main.classList.remove('fade'); void main.offsetWidth; main.classList.add('fade');
    window.scrollTo(0, 0);
  }

  /* ---------------- events ---------------- */
  window.addEventListener('hashchange', route);
  $('#openSearch').addEventListener('click', function () { openPalette(); });
  $('#menuBtn').addEventListener('click', function () {
    var m = $('#mobileMenu'); var open = m.hidden;
    m.hidden = !open; this.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  $('#mobileMenu').addEventListener('click', function (e) { if (e.target.tagName === 'A') { $('#mobileMenu').hidden = true; } });
  pInput.addEventListener('input', function () { renderPalette(); });
  $('#allResults').addEventListener('click', function (e) {
    e.preventDefault();
    var q = pInput.value.trim();
    if (!q) return;
    pushHistory(q);
    closePalette();
    location.hash = '#/q/' + encodeURIComponent(q);
  });
  $$('[data-close]').forEach(function (b) {
    b.addEventListener('click', function () {
      if (!palette.hidden) closePalette();
      if (!drawer.hidden) closeDrawer();
    });
  });
  document.addEventListener('keydown', function (e) {
    var tag = (document.activeElement && document.activeElement.tagName) || '';
    var typing = tag === 'INPUT' || tag === 'TEXTAREA';
    if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) { e.preventDefault(); openPalette(); return; }
    if (e.key === '/' && !typing && palette.hidden && drawer.hidden) { e.preventDefault(); openPalette(); return; }
    if (e.key === 'Escape') {
      if (!palette.hidden) closePalette();
      else if (!drawer.hidden) closeDrawer();
      return;
    }
    if (!palette.hidden) {
      if (e.key === 'ArrowDown') { e.preventDefault(); if (S.pal.list.length) setPalCur(Math.min(S.pal.cur + 1, S.pal.list.length - 1)); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); if (S.pal.list.length) setPalCur(Math.max(S.pal.cur - 1, 0)); }
      else if (e.key === 'Enter') {
        e.preventDefault();
        if (S.pal.list.length) { if (e.altKey) openPalItem(S.pal.cur, true); else openPalItem(S.pal.cur, false); }
        else { $('#allResults').click(); }
      }
    }
  });

  /* ---------------- boot ---------------- */
  fetch('sites.json').then(function (r) { return r.json(); }).then(function (d) {
    S.data = d; S.cats = d.categories; S.sites = d.sites;
    S.favs = new Set(load('ai.favs', []));
    S.recent = load('ai.recent', []);
    S.history = load('ai.history', []);
    buildIndex();
    $('#footCount').textContent = fmt(S.sites.length) + ' resources · ' + S.cats.length + ' categories';
    $('#kbd').textContent = shortcutLabel();
    $('.palette-head input').setAttribute('placeholder', 'Search ' + fmt(S.sites.length) + ' resources…');
    route();
    paintFavs();
  }).catch(function (err) {
    main.textContent = '';
    var e = el('div', 'empty');
    e.appendChild(el('h3', null, 'The index could not load'));
    e.appendChild(el('p', null, 'sites.json did not load. Reload the page.'));
    main.appendChild(e);
    console.error(err);
  });
})();
