(function () {
  'use strict';

  var PAGE = 80;
  var $ = function (s) { return document.querySelector(s); };
  var el = function (t, c) { var n = document.createElement(t); if (c) n.className = c; return n; };

  var rail = $('#rail'), list = $('#list'), empty = $('#empty'), sentinel = $('#sentinel');
  var titleEl = $('#title'), kickerEl = $('#kicker'), numEl = $('#num'), numLbl = $('#num-l');
  var input = $('#q'), hint = $('#hint');

  var DATA = null, CATS = [], SITES = [];
  var state = { cat: -1, q: '', sort: 'az', cur: -1 };
  var rows = [], shown = 0, io = null, tween = null;

  /* ---------- helpers ---------- */
  function monogram(name) {
    var clean = name.replace(/[^0-9A-Za-z\u00C0-\u024F ]/g, ' ').trim();
    var parts = clean.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    var w = parts[0] || name;
    return w.slice(0, 2).toUpperCase();
  }
  function domain(u) {
    try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; }
  }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function fmt(n) { return n.toLocaleString('en-US'); }

  function setCount(n) {
    if (tween) cancelAnimationFrame(tween);
    var from = parseInt(numEl.textContent.replace(/[^0-9]/g, ''), 10) || 0;
    var start = performance.now(), dur = 380;
    numLbl.textContent = n === 1 ? 'site' : 'sites';
    if (Math.abs(n - from) > 4000 || window.matchMedia('(prefers-reduced-motion:reduce)').matches) {
      numEl.textContent = fmt(n); return;
    }
    (function step(t) {
      var k = Math.min(1, (t - start) / dur);
      var e = 1 - Math.pow(1 - k, 3);
      numEl.textContent = fmt(Math.round(from + (n - from) * e));
      if (k < 1) tween = requestAnimationFrame(step);
    })(start);
  }

  /* ---------- search ---------- */
  function score(s, q) {
    var n = s.n.toLowerCase(), d = s.d.toLowerCase(), h = s.h;
    if (n === q) return 1000;
    if (n.indexOf(q) === 0) return 800;
    var i = n.indexOf(q);
    if (i > -1) return 600 - Math.min(i, 60);
    if (h.indexOf(q) > -1) return 420 - Math.min(h.indexOf(q), 60);
    if (d.indexOf(q) > -1) return 200 - Math.min(d.indexOf(q), 100);
    return -1;
  }

  /* ---------- filtering ---------- */
  function compute() {
    var q = state.q.trim().toLowerCase();
    var out = [], i, s;
    if (q) {
      for (i = 0; i < SITES.length; i++) {
        s = SITES[i];
        var sc = score(s, q);
        if (sc > -1) { s._s = sc; out.push(s); }
      }
      out.sort(function (a, b) { return b._s - a._s || a.n.localeCompare(b.n); });
    } else if (state.cat < 0) {
      out = SITES.slice();
      sortRows(out);
    } else {
      for (i = 0; i < SITES.length; i++) if (SITES[i].c.indexOf(state.cat) > -1) out.push(SITES[i]);
      sortRows(out);
    }
    return out;
  }
  function sortRows(a) {
    if (state.sort === 'rank') {
      a.sort(function (x, y) { return (x.r || 1e9) - (y.r || 1e9) || x.n.localeCompare(y.n); });
    } else if (state.sort === 'new') {
      a.sort(function (x, y) { return (y.a || '').localeCompare(x.a || '') || x.n.localeCompare(y.n); });
    } else {
      a.sort(function (x, y) { return x.n.localeCompare(y.n); });
    }
  }

  /* ---------- rendering ---------- */
  function highlight(node, text, q) {
    if (!q) { node.textContent = text; return; }
    var low = text.toLowerCase(), at = low.indexOf(q), from = 0;
    if (at < 0) { node.textContent = text; return; }
    while (at > -1) {
      if (at > from) node.appendChild(document.createTextNode(text.slice(from, at)));
      var m = el('mark'); m.textContent = text.slice(at, at + q.length);
      node.appendChild(m);
      from = at + q.length;
      at = low.indexOf(q, from);
    }
    if (from < text.length) node.appendChild(document.createTextNode(text.slice(from)));
  }

  function makeRow(s, i, q, global) {
    var li = el('li', 'row');
    li.style.setProperty('--d', Math.min(i, 16) * 11 + 'ms');
    var a = el('a');
    a.href = s.u; a.target = '_blank'; a.rel = 'noopener noreferrer';
    a.title = s.n + ' · ' + domain(s.u);

    var mg = el('span', 'mono'); mg.textContent = monogram(s.n); mg.setAttribute('aria-hidden', 'true');

    var body = el('span', 'body');
    var nm = el('span', 'nm'); highlight(nm, s.n, q);
    body.appendChild(nm);
    if (s.d) { var ds = el('span', 'ds'); highlight(ds, s.d, q); body.appendChild(ds); }

    var chip = el('span', 'chip');
    if (global && s.c.length) { chip.textContent = CATS[s.c[0]].name; }
    else { chip.hidden = true; chip.setAttribute('aria-hidden', 'true'); }

    var dm = el('span', 'dom'); dm.textContent = domain(s.u);

    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'arw'); svg.setAttribute('viewBox', '0 0 12 12');
    var p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', 'M2.5 9.5L9.5 2.5M4 2.5h5.5V8');
    svg.appendChild(p);

    a.appendChild(mg); a.appendChild(body); a.appendChild(chip); a.appendChild(dm); a.appendChild(svg);
    li.appendChild(a);
    return li;
  }

  function paint() {
    if (!state.q.trim() && state.cat < 0) { landing(); return; }
    rows = compute();
    shown = 0;
    list.textContent = '';
    state.cur = -1;
    var q = state.q.trim().toLowerCase();
    var global = !!q || state.cat < 0;
    setCount(rows.length);
    empty.hidden = rows.length > 0;
    if (!rows.length) { sentinel.hidden = true; return; }
    more(q, global);
  }

  function more(q, global) {
    var frag = document.createDocumentFragment();
    var end = Math.min(shown + PAGE, rows.length);
    for (var i = shown; i < end; i++) frag.appendChild(makeRow(rows[i], i - shown, q, global));
    list.appendChild(frag);
    shown = end;
    sentinel.hidden = shown >= rows.length;
    var added = list.querySelectorAll('.row:not(.in)');
    requestAnimationFrame(function () {
      for (var j = 0; j < added.length; j++) added[j].classList.add('in');
    });
    if (io) io.disconnect();
    if (shown < rows.length) {
      io = new IntersectionObserver(function (ents) {
        if (ents[0].isIntersecting) { io.disconnect(); more(q, global); }
      }, { rootMargin: '600px 0px' });
      io.observe(sentinel);
    }
  }


  /* ---------- landing: the index page ---------- */
  function samples(catIndex) {
    var pool = [], i;
    for (i = 0; i < SITES.length; i++) if (SITES[i].c.indexOf(catIndex) > -1) pool.push(SITES[i].n);
    pool.sort(function (a, b) { return a.localeCompare(b); });
    if (pool.length <= 3) return pool;
    var picks = [], step = pool.length / 3;
    for (i = 0; i < 3; i++) picks.push(pool[Math.floor(i * step + step / 2)]);
    return picks;
  }
  function landing() {
    rows = []; shown = 0; state.cur = -1;
    list.textContent = ''; list.setAttribute('aria-busy','false');
    empty.hidden = true;
    sentinel.hidden = true;
    setCount(SITES.length);
    var frag = document.createDocumentFragment();
    CATS.forEach(function (c, i) {
      var li = el('li', 'crow');
      li.style.setProperty('--d', Math.min(i, 22) * 16 + 'ms');
      var a = el('a');
      a.href = '#/c/' + c.id;
      a.dataset.cat = i;

      var no = el('span', 'crow-n'); no.textContent = pad(i + 1);
      var nm = el('span', 'crow-t'); nm.textContent = c.name;
      var ct = el('span', 'crow-c'); ct.textContent = fmt(c.n);
      var sm = el('span', 'crow-s');
      sm.textContent = samples(i).join('  ·  ');
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('class', 'arw'); svg.setAttribute('viewBox', '0 0 12 12');
      var pp = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      pp.setAttribute('d', 'M2.5 9.5L9.5 2.5M4 2.5h5.5V8');
      svg.appendChild(pp);

      a.appendChild(no); a.appendChild(nm); a.appendChild(ct); a.appendChild(sm); a.appendChild(svg);
      li.appendChild(a);
      frag.appendChild(li);
    });
    list.appendChild(frag);
    var added = list.querySelectorAll('.crow');
    requestAnimationFrame(function () {
      for (var j = 0; j < added.length; j++) added[j].classList.add('in');
    });
  }

  /* ---------- header ---------- */
  function paintHead() {
    var q = state.q.trim();
    if (q) {
      kickerEl.innerHTML = '<b>SEARCH</b> &middot; all ' + CATS.length + ' categories';
      titleEl.textContent = 'Results';
    } else if (state.cat < 0) {
      kickerEl.innerHTML = '<b>INDEX</b> &middot; ' + CATS.length + ' categories';
      titleEl.textContent = 'Everything';
    } else {
      kickerEl.innerHTML = '<b>' + pad(state.cat + 1) + '</b> / ' + CATS.length;
      titleEl.textContent = CATS[state.cat].name;
    }
    titleEl.classList.remove('wipe');
    void titleEl.offsetWidth;
    titleEl.classList.add('wipe');
    var on = state.cat;
    var btns = rail.querySelectorAll('.cat');
    for (var i = 0; i < btns.length; i++) {
      var active = !q && parseInt(btns[i].dataset.cat, 10) === on;
      btns[i].classList.toggle('is-on', active);
      btns[i].setAttribute('aria-current', active ? 'true' : 'false');
    }
    document.body.classList.toggle('is-landing', !q && state.cat < 0);
    document.body.classList.toggle('is-search', !!q);
    var act = rail.querySelector('.cat.is-on');
    if (act && rail.scrollWidth > rail.clientWidth) {
      var want = act.offsetLeft - 14;
      if (Math.abs(rail.scrollLeft - want) > 40) rail.scrollTo({ left: want, behavior: 'smooth' });
    }
    document.title = q ? 'Search · Index' : (state.cat < 0 ? 'Index · design resources' : CATS[state.cat].name + ' · Index');
  }

  /* ---------- routing ---------- */
  var quiet = false;
  function readHash() {
    var h = location.hash.replace(/^#\/?/, '');
    if (h.indexOf('search/') === 0) {
      state.q = decodeURIComponent(h.slice(7)); input.value = state.q;
      state.cat = -1;
    } else if (h.indexOf('c/') === 0) {
      var id = h.slice(2), i = CATS.findIndex(function (c) { return c.id === id; });
      state.cat = i; state.q = ''; input.value = '';
    } else { state.cat = -1; state.q = ''; input.value = ''; }
  }
  function writeHash() {
    if (quiet) { quiet = false; return; }
    var h = state.q.trim() ? '#/search/' + encodeURIComponent(state.q.trim())
      : (state.cat < 0 ? '#/all' : '#/c/' + CATS[state.cat].id);
    if (location.hash !== h) history.replaceState(null, '', h);
  }
  var whTimer = null;
  function queueHash() { clearTimeout(whTimer); whTimer = setTimeout(writeHash, 220); }

  /* ---------- keyboard ---------- */
  function focusRow(i) {
    var items = list.querySelectorAll('.row');
    if (!items.length) return;
    if (state.cur > -1 && items[state.cur]) items[state.cur].classList.remove('is-cur');
    state.cur = Math.max(0, Math.min(i, items.length - 1));
    var it = items[state.cur];
    it.classList.add('is-cur');
    it.scrollIntoView({ block: 'nearest' });
    var link = it.querySelector('a');
    if (link) link.focus({ preventScroll: true });
  }
  document.addEventListener('keydown', function (e) {
    var inInput = document.activeElement === input;
    if (e.key === '/' && !inInput && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault(); input.focus(); input.select(); return;
    }
    if (e.key === 'Escape') {
      if (inInput && input.value) { input.value = ''; onQuery(''); }
      else if (inInput) { input.blur(); }
      else if (state.cur > -1) {
        var c = list.querySelectorAll('.row')[state.cur];
        if (c) c.classList.remove('is-cur');
        state.cur = -1;
      }
      return;
    }
    if (e.key === 'ArrowDown') {
      if (inInput || state.cur > -1) { e.preventDefault(); focusRow(state.cur + 1); }
      return;
    }
    if (e.key === 'ArrowUp') {
      if (state.cur > 0) { e.preventDefault(); focusRow(state.cur - 1); }
      return;
    }
  });

  /* ---------- events ---------- */
  var qTimer = null;
  function onQuery(v) {
    state.q = v;
    paintHead(); paint(); queueHash();
  }
  input.addEventListener('input', function () {
    clearTimeout(qTimer);
    var v = input.value;
    qTimer = setTimeout(function () { onQuery(v); }, 70);
  });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && state.cur > -1) {
      var it = list.querySelectorAll('.row')[state.cur];
      var a = it && it.querySelector('a');
      if (a) { e.preventDefault(); window.open(a.href, '_blank', 'noopener'); }
    }
  });

  list.addEventListener('click', function (e) {
    var a = e.target.closest('.crow a');
    if (!a) return;
    e.preventDefault();
    state.cat = parseInt(a.dataset.cat, 10);
    state.q = ''; input.value = '';
    paintHead(); paint(); writeHash();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  rail.addEventListener('click', function (e) {
    var b = e.target.closest('.cat');
    if (!b) return;
    e.preventDefault();
    state.cat = parseInt(b.dataset.cat, 10);
    state.q = ''; input.value = '';
    paintHead(); paint(); writeHash();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  document.querySelectorAll('.seg-b').forEach(function (b) {
    b.addEventListener('click', function () {
      if (b.classList.contains('is-on')) return;
      document.querySelectorAll('.seg-b').forEach(function (x) { x.classList.remove('is-on'); });
      b.classList.add('is-on');
      state.sort = b.dataset.sort;
      paint();
    });
  });

  $('#shuffle').addEventListener('click', function () {
    var pool = compute();
    if (!pool.length) return;
    var s = pool[Math.floor(Math.random() * pool.length)];
    window.open(s.u, '_blank', 'noopener');
  });

  window.addEventListener('hashchange', function () {
    quiet = true;
    readHash(); paintHead(); paint();
  });

  var mx = 0, my = 0, mraf = null;
  window.addEventListener('mousemove', function (e) {
    mx = e.clientX; my = e.clientY;
    if (mraf) return;
    mraf = requestAnimationFrame(function () {
      mraf = null;
      document.documentElement.style.setProperty('--mx', mx + 'px');
      document.documentElement.style.setProperty('--my', my + 'px');
    });
  }, { passive: true });

  /* ---------- boot ---------- */
  fetch('sites.json?v=20261220a').then(function (r) { return r.json(); }).then(function (d) {
    DATA = d; CATS = d.categories; SITES = d.sites;
    for (var i = 0; i < SITES.length; i++) SITES[i].h = domain(SITES[i].u).toLowerCase();

    var frag = document.createDocumentFragment();
    var all = el('button', 'cat');
    all.dataset.cat = '-1'; all.type = 'button';
    all.innerHTML = '<span class="cat-t">All resources</span><span class="cat-n">' + fmt(SITES.length) + '</span>';
    frag.appendChild(all);
    var sep = el('div', 'cat-sep'); frag.appendChild(sep);
    var h = el('p', 'rail-h'); h.textContent = 'Categories';
    frag.appendChild(h);
    CATS.forEach(function (c, i) {
      var b = el('button', 'cat');
      b.dataset.cat = i; b.type = 'button';
      var t = el('span', 'cat-t'); t.textContent = c.name;
      var n = el('span', 'cat-n'); n.textContent = fmt(c.n);
      b.appendChild(t); b.appendChild(n);
      frag.appendChild(b);
    });
    rail.textContent = '';
    rail.appendChild(frag);

    $('#foot-n').textContent = fmt(SITES.length);
    $('#foot-c').textContent = CATS.length;

    readHash();
    paintHead();
    paint();
    hint.textContent = '/';
  }).catch(function (err) {
    titleEl.textContent = 'Could not load';
    kickerEl.textContent = 'data/sites.json failed to load';
    console.error(err);
  });
})();
