(function () {
  'use strict';

  var PAGE = 80;
  var $ = function (s) { return document.querySelector(s); };
  var el = function (t, c) { var n = document.createElement(t); if (c) n.className = c; return n; };

  /* Base URL for data files and generated pages: the directory app.js was served
     from, so the same code works at /, at /c/<slug>/ and on a site page. */
  var _scriptEl = document.querySelector('script[src*="app.js"]');
  var DATA_BASE = _scriptEl ? _scriptEl.getAttribute('src').replace(/app\.js(\?.*)?$/, '') : '';
  var _srcMeta = document.querySelector('meta[name="sites-src"]');

  var rail = $('#rail'), list = $('#list'), empty = $('#empty'), sentinel = $('#sentinel');
  var titleEl = $('#title'), kickerEl = $('#kicker'), numEl = $('#num'), numLbl = $('#num-l');
  var input = $('#q'), hint = $('#hint');

  var DATA = null, CATS = [], SITES = [], ORD = [], SEQ = [], PRICING = null;
  var state = { cat: -1, q: '', sort: 'az', cur: -1, lang: 'en', theme: 'dark', price: 'all', oss: false };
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
  /* The slug the build gives a site page: the host, then a stable 32-bit hash of
     the exact URL. The generator and this file must agree, or a row links nowhere. */
  function h32(str) {
    var bytes = new TextEncoder().encode(str), h = 2166136261;
    for (var i = 0; i < bytes.length; i++) { h ^= bytes[i]; h = Math.imul(h, 16777619) >>> 0; }
    return ('0000000' + h.toString(16)).slice(-8);
  }
  function slugOf(u, name) {
    var base = domain(u).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'site';
    /* the name is part of the hash: two entries can share a URL and still need
       a page each */
    return base + '-' + h32(u + '\n' + (name || ''));
  }
  function siteHref(u, name) { return DATA_BASE + 's/' + slugOf(u, name) + '/'; }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function fmt(n) { return n.toLocaleString('en-US'); }

  function setCount(n) {
    if (tween) cancelAnimationFrame(tween);
    var from = parseInt(numEl.textContent.replace(/[^0-9]/g, ''), 10) || 0;
    var start = performance.now(), dur = 380;
    numLbl.textContent = t('sites');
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

  /* ---------- search: multi-word, typo tolerant, synonym aware ---------- */
  var SYN = {
    icon: ['icon'], icons: ['icon'], glyph: ['icon'], glyphs: ['icon'], iconography: ['icon'],
    font: ['typography', 'font'], fonts: ['typography', 'font'], typeface: ['typography', 'font'],
    typefaces: ['typography', 'font'], type: ['typography'], typography: ['typography'],
    mockup: ['mockup'], mockups: ['mockup'], mock: ['mockup'],
    gradient: ['gradient'], gradients: ['gradient'],
    illustration: ['illustration'], illustrations: ['illustration'], drawing: ['illustration'],
    drawings: ['illustration'], artwork: ['illustration'], vector: ['illustration'],
    photo: ['photo', 'stock photos'], photos: ['photo', 'stock photos'], photography: ['photo', 'stock photos'],
    picture: ['photo'], pictures: ['photo'], image: ['image'], images: ['image'],
    video: ['video', 'stock videos'], videos: ['video', 'stock videos'], footage: ['video'],
    color: ['color'], colors: ['color'], colour: ['color'], colours: ['color'],
    palette: ['color', 'palette'], palettes: ['color', 'palette'], swatch: ['color'], swatches: ['color'],
    ai: ['ai'], gpt: ['ai'], generated: ['ai', 'generator'], generator: ['generator'], generators: ['generator'],
    free: ['free'], gratis: ['free'], libre: ['free'],
    kit: ['kit', 'ui kits'], kits: ['kit', 'ui kits'], uikit: ['ui kits'], uikits: ['ui kits'],
    wireframe: ['wireframe'], wireframes: ['wireframe'],
    prototype: ['prototyping', 'prototype'], prototyping: ['prototyping', 'prototype'],
    animation: ['animation'], animations: ['animation'], animated: ['animation'],
    sound: ['sound'], audio: ['sound'], music: ['sound'], podcast: ['podcast'], podcasts: ['podcast'],
    logo: ['logo'], logos: ['logo'], branding: ['logo', 'brand'],
    inspiration: ['inspiration'], ideas: ['inspiration'],
    design: ['design'], designer: ['design'], designers: ['design'],
    tool: ['tool', 'tools'], tools: ['tool', 'tools'],
    template: ['template'], templates: ['template'],
    photo3d: ['3d'], three: ['3d'], '3d': ['3d'], render: ['3d'], renders: ['3d'],
    avatar: ['avatar'], avatars: ['avatar'],
    background: ['background'], backgrounds: ['background'],
    remove: ['remove', 'removal'], removal: ['removal'],
    accessibility: ['accessibility'], a11y: ['accessibility'],
    job: ['job', 'job boards'], jobs: ['job', 'job boards'], hiring: ['job', 'job boards'],
    handoff: ['handoff'], slack: ['collaboration'], collaboration: ['collaboration'],
    notion: ['notion'], figma: ['figma'], plugin: ['figma', 'plugin'], plugins: ['figma', 'plugin'],
    social: ['social'], instagram: ['instagram'], twitter: ['social'], linkedin: ['social'],
    code: ['code'], coding: ['code'], developer: ['code'], dev: ['code'],
    presentation: ['presentation'], presentations: ['presentation'], slide: ['presentation'], slides: ['presentation'],
    copy: ['copy', 'copywriting'], text: ['text'], writing: ['copy', 'writing'],
    placeholder: ['placeholder'], lorem: ['placeholder', 'lorem'],
    ux: ['ux'], research: ['research'], testing: ['testing'],
    wireframing: ['wireframe'], flowchart: ['user flow', 'flow'], flow: ['user flow', 'flow'],
    product: ['product'], productivity: ['productivity'],
    placeholdertext: ['placeholder'], ipsum: ['placeholder', 'lorem'],
    monogram: ['monogram'], letter: ['letter'], lettering: ['lettering']
  };


  /* ---------- Arabic: the index's own words are English, the queries are not ----------
     A site carries no Arabic name or description, so an Arabic query could only ever
     reach the Arabic category names. These two pieces fix that: arNorm makes the
     spelling variants agree (أ/ا, ة/ه, ى/ي, diacritics, a leading ال), and AR_SYN
     points an Arabic word at the English words the data actually uses. */
  function arNorm(w) {
    if (!/[\u0600-\u06ff]/.test(w)) return w;
    w = w.replace(/[\u064b-\u0652\u0670\u0640]/g, '');      /* diacritics, tatweel */
    w = w.replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627');  /* alef forms -> alef */
    w = w.replace(/\u0629/g, '\u0647');                      /* teh marbuta -> heh */
    w = w.replace(/\u0649/g, '\u064a');                      /* alef maqsura -> yeh */
    w = w.replace(/[\u0624]/g, '\u0648').replace(/[\u0626]/g, '\u064a');
    if (w.length > 3 && w.indexOf('\u0627\u0644') === 0) w = w.slice(2);  /* leading al- */
    return w;
  }
  var AR_SYN = {
    '\u0634\u0639\u0627\u0631': ['logo', 'brand'], '\u0634\u0639\u0627\u0631\u0627\u062a': ['logo', 'brand'],
    '\u0644\u0648\u062c\u0648': ['logo'], '\u0647\u0648\u064a\u0647': ['brand', 'logo'],
    '\u062e\u0637': ['typography', 'font'], '\u062e\u0637\u0648\u0637': ['typography', 'font'],
    '\u062e\u0637\u0648\u0637\u0647': ['typography', 'font'], '\u0641\u0648\u0646\u062a': ['font', 'typography'],
    '\u0627\u064a\u0642\u0648\u0646': ['icon'], '\u0627\u064a\u0642\u0648\u0646\u0627\u062a': ['icon'],
    '\u0627\u064a\u0642\u0648\u0646\u0647': ['icon'], '\u0627\u064a\u0643\u0648\u0646': ['icon'],
    '\u0635\u0648\u0631': ['photo', 'image', 'stock photos'], '\u0635\u0648\u0631\u0647': ['photo', 'image'],
    '\u0627\u0644\u0648\u0627\u0646': ['color', 'palette'], '\u0644\u0648\u0646': ['color'],
    '\u062a\u0635\u0645\u064a\u0645': ['design'], '\u0645\u0635\u0645\u0645': ['design'], '\u062f\u064a\u0632\u0627\u064a\u0646': ['design'],
    '\u0642\u0627\u0644\u0628': ['template'], '\u0642\u0648\u0627\u0644\u0628': ['template'],
    '\u0648\u0627\u062c\u0647\u0627\u062a': ['ui kits', 'kit'], '\u0648\u0627\u062c\u0647\u0647': ['ui kits', 'kit'],
    '\u0631\u0633\u0648\u0645': ['illustration'], '\u0631\u0633\u0645': ['illustration'],
    '\u062d\u0631\u0643\u0647': ['animation'], '\u0627\u0646\u064a\u0645\u064a\u0634\u0646': ['animation'],
    '\u0630\u0643\u0627\u0621': ['ai'], '\u0627\u0635\u0637\u0646\u0627\u0639\u064a': ['ai'], '\u0627\u064a': ['ai'],
    '\u0645\u062c\u0627\u0646\u064a': ['free'], '\u0645\u062c\u0627\u0646\u064a\u0647': ['free'], '\u0645\u062c\u0627\u0646\u0627': ['free'],
    '\u0645\u062f\u0641\u0648\u0639': ['paid'],
    '\u0646\u0635': ['text', 'copy'], '\u0646\u0635\u0648\u0635': ['text', 'placeholder'],
    '\u0639\u0631\u0636': ['presentation'], '\u0639\u0631\u0648\u0636': ['presentation'],
    '\u0645\u062e\u0637\u0637': ['wireframe', 'flow'], '\u0645\u062e\u0637\u0637\u0627\u062a': ['wireframe'],
    '\u0627\u0628\u062d\u0627\u062b': ['research'], '\u0628\u062d\u062b': ['research'],
    '\u0648\u0638\u0627\u0626\u0641': ['job'], '\u0648\u0638\u064a\u0641\u0647': ['job'],
    '\u0645\u0648\u0627\u0631\u062f': ['resources'], '\u0645\u0648\u0642\u0639': ['tool'],
    '\u0627\u062f\u0648\u0627\u062a': ['tool', 'tools'], '\u0627\u062f\u0627\u0647': ['tool'],
    '\u0627\u0644\u0639\u0627\u0628': ['games', 'browser games'], '\u0644\u0639\u0628\u0647': ['games'],
    '\u062a\u0637\u0628\u064a\u0642': ['app'], '\u062a\u0637\u0628\u064a\u0642\u0627\u062a': ['app'],
    '\u062b\u0644\u0627\u062b\u064a': ['3d'], '\u0645\u062c\u0633\u0645': ['3d'],
    '\u0635\u0648\u062a': ['sound', 'audio'], '\u0645\u0648\u0633\u064a\u0642\u0649': ['music', 'sound'],
    '\u0641\u064a\u062f\u064a\u0648': ['video'], '\u0641\u064a\u062f\u064a\u0648\u0647\u0627\u062a': ['video'],
    '\u0628\u0648\u062f\u0643\u0627\u0633\u062a': ['podcast'], '\u0627\u0646\u0641\u0648\u062c\u0631\u0627\u0641\u064a\u0643': ['infographic'],
    '\u0628\u0631\u0645\u062c\u0647': ['code'], '\u0643\u0648\u062f': ['code'],
    '\u062a\u0633\u0648\u064a\u0642': ['social', 'marketing'], '\u0633\u0648\u0634\u0627\u0644': ['social']
  };

  function lev(a, b, max) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > max) return max + 1;
    var prev = [], cur = [], i, j;
    for (j = 0; j <= lb; j++) prev[j] = j;
    for (i = 1; i <= la; i++) {
      cur[0] = i;
      var best = cur[0];
      for (j = 1; j <= lb; j++) {
        var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
        if (cur[j] < best) best = cur[j];
      }
      if (best > max) return max + 1;
      prev = cur.slice();
    }
    return prev[lb];
  }

  function wordScore(s, w) {
    var best = 0, i, v, sc;
    var aw = arNorm(w);
    var vs = SYN[aw] ? [aw].concat(SYN[aw]) : [aw];
    if (aw !== w) vs.push(w);
    if (AR_SYN[aw]) vs = vs.concat(AR_SYN[aw]);
    /* free is a fact in the pricing data, not a word in a description */
    if (vs.indexOf('free') > -1 && priceOf(s) === 'free') best = 620;
    for (i = 0; i < vs.length; i++) {
      v = vs[i];
      if (s._n === v) sc = 1100;
      else if (s._n.indexOf(v) === 0) sc = 950;
      else if (s._n.indexOf(v) > -1) sc = 800;
      else if (s._h.indexOf(v) > -1) sc = 520;
      else if (s._cn.indexOf(v) > -1) sc = 460;
      else if (s._cnAr.indexOf(v) > -1) sc = 460;
      else if (s._d.indexOf(v) > -1) sc = 320;
      else sc = 0;
      if (sc > best) best = sc;
    }
    if (best) return best;
    if (w.length >= 4) {
      var maxd = w.length >= 7 ? 2 : 1, t, d;
      for (i = 0; i < s._t.length; i++) {
        t = s._t[i];
        if (Math.abs(t.length - w.length) > maxd) continue;
        d = lev(w, t, maxd);
        if (d <= maxd) { sc = 240 - d * 60; if (sc > best) best = sc; }
      }
    }
    return best;
  }

  function scoreQuery(s, words) {
    var total = 0, i, sc;
    for (i = 0; i < words.length; i++) {
      sc = wordScore(s, words[i]);
      if (!sc) return -1;
      total += sc;
    }
    return total;
  }

  function buildIndex() {
    for (var i = 0; i < SITES.length; i++) {
      var s = SITES[i];
      s._n = s.n.toLowerCase();
      s._d = (s.d || '').toLowerCase();
      s._h = s.h;
      var cn = [];
      for (var k = 0; k < s.c.length; k++) if (CATS[s.c[k]]) cn.push(catName(CATS[s.c[k]]).toLowerCase());
      s._cn = cn.join(' ');
      s._cnAr = s._cn.split(' ').map(arNorm).join(' ');
      s._t = (s._n + ' ' + s._d + ' ' + s._h + ' ' + s._cn).split(/[^a-z0-9\u00c0-\u024f\u0600-\u06ff]+/);
      var tk = [];
      for (var j = 0; j < s._t.length; j++) if (s._t[j].length > 1) tk.push(s._t[j]);
      s._t = tk;
    }
  }

  /* ---------- filtering ---------- */
  function compute() {
    var q = state.q.trim().toLowerCase();
    var out = [], i, s;
    if (q) {
      var words = q.split(/\s+/).filter(function (w) { return w.length > 0; });
      state.words = words;
      for (i = 0; i < SITES.length; i++) {
        s = SITES[i];
        var sc = scoreQuery(s, words);
        if (sc > -1) { s._s = sc; out.push(s); }
      }
      out.sort(function (a, b) { return b._s - a._s || a.n.localeCompare(b.n); });
    } else if (state.cat < 0) {
      out = SITES.slice();
      sortRows(out);
    } else {
      for (i = 0; i < SITES.length; i++) if (SITES[i].c.indexOf(state.cat) > -1) out.push(SITES[i]);
      if (state.oss) {
        var keepOss = [];
        for (i = 0; i < out.length; i++) if (ossOf(out[i])) keepOss.push(out[i]);
        out = keepOss;
      }
      if (state.price !== 'all' && PRICING) {
        var keep = [];
        for (i = 0; i < out.length; i++) {
          var pv = priceOf(out[i]);
          if (state.price === 'unknown' ? !pv : pv === state.price) keep.push(out[i]);
        }
        out = keep;
      }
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
    var words = q.split(/\s+/).filter(function (w) { return w.length > 1; });
    if (!words.length) { node.textContent = text; return; }
    var low = text.toLowerCase(), ranges = [], i, at;
    for (i = 0; i < words.length; i++) {
      at = low.indexOf(words[i]);
      while (at > -1) {
        ranges.push([at, at + words[i].length]);
        at = low.indexOf(words[i], at + words[i].length);
      }
    }
    if (!ranges.length) { node.textContent = text; return; }
    ranges.sort(function (a, b) { return a[0] - b[0]; });
    var merged = [], cur = ranges[0];
    for (i = 1; i < ranges.length; i++) {
      if (ranges[i][0] <= cur[1]) { if (ranges[i][1] > cur[1]) cur[1] = ranges[i][1]; }
      else { merged.push(cur); cur = ranges[i]; }
    }
    merged.push(cur);
    var from = 0;
    for (i = 0; i < merged.length; i++) {
      if (merged[i][0] > from) node.appendChild(document.createTextNode(text.slice(from, merged[i][0])));
      var m = el('mark');
      m.textContent = text.slice(merged[i][0], merged[i][1]);
      node.appendChild(m);
      from = merged[i][1];
    }
    if (from < text.length) node.appendChild(document.createTextNode(text.slice(from)));
  }

  /* ---------- language ---------- */
  var I18N = {
    en: {
      allResources: 'All resources', categories: 'Categories', categoriesLower: 'categories',
      everything: 'Everything', results: 'Results', sites: 'sites',
      indexKicker: 'INDEX', searchKicker: 'SEARCH',
      empty: 'Nothing matches. Try a shorter word.', nearby: 'Closest',
      searchPlaceholder: 'Search every site', searchPlaceholderShort: 'Search', popularNear: 'Popular',
      sortAz: 'A\u2013Z', sortNew: 'Newest', sortRank: 'Popular', shuffle: 'Shuffle', home: 'Home',
      priceAll: 'All', priceFree: 'Free', pricePaid: 'Paid',
      priceTier: 'Free tier', priceUnknown: 'Not confirmed',
      priceFilterAria: 'Filter by pricing',
      ossLabel: 'Open source', ossFilterAria: 'Show only open source tools',
      priceNote: 'Pricing is recorded for {n} of {m} sites here. {u} not confirmed.',
      skip: 'Skip to results',
      titleIndex: 'Index \u00b7 design resources', titleSearch: 'Search \u00b7 Index',
      couldNotLoad: 'Could not load', loadFailed: 'data/sites.json failed to load',
      metaDesc: 'A working index of {n} design resources across {c} categories: stock photos, icons, type, code, AI tools and more.',
      themeLabel: 'Switch theme', langLabel: 'Switch language',
      searchAria: 'Search every site', sortAria: 'Sort', navAria: 'Categories'
    },
    ar: {
      allResources: '\u0643\u0644 \u0627\u0644\u0645\u0648\u0627\u0631\u062f',
      categories: '\u0627\u0644\u062a\u0635\u0646\u064a\u0641\u0627\u062a',
      categoriesLower: '\u062a\u0635\u0646\u064a\u0641\u064b\u0627',
      everything: '\u0643\u0644 \u0634\u064a\u0621',
      results: '\u0627\u0644\u0646\u062a\u0627\u0626\u062c',
      sites: '\u0645\u0648\u0642\u0639\u064b\u0627',
      indexKicker: '\u0641\u0647\u0631\u0633',
      searchKicker: '\u0628\u062d\u062b',
      empty: '\u0644\u0627 \u062a\u0648\u062c\u062f \u0646\u062a\u0627\u0626\u062c. \u062c\u0631\u0651\u0628 \u0643\u0644\u0645\u0629 \u0623\u0642\u0635\u0631.', nearby: '\u0627\u0644\u0623\u0642\u0631\u0628',
      searchPlaceholder: '\u0627\u0628\u062d\u062b \u0641\u064a \u0643\u0644 \u0627\u0644\u0645\u0648\u0627\u0642\u0639', searchPlaceholderShort: '\u0628\u062d\u062b', popularNear: '\u0627\u0644\u0623\u0643\u062b\u0631 \u0634\u0639\u0628\u064a\u0629',
      sortAz: '\u0623\u2013\u064a', sortNew: '\u0627\u0644\u0623\u062d\u062f\u062b', sortRank: '\u0627\u0644\u0623\u0643\u062b\u0631 \u0634\u0639\u0628\u064a\u0629',
      shuffle: '\u0639\u0634\u0648\u0627\u0626\u064a', home: '\u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629',
      priceAll: '\u0627\u0644\u0643\u0644', priceFree: '\u0645\u062c\u0627\u0646\u064a', pricePaid: '\u0645\u062f\u0641\u0648\u0639',
      priceTier: '\u0628\u0627\u0642\u0629 \u0645\u062c\u0627\u0646\u064a\u0629',
      priceUnknown: '\u063a\u064a\u0631 \u0645\u0624\u0643\u062f\u0629',
      priceFilterAria: '\u062a\u0635\u0641\u064a\u0629 \u062d\u0633\u0628 \u0627\u0644\u0633\u0639\u0631',
      ossLabel: '\u0645\u0641\u062a\u0648\u062d \u0627\u0644\u0645\u0635\u062f\u0631',
      ossFilterAria: '\u0623\u0638\u0647\u0631 \u0627\u0644\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0645\u0641\u062a\u0648\u062d\u0629 \u0627\u0644\u0645\u0635\u062f\u0631 \u0641\u0642\u0637',
      priceNote: '\u0627\u0644\u0623\u0633\u0639\u0627\u0631 \u0645\u0633\u062c\u0651\u0644\u0629 \u0644\u0640 {n} \u0645\u0646 {m} \u0645\u0648\u0642\u0639\u064b\u0627 \u0647\u0646\u0627. {u} \u063a\u064a\u0631 \u0645\u0624\u0643\u062f\u0629.',
      skip: '\u062a\u062e\u0637\u0651 \u0625\u0644\u0649 \u0627\u0644\u0646\u062a\u0627\u0626\u062c',
      titleIndex: '\u0641\u0647\u0631\u0633 \u00b7 \u0645\u0648\u0627\u0631\u062f \u0627\u0644\u062a\u0635\u0645\u064a\u0645',
      titleSearch: '\u0628\u062d\u062b \u00b7 \u0627\u0644\u0641\u0647\u0631\u0633',
      couldNotLoad: '\u062a\u0639\u0630\u0651\u0631 \u0627\u0644\u062a\u062d\u0645\u064a\u0644',
      loadFailed: '\u062a\u0639\u0630\u0651\u0631 \u062a\u062d\u0645\u064a\u0644 \u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0641\u0647\u0631\u0633',
      metaDesc: '\u0641\u0647\u0631\u0633 \u0639\u0645\u0644\u064a \u064a\u0636\u0645 {n} \u0645\u0648\u0631\u062f \u062a\u0635\u0645\u064a\u0645 \u0641\u064a {c} \u062a\u0635\u0646\u064a\u0641\u064b\u0627: \u0635\u0648\u0631\u060c \u0623\u064a\u0642\u0648\u0646\u0627\u062a\u060c \u062e\u0637\u0648\u0637\u060c \u0623\u062f\u0648\u0627\u062a \u0628\u0631\u0645\u062c\u064a\u0629\u060c \u0630\u0643\u0627\u0621 \u0627\u0635\u0637\u0646\u0627\u0639\u064a \u0648\u063a\u064a\u0631\u0647\u0627.',
      themeLabel: '\u062a\u0628\u062f\u064a\u0644 \u0627\u0644\u0645\u0638\u0647\u0631',
      langLabel: '\u062a\u0628\u062f\u064a\u0644 \u0627\u0644\u0644\u063a\u0629',
      searchAria: '\u0627\u0628\u062d\u062b \u0641\u064a \u0643\u0644 \u0627\u0644\u0645\u0648\u0627\u0642\u0639',
      sortAria: '\u062a\u0631\u062a\u064a\u0628',
      navAria: '\u0627\u0644\u062a\u0635\u0646\u064a\u0641\u0627\u062a'
    }
  };
  var CATS_AR = {
    'ai-logo': '\u0634\u0639\u0627\u0631\u0627\u062a \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-photo': '\u0635\u0648\u0631 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-video': '\u0641\u064a\u062f\u064a\u0648 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-websites': '\u0645\u0648\u0627\u0642\u0639 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-games': '\u0623\u0644\u0639\u0627\u0628 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-voice': '\u0627\u0644\u0635\u0648\u062a \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-music': '\u0645\u0648\u0633\u064a\u0642\u0649 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-3d': '\u062b\u0644\u0627\u062b\u064a \u0627\u0644\u0623\u0628\u0639\u0627\u062f \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-avatars': '\u0623\u0641\u0627\u062a\u0627\u0631 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-upscaling': '\u062a\u062d\u0633\u064a\u0646 \u0627\u0644\u062f\u0642\u0629',
    'ai-background-removal': '\u0625\u0632\u0627\u0644\u0629 \u0627\u0644\u062e\u0644\u0641\u064a\u0629',
    'ai-copy': '\u0643\u062a\u0627\u0628\u0629 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'ai-design': '\u0627\u0644\u062a\u0635\u0645\u064a\u0645 \u0648\u0627\u0644\u0648\u0627\u062c\u0647\u0627\u062a',
    'ai-presentations': '\u0639\u0631\u0648\u0636 \u062a\u0642\u062f\u064a\u0645\u064a\u0629',
    'ai-code': '\u0628\u0631\u0645\u062c\u0629 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'stock-photos': '\u0635\u0648\u0631', 'stock-videos': '\u0641\u064a\u062f\u064a\u0648',
    'color-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0623\u0644\u0648\u0627\u0646',
    'for-figma': '\u0644\u0641\u064a\u063a\u0645\u0627', 'inspiration': '\u0625\u0644\u0647\u0627\u0645',
    'icon-sets': '\u0645\u062c\u0645\u0648\u0639\u0627\u062a \u0627\u0644\u0623\u064a\u0642\u0648\u0646\u0627\u062a',
    'illustrations': '\u0631\u0633\u0648\u0645\u0627\u062a', 'typography': '\u0627\u0644\u062e\u0637\u0648\u0637',
    'design-systems': '\u0623\u0646\u0638\u0645\u0629 \u0627\u0644\u062a\u0635\u0645\u064a\u0645',
    'icon-finders': '\u0645\u062d\u0631\u0643\u0627\u062a \u0627\u0644\u0623\u064a\u0642\u0648\u0646\u0627\u062a',
    'gradient-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062a\u062f\u0631\u062c\u0627\u062a',
    'mockup-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0646\u0645\u0627\u0630\u062c',
    'builders': '\u0645\u0646\u0634\u0626\u0627\u062a \u0627\u0644\u0645\u0648\u0627\u0642\u0639',
    'font-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062e\u0637\u0648\u0637',
    'design-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062a\u0635\u0645\u064a\u0645',
    'animation-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062d\u0631\u0643\u0629',
    'for-notion': '\u0644\u0646\u0648\u0634\u0646', 'image-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0635\u0648\u0631',
    'ux-research': '\u0623\u0628\u062d\u0627\u062b \u062a\u062c\u0631\u0628\u0629 \u0627\u0644\u0645\u0633\u062a\u062e\u062f\u0645',
    'designer-podcasts': '\u0628\u0648\u062f\u0643\u0627\u0633\u062a \u0627\u0644\u0645\u0635\u0645\u0645\u064a\u0646',
    'productivity': '\u0627\u0644\u0625\u0646\u062a\u0627\u062c\u064a\u0629',
    'instagram-tools': '\u0623\u062f\u0648\u0627\u062a \u0625\u0646\u0633\u062a\u063a\u0631\u0627\u0645',
    'logo-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0634\u0639\u0627\u0631\u0627\u062a',
    'placeholder-texts': '\u0646\u0635\u0648\u0635 \u0628\u062f\u064a\u0644\u0629',
    'prototyping': '\u0627\u0644\u0646\u0645\u0627\u0630\u062c \u0627\u0644\u0623\u0648\u0644\u064a\u0629',
    'wireframe-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0645\u062e\u0637\u0637\u0627\u062a',
    'social-media-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062a\u0648\u0627\u0635\u0644 \u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639\u064a',
    'sound-audio': '\u0627\u0644\u0635\u0648\u062a \u0648\u0627\u0644\u0635\u0648\u062a\u064a\u0627\u062a',
    'user-flow': '\u0645\u0633\u0627\u0631 \u0627\u0644\u0645\u0633\u062a\u062e\u062f\u0645',
    'generators': '\u0627\u0644\u0645\u0648\u0644\u0651\u062f\u0627\u062a',
    'collaboration-tools': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u062a\u0639\u0627\u0648\u0646',
    'job-boards': '\u0644\u0648\u062d\u0627\u062a \u0627\u0644\u0648\u0638\u0627\u0626\u0641',
    'handoff': '\u0627\u0644\u062a\u0633\u0644\u064a\u0645', 'resources': '\u0645\u0648\u0627\u0631\u062f',
    'other': '\u0623\u062e\u0631\u0649', 'accessibility': '\u0627\u0644\u0648\u0635\u0648\u0644\u064a\u0629',
    'uikits': '\u0648\u0627\u062c\u0647\u0627\u062a \u0648\u0623\u0637\u0631 CSS',
    'ai': '\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a',
    'most-searched': '\u0627\u0644\u0623\u0643\u062b\u0631 \u0628\u062d\u062b\u064b\u0627',
    'browser-games': '\u0623\u0644\u0639\u0627\u0628 \u0641\u0627\u0644\u0628\u0631\u0627\u0648\u0632\u0631'
  };
  function t(k) { return (I18N[state.lang] && I18N[state.lang][k]) || I18N.en[k] || k; }
  function catName(c) { return state.lang === 'ar' ? (CATS_AR[c.id] || c.name) : c.name; }
  function num(n) { return '<span dir="ltr">' + fmt(n) + '</span>'; }

  function applyLangChrome() {
    var q = document.querySelectorAll('[data-i18n]');
    for (var i = 0; i < q.length; i++) q[i].textContent = t(q[i].getAttribute('data-i18n'));
    input.placeholder = window.innerWidth < 430 ? t('searchPlaceholderShort') : t('searchPlaceholder');
    input.setAttribute('aria-label', t('searchAria'));

    $('#lang').setAttribute('aria-label', t('langLabel'));
    var hb = document.querySelector('.ctl .home-btn:not(.news-btn):not(.saved-btn)');
    if (hb) { var hl = t('home'); hb.setAttribute('aria-label', hl); hb.querySelector('span').textContent = hl; }
    $('#lang').setAttribute('title', t('langLabel'));
    var seg = document.querySelector('.seg'); if (seg) seg.setAttribute('aria-label', t('sortAria'));
    var nav = document.querySelector('.rail'); if (nav) nav.setAttribute('aria-label', t('navAria'));
    var md = document.querySelector('meta[name="description"]');
    if (md && SITES.length) {
      md.setAttribute('content', t('metaDesc').replace('{n}', fmt(SITES.length)).replace('{c}', fmt(CATS.length)));
    }
  }
  function setLang(lang, persist) {
    state.lang = lang;
    document.documentElement.setAttribute('lang', lang);
    document.documentElement.setAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    document.getElementById('lang').textContent = lang === 'ar' ? 'EN' : 'AR';
    if (persist) { try { localStorage.setItem('idx-lang', lang); } catch (e) {} }
    applyLangChrome();
    if (CATS.length) { relabelRail(); paintHead(); paint(); }
    /* flipping language must not leave the strip parked at the far end: the
       scroll offset means nothing in the other direction */
    var strips = document.querySelectorAll('#pricebar .pseg');
    for (var si = 0; si < strips.length; si++) strips[si].scrollLeft = 0;
    syncStripFades();
  }
  function setTheme() {
    /* dark only: nothing stored, passed in or left in the DOM can change this */
    state.theme = 'dark';
    document.documentElement.setAttribute('data-theme', 'dark');
    var m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute('content', '#050508');
  }
  function relabelRail() {
    /* statically generated rails are plain links: they carry the category in
       their href instead of a data index, so resolve it from there */
    var first = rail.querySelector('.cat');
    var all = rail.querySelector('.cat[data-cat="-1"]');
    if (!all && first && first.dataset.cat === undefined) all = first;
    var allT = all && all.querySelector('.cat-t');
    if (allT) allT.textContent = t('allResources');
    var h = rail.querySelector('.rail-h'); if (h) h.textContent = t('categories');
    var btns = rail.querySelectorAll('.cat');
    for (var i = 0; i < btns.length; i++) {
      var idx = parseInt(btns[i].dataset.cat, 10);
      if (isNaN(idx)) {
        var m = (btns[i].getAttribute('href') || '').match(/\/c\/([A-Za-z0-9_-]+)\/?$/);
        if (m) for (var k = 0; k < CATS.length; k++) if (CATS[k].id === m[1]) { idx = k; break; }
      }
      var tt = btns[i].querySelector('.cat-t');
      if (idx >= 0 && tt && CATS[idx]) tt.textContent = catName(CATS[idx]);
    }
  }

  var SVG_STAR = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg>';
  var SVG_INFO = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.1"/><path d="M8 7.3v3.6M8 5.1v.1"/></svg>';

  /* the row keeps one job: the site itself opens on the main click. These two
     controls are the only extra targets: save it, or open its page in the index. */
  function rowControls(s, catLabel) {
    var wrap = el('span', 'row-x');
    var b = el('button', 'row-fav');
    b.type = 'button';
    b.innerHTML = SVG_STAR;
    b.setAttribute('data-fav', s.u);
    b.setAttribute('data-n', s.n || '');
    b.setAttribute('data-d', s.d || '');
    b.setAttribute('data-c', catLabel || '');
    b.setAttribute('data-s', slugOf(s.u, s.n));
    b.setAttribute('data-label', s.n || 'site');
    b.setAttribute('aria-pressed', 'false');
    b.setAttribute('title', 'Save ' + (s.n || 'site'));
    b.setAttribute('aria-label', 'Save ' + (s.n || 'site'));
    var m = el('a', 'row-more');
    m.href = siteHref(s.u, s.n);
    m.innerHTML = SVG_INFO;
    m.setAttribute('title', 'Details \u00b7 ' + (s.n || ''));
    m.setAttribute('aria-label', 'Details for ' + (s.n || 'site'));
    wrap.appendChild(b); wrap.appendChild(m);
    return wrap;
  }

  function makeRow(s, i, q, global) {
    var li = el('li', 'row');
    li.style.setProperty('--d', Math.min(i, 16) * 11 + 'ms');
    var a = el('a', 'row-main');
    a.href = s.u; a.target = '_blank'; a.rel = 'noopener noreferrer';
    a.title = s.n + ' · ' + domain(s.u);

    var mg = el('span', 'mono'); mg.textContent = monogram(s.n); mg.setAttribute('aria-hidden', 'true');

    var body = el('span', 'body');
    var nm = el('span', 'nm'); highlight(nm, s.n, q);
    body.appendChild(nm);
    if (s.d) { var ds = el('span', 'ds'); highlight(ds, s.d, q); body.appendChild(ds); }

    var chip = el('span', 'chip');
    var pv = priceOf(s);
    if (global && s.c.length) { chip.textContent = CATS[s.c[0]].name; }
    else if (pv) { chip.textContent = priceLabel(pv); chip.className = 'chip chip-p'; }
    else { chip.hidden = true; chip.setAttribute('aria-hidden', 'true'); }

    var dm = el('span', 'dom'); dm.textContent = domain(s.u);

    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'arw'); svg.setAttribute('viewBox', '0 0 12 12');
    var p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', 'M2.5 9.5L9.5 2.5M4 2.5h5.5V8');
    svg.appendChild(p);

    a.appendChild(mg); a.appendChild(body); a.appendChild(chip); a.appendChild(dm); a.appendChild(svg);
    li.appendChild(a);
    li.appendChild(rowControls(s, global && s.c.length ? CATS[s.c[0]].name : ''));
    return li;
  }

  /* pricing.json is keyed by the site's own URL; compare on a normalised form so
     a trailing slash or a tracking query does not lose a record */
  function normUrl(u) {
    return String(u || '').trim().toLowerCase()
      .replace(/^[a-z]+:\/\//, '').split('#')[0].split('?')[0]
      .replace(/\/+$/, '').replace(/^www\./, '');
  }
  var PRICE = {};
  /* The only place the index records that a tool is open source is the curated
     facts behind the compare page, so the filter reads those and nothing else. */
  var OSS = {};
  function ossOf(s) { return OSS[normUrl(s.u)] === 1; }
  function ossCount(cat) {
    var n = 0;
    for (var i = 0; i < SITES.length; i++) {
      var s = SITES[i];
      if (cat > -1 && s.c.indexOf(cat) < 0) continue;
      if (ossOf(s)) n++;
    }
    return n;
  }
  function priceOf(s) {
    var v = PRICE[normUrl(s.u)];
    return (v === 'free' || v === 'paid' || v === 'freemium') ? v : '';
  }
  function priceLabel(v) {
    return v === 'free' ? t('priceFree') : v === 'paid' ? t('pricePaid')
      : v === 'freemium' ? t('priceTier') : '';
  }
  function priceCounts(cat) {
    var c = { all: 0, free: 0, paid: 0, freemium: 0, unknown: 0 };
    for (var i = 0; i < SITES.length; i++) {
      var s = SITES[i];
      if (cat > -1 && s.c.indexOf(cat) < 0) continue;
      c.all++;
      var p = priceOf(s);
      if (p) c[p]++; else c.unknown++;
    }
    return c;
  }

  /* ---------- the pricing filter, on every category page ---------- */
  function buildPriceBar() {
    var bar = document.getElementById('pricebar');
    if (!bar) {
      bar = el('div', 'pbar');
      bar.id = 'pricebar';
      var anchor = document.querySelector('.tools') || document.querySelector('.head');
      if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(bar, anchor.nextSibling);
    }
    /* the chips are Latin labels in both languages, so the strip's direction
       follows the page language explicitly instead of whatever the document
       happens to be while a language switch is mid-flight */
    bar.setAttribute('dir', state.lang === 'ar' ? 'rtl' : 'ltr');
    var c = priceCounts(state.cat);
    var oss = ossCount(state.cat);
    /* a bar whose every count is zero is a control that only looks functional:
       twelve categories have no recorded price at all, so they get no bar */
    var show = state.cat >= 0 && !state.q.trim() && !!PRICING && (c.free + c.paid + c.freemium > 0 || oss > 0);
    bar.hidden = !show;
    if (!show) { if (state.oss) state.oss = false; return; }
    /* the served bar is already built from the same data at build time: keep its
       markup and only sync the pressed states, so a slow fetch cannot redraw it
       with fewer controls than the page shipped */
    if (bar.getAttribute('data-static') === '1') {
      var bs = bar.querySelectorAll('.seg-b');
      for (var bi = 0; bi < bs.length; bi++) {
        var on = bs[bi].dataset.oss ? state.oss : bs[bi].dataset.price === state.price;
        bs[bi].setAttribute('aria-pressed', on ? 'true' : 'false');
        bs[bi].classList.toggle('is-on', !!on);
      }
      return;
    }
    var opts = [['all', t('priceAll'), c.all], ['free', t('priceFree'), c.free],
                ['paid', t('pricePaid'), c.paid]];
    if (c.freemium) opts.push(['freemium', t('priceTier'), c.freemium]);
    if (c.unknown) opts.push(['unknown', t('priceUnknown'), c.unknown]);
    var known = {};
    for (var oi = 0; oi < opts.length; oi++) known[opts[oi][0]] = 1;
    if (!known[state.price]) state.price = 'all';
    bar.textContent = '';
    var group = el('div', 'seg pseg');
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', t('priceFilterAria'));
    opts.forEach(function (o) {
      var b = el('button', 'seg-b');
      b.type = 'button';
      b.dataset.price = o[0];
      b.setAttribute('aria-pressed', state.price === o[0] ? 'true' : 'false');
      if (state.price === o[0]) b.classList.add('is-on');
      var lab = el('span', 'pb-l'); lab.textContent = o[1];
      var nn = el('span', 'pb-n'); nn.setAttribute('dir', 'ltr'); nn.textContent = fmt(o[2]);
      b.appendChild(lab); b.appendChild(nn);
      group.appendChild(b);
    });
    bar.appendChild(group);
    if (oss) {
      var g2 = el('div', 'seg pseg');
      g2.setAttribute('role', 'group');
      g2.setAttribute('aria-label', t('ossFilterAria'));
      var b2 = el('button', 'seg-b');
      b2.type = 'button';
      b2.dataset.oss = '1';
      b2.setAttribute('aria-pressed', state.oss ? 'true' : 'false');
      if (state.oss) b2.classList.add('is-on');
      var l2 = el('span', 'pb-l'); l2.textContent = t('ossLabel');
      var n2 = el('span', 'pb-n'); n2.setAttribute('dir', 'ltr'); n2.textContent = fmt(oss);
      b2.appendChild(l2); b2.appendChild(n2);
      g2.appendChild(b2);
      bar.appendChild(g2);
    }
    if (c.unknown && c.unknown < c.all) {
      var note = el('p', 'pnote');
      note.dir = 'ltr';
      note.textContent = t('priceNote').replace('{n}', fmt(c.free + c.paid + c.freemium))
        .replace('{m}', fmt(c.all)).replace('{u}', fmt(c.unknown));
      bar.appendChild(note);
    }
  }

  /* The strip of chips is wider than a phone. Whichever side still hides chips
     gets a fade, so the strip reads as scrollable and the chip that is flush at
     the edge is never the one that looks cut. Runs on scroll, on resize, and
     after the bar is (re)built. */
  function syncStripFades() {
    var bar = document.getElementById('pricebar');
    if (!bar) return;
    var strips = bar.querySelectorAll('.pseg');
    for (var i = 0; i < strips.length; i++) {
      var g = strips[i];
      /* read the strip's own direction, not the document's: a language switch
         sets text and dir a moment apart, and the fade must follow the element */
      var rtl = getComputedStyle(g).direction === 'rtl';
      var max = g.scrollWidth - g.clientWidth;
      if (max <= 1) { g.removeAttribute('data-fade'); continue; }
      var pos = Math.abs(g.scrollLeft);
      /* 8px of slack: snapping and RTL padding leave the strip a few pixels
         off zero at rest, and a fade over the chip that is flush looks cut */
      var hiddenLeft = rtl ? (pos < max - 8) : (pos > 8);
      var hiddenRight = rtl ? (pos > 8) : (pos < max - 8);
      var v = hiddenLeft && hiddenRight ? 'lr' : hiddenLeft ? 'l' : hiddenRight ? 'r' : '';
      if (v) g.setAttribute('data-fade', v); else g.removeAttribute('data-fade');
    }
  }
  function initStripFades() {
    var bar = document.getElementById('pricebar');
    if (!bar) return;
    var strips = bar.querySelectorAll('.pseg');
    for (var i = 0; i < strips.length; i++) {
      if (strips[i].getAttribute('data-fade-bound')) continue;
      strips[i].setAttribute('data-fade-bound', '1');
      strips[i].addEventListener('scroll', syncStripFades, { passive: true });
    }
    syncStripFades();
  }
  window.addEventListener('resize', syncStripFades);

  /* when nothing matches, point at the nearest categories rather than a dead end */
  function suggest() {
    var words = (state.words || []).filter(function (w) { return w.length > 2; });
    var ranked = [], i, j;
    for (i = 0; i < CATS.length; i++) {
      var nm = catName(CATS[i]).toLowerCase(), best = 0;
      for (j = 0; j < words.length; j++) {
        var w = words[j], at = nm.indexOf(w);
        if (at > -1) best = Math.max(best, 100 - at);
        else {
          var d = lev(w, nm.split(/\s+/)[0], 2);
          if (d <= 2) best = Math.max(best, 60 - d * 10);
        }
      }
      if (best) ranked.push([best, i]);
    }
    ranked.sort(function (a, b) { return b[0] - a[0]; });
    ranked = ranked.slice(0, 4);
    if (!ranked.length) {
      /* nothing close: offer the biggest categories rather than a dead end */
      var bySize = [];
      for (i = 0; i < CATS.length; i++) bySize.push([CATS[i].n || 0, i]);
      bySize.sort(function (a, b) { return b[0] - a[0]; });
      ranked = bySize.slice(0, 4);
      ranked.popular = true;
    }
    empty.textContent = '';
    var p = el('span'); p.textContent = t('empty') + ' ';
    empty.appendChild(p);
    if (ranked.length) {
      var lab = el('span', 'empty-near'); lab.textContent = (ranked.popular ? t('popularNear') : t('nearby')) + ': ';
      lab.style.color = 'var(--mute)';
      empty.appendChild(lab);
      ranked.forEach(function (r, k) {
        if (k) empty.appendChild(document.createTextNode(' · '));
        var b = el('button', 'empty-cat');
        b.type = 'button';
        b.dataset.cat = String(r[1]);
        b.textContent = catName(CATS[r[1]]);
        b.style.cssText = 'font:inherit;color:var(--acc);background:none;border:0;padding:0;cursor:pointer;text-decoration:underline;text-underline-offset:2px';
        empty.appendChild(b);
      });
    }
  }

  function paint() {
    /* the home page's "new this week" strip belongs to the landing view only;
       leaving it above the results made a search look like it had not run */
    var nwBlock = document.getElementById('new-week');
    if (nwBlock) nwBlock.hidden = !!(state.q.trim() || state.cat >= 0);
    if (!state.q.trim() && !(state.cat >= 0)) { landing(); return; }
    rows = compute();
    /* the landing view is the 54 category rows; if anything ever computes an
       empty list there, fall back to it instead of showing a blank page */
    if (!rows.length && !state.q.trim() && !(state.cat >= 0)) { landing(); return; }
    shown = 0;
    list.textContent = '';
    state.cur = -1;
    var q = state.q.trim().toLowerCase();
    var global = !!q || state.cat < 0;
    /* a generated category page already ships every row in the markup, so a sort
       or a filter must keep the whole list on screen: paging it down to one batch
       made the rows look like they had vanished */
    var bulk = !q && list.getAttribute('data-static') === '1';
    setCount(rows.length);
    if (q) {
      kickerEl.innerHTML = '<b>' + t('searchKicker') + '</b> &middot; ' + num(rows.length) + ' ' + t('sites');
      document.title = t('titleSearch') + ' - ' + rows.length + ' results | AKRAM / INDEX';
    }
    empty.hidden = rows.length > 0;
    if (!rows.length && q) suggest();
    if (!rows.length) { sentinel.hidden = true; return; }
    more(q, global, bulk);
  }

  function more(q, global, bulk) {
    var frag = document.createDocumentFragment();
    var end = bulk ? rows.length : Math.min(shown + PAGE, rows.length);
    for (var i = shown; i < end; i++) frag.appendChild(makeRow(rows[i], i - shown, q, global));
    list.appendChild(frag);
    shown = end;
    sentinel.hidden = shown >= rows.length;
    var added = list.querySelectorAll('.row:not(.in)');
    requestAnimationFrame(function () {
      for (var j = 0; j < added.length; j++) added[j].classList.add('in');
    });
    if (window.FAV) FAV.sync();
    if (io) io.disconnect();
    if (shown < rows.length) {
      io = new IntersectionObserver(function (ents) {
        if (ents[0].isIntersecting) { io.disconnect(); more(q, global, bulk); }
      }, { rootMargin: '600px 0px' });
      io.observe(sentinel);
    }
  }


  /* Statically generated pages ship plain rows (row-n / row-d / row-u). Give them
     the same structure the interactive rows use, immediately, without waiting
     for data: the layout is then right on the first paint. */
  function normalizeStatic() {
    if (!list || list.getAttribute('data-static') !== '1') return;
    var lis = list.querySelectorAll('li.row');
    for (var i = 0; i < lis.length; i++) {
      var li = lis[i], a = li.querySelector('.row-main') || li.querySelector('a');
      if (!a) continue;
      var nm = a.querySelector('.row-n'), ds = a.querySelector('.row-d'), dm = a.querySelector('.row-u');
      if (!nm || !dm) continue;
      var name = nm.textContent, desc = ds ? ds.textContent : '', dom = dm.textContent;
      var chipEl = a.querySelector('.chip');
      var chipText = chipEl && !chipEl.hidden ? chipEl.textContent : '';
      var href = a.getAttribute('href');
      li.className = 'row';
      li.style.setProperty('--d', Math.min(i, 16) * 11 + 'ms');
      a.className = 'row-main';
      a.textContent = '';
      a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer';
      a.title = name + ' \u00b7 ' + dom;
      var mg = el('span', 'mono'); mg.textContent = monogram(name); mg.setAttribute('aria-hidden', 'true');
      var body = el('span', 'body');
      var n2 = el('span', 'nm'); n2.textContent = name; body.appendChild(n2);
      if (desc) { var d2 = el('span', 'ds'); d2.textContent = desc; body.appendChild(d2); }
      var chip = el('span', 'chip');
      if (chipText) { chip.textContent = chipText; }
      else { chip.hidden = true; chip.setAttribute('aria-hidden', 'true'); }
      var dm2 = el('span', 'dom'); dm2.textContent = dom;
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('class', 'arw'); svg.setAttribute('viewBox', '0 0 12 12');
      var pth = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      pth.setAttribute('d', 'M2.5 9.5L9.5 2.5M4 2.5h5.5V8');
      svg.appendChild(pth);
      a.appendChild(mg); a.appendChild(body); a.appendChild(chip); a.appendChild(dm2); a.appendChild(svg);
      /* the served markup already carries the save and details controls; only a
         page built before they existed needs them added here */
      if (!li.querySelector('.row-x')) li.appendChild(rowControls({ u: href, n: name, d: desc }, ''));
      li.classList.add('in');
    }
    if (window.FAV) FAV.sync();
  }
  normalizeStatic();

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
    var order = SEQ.length ? SEQ : CATS.map(function (c, i) { return i; });
    order.forEach(function (i, pos) {
      var c = CATS[i];
      var li = el('li', 'crow');
      li.style.setProperty('--d', Math.min(pos, 22) * 16 + 'ms');
      var a = el('a');
      a.href = './c/' + c.id + '/';

      var no = el('span', 'crow-n'); no.textContent = pad(pos + 1);
      var nm = el('span', 'crow-t'); nm.textContent = catName(c);
      var ct = el('span', 'crow-c'); ct.textContent = fmt(c.n);
      var sm = el('span', 'crow-s'); sm.setAttribute('dir', 'ltr');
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
      kickerEl.innerHTML = '<b>' + t('searchKicker') + '</b> &middot; ' + num(CATS.length) + ' ' + t('categoriesLower');
      titleEl.textContent = t('results');
    } else if (state.cat < 0) {
      kickerEl.innerHTML = '<b>' + t('indexKicker') + '</b> &middot; ' + num(CATS.length) + ' ' + t('categoriesLower');
      titleEl.textContent = t('everything');
    } else {
      kickerEl.innerHTML = '<span class="ltr-lock"><b>' + num(pad(SEQ.indexOf(state.cat) + 1)) + '</b> / ' + num(SEQ.length) + '</span>';
      titleEl.textContent = catName(CATS[state.cat]);
    }
    titleEl.classList.remove('wipe');
    void titleEl.offsetWidth;
    titleEl.classList.add('wipe');
    var on = state.cat;
    var btns = rail.querySelectorAll('.cat');
    for (var i = 0; i < btns.length; i++) {
      if (btns[i].dataset.cat === undefined) continue;
      var active = !q && parseInt(btns[i].dataset.cat, 10) === on;
      btns[i].classList.toggle('is-on', active);
      btns[i].setAttribute('aria-current', active ? 'true' : 'false');
    }
    /* the landing state hides the sort and count row; on the home page that row
       is the only place the total is shown, so it stays a landing state only
       until the directory is on screen */
    var hasDir = !!list.querySelector('.crow');
    document.body.classList.toggle('is-landing', !q && state.cat < 0 && !hasDir);
    document.body.classList.toggle('is-search', !!q);
    var act = rail.querySelector('.cat.is-on');
    if (act && rail.scrollWidth > rail.clientWidth) {
      var want = act.offsetLeft - 14;
      if (Math.abs(rail.scrollLeft - want) > 40) rail.scrollTo({ left: want, behavior: 'smooth' });
    }
    document.title = q ? (t('titleSearch') + ' - ' + rows.length + ' results | AKRAM / INDEX')
      : (state.cat < 0 ? 'Index · design resources'
        : catName(CATS[state.cat]) + ' - ' + fmt(CATS[state.cat].n) + ' sites | AKRAM / INDEX');
    buildPriceBar();
    initStripFades();
  }

  /* ---------- routing ---------- */
  var quiet = false;
  function readHash() {
    var h = location.hash.replace(/^#\/?/, '');
    if (h.indexOf('search/') === 0) {
      state.q = decodeURIComponent(h.slice(7)); input.value = state.q;
      var sc = document.body.getAttribute('data-cat');
      state.cat = sc === null || sc === '' ? -1 : parseInt(sc, 10);
    } else if (h.indexOf('c/') === 0) {
      var id = h.slice(2), i = CATS.findIndex(function (c) { return c.id === id; });
      state.cat = i; state.q = ''; input.value = '';
    } else { state.cat = -1; state.q = ''; input.value = ''; }
  }
  function writeHash() {
    if (quiet) { quiet = false; return; }
    var qs = state.q.trim();
    if (qs) {
      var hs = '#/search/' + encodeURIComponent(qs);
      if (location.hash !== hs) history.replaceState(null, '', hs);
      return;
    }
    /* a statically generated page keeps its own clean URL: no hash routes on it */
    if (list.getAttribute('data-static') === '1') {
      if (location.hash) history.replaceState(null, '', location.pathname + location.search);
      return;
    }
    var h = state.cat < 0 ? '#/all' : '#/c/' + CATS[state.cat].id;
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
    // a search runs across every site, so the price filter cannot apply to it;
    // clear it rather than leave a hidden filter that snaps back on clear.
    if (v.trim() && state.price !== 'all') state.price = 'all';
    paintHead(); paint(); queueHash();
  }
  input.addEventListener('input', function () {
    clearTimeout(qTimer);
    var v = input.value;
    qTimer = setTimeout(function () { whenData(function () { onQuery(v); }); }, 70);
  });
  input.addEventListener('focus', function () { ensureData(); });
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
    /* statically generated rows are real links with no data index: let the
       browser follow the href instead of swallowing the click */
    if (a.dataset.cat === undefined) return;
    e.preventDefault();
    state.cat = parseInt(a.dataset.cat, 10);
    state.q = ''; input.value = '';
    paintHead(); paint(); writeHash();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  rail.addEventListener('click', function (e) {
    var b = e.target.closest('.cat');
    if (!b) return;
    /* statically generated rails are real links: let the browser follow them */
    if (b.dataset.cat === undefined) return;
    e.preventDefault();
    state.cat = parseInt(b.dataset.cat, 10);
    state.q = ''; input.value = '';
    paintHead(); paint(); writeHash();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  document.addEventListener('click', function (e) {
    var sbtn = e.target && e.target.closest ? e.target.closest('.empty-cat') : null;
    if (!sbtn) return;
    state.q = ''; input.value = '';
    state.cat = parseInt(sbtn.dataset.cat, 10);
    paintHead(); paint(); writeHash();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('.seg-b') : null;
    if (!b) return;
    if (!DATA) { var el2 = b; whenData(function () { el2.click(); }); return; }
    if (b.dataset.oss) {
      state.oss = !state.oss;
      b.setAttribute('aria-pressed', state.oss ? 'true' : 'false');
      b.classList.toggle('is-on', state.oss);
      paintHead(); paint();
      return;
    }
    if (b.dataset.price) {
      if (b.dataset.price === state.price) return;
      state.price = b.dataset.price;
      paintHead(); paint();
      return;
    }
    if (b.classList.contains('is-on')) return;
    document.querySelectorAll('.seg-b[data-sort]').forEach(function (x) { x.classList.remove('is-on'); });
    b.classList.add('is-on');
    state.sort = b.dataset.sort;
    paint();
  });

  var skip = document.getElementById('skip');
  if (skip) skip.addEventListener('click', function (e) {
    e.preventDefault();
    list.setAttribute('tabindex', '-1');
    list.focus();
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


  /* ---------- theme + language boot ---------- */
  (function initPrefs() {
    var d = document.documentElement;
    var saved = null;
    try { saved = localStorage.getItem('idx-lang'); } catch (e) {}
    var lang = saved === 'ar' || saved === 'en' ? saved : (d.getAttribute('lang') === 'ar' ? 'ar' : 'en');
    state.lang = lang;
    setTheme();
    d.setAttribute('lang', lang);
    d.setAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    document.getElementById('lang').textContent = lang === 'ar' ? 'EN' : 'AR';
    applyLangChrome();
    $('#lang').addEventListener('click', function () {
      var next = state.lang === 'ar' ? 'en' : 'ar';
      setLang(next, true);
      whenData(function () { setLang(next, false); });
    });
  })();

  /* ---------- boot ---------- */
  /* Data file name comes from <meta name="sites-src"> so a new data file can be
     published under a new name and switched by editing index.html alone. The old
     file stays served until the switch lands, so a deploy can never 404 the data. */

  /* header home button: lands on the site root, never on a hash route */
  var HOME_SEL = '.ctl .home-btn:not(.news-btn):not(.saved-btn)';
  (function fixHomeHref(){
    /* a relative href on a nested page can resolve back to the page you are on;
       if it does, point it at the index instead of reloading the same place */
    var a = document.querySelector(HOME_SEL);
    if (!a) return;
    var here = location.href.split('#')[0];
    if (a.href.split('#')[0] === here) a.href = DATA_BASE || './';
  })();
  (function homeButton(){
    var ctl = document.querySelector('.ctl');
    if (!ctl || document.querySelector(HOME_SEL)) return;
    /* the index is home: only a category page needs a way back to it */
    if (document.body.getAttribute('data-cat') === null) return;
    var a = document.createElement('a');
    a.className = 'home-btn';
    a.href = DATA_BASE || './';
    a.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6"/></svg><span></span>';
    var lab = t('home');
    a.setAttribute('aria-label', lab);
    a.querySelector('span').textContent = lab;
    ctl.insertBefore(a, ctl.firstChild);
  })();

  /* hashHomeGuard: on a generated category page the #/all links have nothing to render,
     so send them to the site root instead of leaving a dead hash in the address bar */
  (function hashHomeGuard(){
    document.addEventListener('click', function(e){
      var a = e.target && e.target.closest ? e.target.closest('a[href^="#/all"], a[data-cat="-1"]') : null;
      if (!a) return;
      if (document.body.getAttribute('data-cat') === null) return;
      e.preventDefault();
      location.href = DATA_BASE || './';
    }, true);
  })();

  /* ---------- copy guard: page text cannot be selected or copied ---------- */
  (function noCopyGuard(){
    function inField(el){
      while (el && el.nodeType === 1) {
        var t = el.tagName;
        if (t === 'INPUT' || t === 'TEXTAREA' || t === 'SELECT' || el.isContentEditable) return true;
        el = el.parentNode;
      }
      return false;
    }
    document.addEventListener('selectstart', function(e){ if (!inField(e.target)) e.preventDefault(); }, true);
    document.addEventListener('dragstart', function(e){ if (!inField(e.target)) e.preventDefault(); }, true);
    document.addEventListener('copy', function(e){
      if (inField(e.target)) return;
      e.preventDefault();
      try { if (e.clipboardData) e.clipboardData.setData('text/plain', ''); } catch (err) {}
    }, true);
    document.addEventListener('cut', function(e){ if (!inField(e.target)) e.preventDefault(); }, true);
    document.addEventListener('contextmenu', function(e){ if (!inField(e.target)) e.preventDefault(); }, true);
  })();
  function loadSites() {
    var fixed = _srcMeta && _srcMeta.getAttribute('content');
    if (fixed && !/^https?:/.test(fixed)) { fixed = DATA_BASE + fixed.replace(/^\.\//, ''); }
    var nameP = fixed ? Promise.resolve(fixed)
      : fetch(DATA_BASE + 'data-current.txt?t=' + Date.now()).then(function (r) { return r.ok ? r.text() : 'sites.json'; })
          .then(function (t) { return (t || '').trim() || 'sites.json'; })
          .catch(function () { return 'sites.json'; });
    return nameP.then(function (n) {
      var u = /^https?:/.test(n) ? n : DATA_BASE + n;
      return fetch(u + '?t=' + Date.now());
    }).then(function (r) { return r.json(); });
  }
  /* Old hash URLs -> the static category pages. */
  (function () {
    var m = /^#\/c\/([a-z0-9-]+)/i.exec(location.hash || '');
    if (!m) return;
    for (var i = 0; i < CATS.length; i++) { if (CATS[i] && CATS[i].id === m[1]) { location.replace('c/' + m[1] + '/'); return; } }
  })();

  var DATA_P = null;
  function ensureData() {
    if (DATA_P) return DATA_P;
    DATA_P = loadSites().then(bootData).catch(function (err) {
      titleEl.textContent = t('couldNotLoad');
      throw err;
    });
    return DATA_P;
  }
  /* every interaction that needs the index waits for it, then runs */
  function whenData(fn) {
    if (DATA) { fn(); return; }
    ensureData().then(fn).catch(function () {});
  }
  /* A filter chip that has to fetch 1.3 MB the moment it is pressed reads as
     broken. On a category page the index is warmed as soon as the page is idle,
     and again the first time a pointer or a thumb comes near the filter bar. */
  (function warmData(){
    if (document.body.getAttribute('data-cat') === null) return;
    var warmed = false;
    function warm(){ if (warmed) return; warmed = true; ensureData().catch(function () {}); }
    if (window.requestIdleCallback) requestIdleCallback(warm, { timeout: 2500 });
    else setTimeout(warm, 1500);
    var bar = document.getElementById('pricebar');
    if (bar) {
      bar.addEventListener('pointerenter', warm);
      bar.addEventListener('focusin', warm);
      bar.addEventListener('touchstart', warm, { passive: true });
    }
  })();

  function bootData(d) {
    DATA = d; CATS = d.categories; SITES = d.sites;
    fetch(DATA_BASE + 'oss.json?t=' + Date.now()).then(function (r) { return r.json(); })
      .then(function (o) {
        OSS = (o && o.urls) ? o.urls : {};
        /* rebuild unconditionally: on a generated category page the category can
           be set after this resolves, and the bar has to be redrawn either way */
        buildPriceBar();
        initStripFades();
        if (state.cat >= 0 && !state.q.trim()) paint();
      }).catch(function () { OSS = {}; });
    fetch(DATA_BASE + 'pricing.json?t=' + Date.now()).then(function (r) { return r.json(); }).then(function (pr) {
      PRICING = pr || null;
      PRICE = {};
      if (PRICING && PRICING.sites) {
        for (var k in PRICING.sites) {
          if (!Object.prototype.hasOwnProperty.call(PRICING.sites, k)) continue;
          PRICE[normUrl(k)] = PRICING.sites[k];
        }
      }
      buildPriceBar();
      initStripFades();
      if (state.cat >= 0 && !state.q.trim()) paint();
    }).catch(function () { PRICING = null; });
    // Most Searched sits first in the category list. CATS itself must stay in its
    // data order: every site stores its categories as indices into CATS, so moving
    // an entry inside CATS would re-point every site at the wrong category. The
    // display order lives in ORD instead.
    ORD = CATS.map(function (c, i) { return i; }).filter(function (i) { return CATS[i].parent === undefined; });
    var msAt = -1;
    for (var ci = 0; ci < CATS.length; ci++) { if (CATS[ci].id === 'most-searched') { msAt = ci; break; } }
    if (msAt > 0) { ORD.splice(ORD.indexOf(msAt), 1); ORD.unshift(msAt); }
    // a category with children keeps its own entry and is followed by them
    SEQ = [];
    for (var oi = 0; oi < ORD.length; oi++) {
      SEQ.push(ORD[oi]);
      for (var cj = 0; cj < CATS.length; cj++) {
        if (CATS[cj].parent === ORD[oi]) SEQ.push(cj);
      }
    }
    for (var i = 0; i < SITES.length; i++) SITES[i].h = domain(SITES[i].u).toLowerCase();
    buildIndex();
    /* counts come from the loaded data, never from whatever the HTML shipped */
    var cnt = {};
    for (i = 0; i < SITES.length; i++) {
      for (var kc = 0; kc < SITES[i].c.length; kc++) { var ci2 = SITES[i].c[kc]; cnt[ci2] = (cnt[ci2] || 0) + 1; }
    }
    for (i = 0; i < CATS.length; i++) CATS[i].n = cnt[i] || 0;

    var frag = document.createDocumentFragment();
    var all = el('button', 'cat');
    all.dataset.cat = '-1'; all.type = 'button';
    all.innerHTML = '<span class="cat-t">' + t('allResources') + '</span><span class="cat-n" dir="ltr">' + fmt(SITES.length) + '</span>';
    frag.appendChild(all);
    var sep = el('div', 'cat-sep'); frag.appendChild(sep);
    var h = el('p', 'rail-h'); h.textContent = t('categories');
    frag.appendChild(h);
    SEQ.forEach(function (idx) {
      var c = CATS[idx];
      var b = el('button', 'cat');
      if (c.parent !== undefined) b.className = 'cat is-child';
      b.dataset.cat = idx; b.type = 'button';
      var tt2 = el('span', 'cat-t'); tt2.textContent = catName(c);
      var n = el('span', 'cat-n'); n.setAttribute('dir', 'ltr'); n.textContent = fmt(c.n);
      b.appendChild(tt2); b.appendChild(n);
      frag.appendChild(b);
    });
    if (!rail.querySelector('a.cat')) { rail.textContent = ''; rail.appendChild(frag); }

    $('#foot-n').textContent = fmt(SITES.length);
    $('#foot-c').textContent = CATS.length;

    /* The index warms on idle, so a fast typist can be mid-query when it
       arrives. readHash() would then wipe the field and leave results under an
       empty box, so put back whatever was typed. */
    var typed = input.value;
    readHash();
    if (typed.trim() && !input.value.trim()) {
      state.q = typed;
      input.value = typed;
      writeHash();
    }
    /* A statically generated page names its category on <body>; the hash route
       wins when present, so this only fills in when there is no hash. */
    var _staticCat = document.body.getAttribute('data-cat');
    if (_staticCat !== null && _staticCat !== '' && !location.hash) { state.cat = parseInt(_staticCat, 10); }
    paintHead();
    /* A statically generated page already carries its full listing in the HTML.
       Keep it as served and only render when the visitor interacts. */
    if (!(list.getAttribute('data-static') === '1' && state.cat >= 0 && !state.q.trim())) { paint(); }
    relabelRail();
    hint.textContent = '/';
  }

  /* A generated page already ships its rows and its rail: the index is only
     needed for search, sorting and the price filter, so it must never sit in
     front of the first paint. Warm it once the page is idle, and immediately on
     the first interaction that needs it. */
  (function scheduleData() {
    var staticPage = list.getAttribute('data-static') === '1';
    var warm = function () { ensureData(); };
    if (!staticPage) { warm(); return; }
    /* a generated page needs nothing from the index to show its rows: the fetch
       starts on the first interaction that actually uses it (search, sort, price,
       shuffle, language), so the first paint never waits on 1.2 MB */
    /* ...except a search link: arriving on #/search/<q> from another page is the
       visitor asking for results, so the index loads at once and the route applies */
    if (/^#\/?search\//.test(location.hash || '')) { warm(); return; }

  })();

})();
