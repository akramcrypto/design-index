/* Favourites: a personal list that lives only in this browser.
   Shared by the index, the category pages, the site pages and /saved/.
   No account, no request, nothing leaves the device. */
(function () {
  'use strict';

  var KEY = 'idx-saved';
  /* Removals have to travel, or the account's union merge on the next page load
     puts every removed site straight back. A tombstone records "this device
     dropped this one at time T", and an entry added after T wins over it. */
  var RKEY = 'idx-removed';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function read() {
    try {
      var a = JSON.parse(localStorage.getItem(KEY) || '[]');
      if (!Array.isArray(a)) return [];
      return a.filter(function (x) { return x && typeof x.u === 'string' && x.u; });
    } catch (e) { return []; }
  }
  function write(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) {}
    sync();
    if (typeof onChange === 'function') onChange(list);
  }
  function key(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }
  function removedAll() {
    try {
      var o = JSON.parse(localStorage.getItem(RKEY) || '{}');
      return o && typeof o === 'object' ? o : {};
    } catch (e) { return {}; }
  }
  function removedWrite(o) {
    try { localStorage.setItem(RKEY, JSON.stringify(o)); } catch (e) {}
  }
  function removedMark(k) {
    if (!k) return;
    var o = removedAll(); o[k] = Date.now(); removedWrite(o);
  }
  function removedClear(k) {
    var o = removedAll();
    if (k && o[k]) { delete o[k]; removedWrite(o); }
  }
  function has(u) {
    var k = key(u), list = read();
    for (var i = 0; i < list.length; i++) if (key(list[i].u) === k) return true;
    return false;
  }
  function find(u) {
    var k = key(u), list = read();
    for (var i = 0; i < list.length; i++) if (key(list[i].u) === k) return list[i];
    return null;
  }
  function add(item) {
    if (!item || !item.u || has(item.u)) return false;
    var list = read();
    removedClear(key(item.u));
    list.unshift({ u: item.u, n: item.n || '', d: item.d || '', c: item.c || '', s: item.s || '', t: Date.now() });
    write(list);
    return true;
  }
  function remove(u) {
    var k = key(u), list = read().filter(function (x) { return key(x.u) !== k; });
    removedMark(k);
    write(list);
  }
  function toggle(item) {
    if (!item || !item.u) return false;
    if (has(item.u)) { remove(item.u); return false; }
    return add(item);
  }

  /* every save button on the page follows the same list */
  function sync() {
    var list = read(), n = list.length, i;
    var keys = {};
    for (i = 0; i < list.length; i++) keys[key(list[i].u)] = 1;
    var btns = $$('[data-fav]');
    for (i = 0; i < btns.length; i++) {
      var on = !!keys[key(btns[i].getAttribute('data-fav'))];
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
      btns[i].classList.toggle('is-on', on);
      var lab = btns[i].getAttribute('data-label') || 'site';
      btns[i].setAttribute('title', (on ? 'Remove ' : 'Save ') + lab);
      btns[i].setAttribute('aria-label', (on ? 'Remove ' : 'Save ') + lab);
      var lbl = btns[i].querySelector('.lbl');
      if (lbl) lbl.textContent = on ? (btns[i].getAttribute('data-on') || 'Saved')
                                    : (btns[i].getAttribute('data-off') || 'Save');
    }
    var counts = $$('.saved-n');
    for (i = 0; i < counts.length; i++) {
      counts[i].textContent = n ? String(n) : '';
      counts[i].hidden = !n;
    }
    var link = $('.saved-btn');
    if (link) {
      link.setAttribute('aria-label', n ? 'Saved sites: ' + n : 'Saved sites');
      link.classList.toggle('has-saved', n > 0);
    }
  }

  function itemFrom(btn) {
    return {
      u: btn.getAttribute('data-fav'),
      n: btn.getAttribute('data-n') || '',
      d: btn.getAttribute('data-d') || '',
      c: btn.getAttribute('data-c') || '',
      s: btn.getAttribute('data-s') || ''
    };
  }

  /* Saving works without an account, so the sign-in is an offer, not a gate:
     after the first signed-out save of a session a quiet line says the list can
     follow you to other devices. It never blocks the save and it goes away. */
  function offerSync() {
    try {
      if (localStorage.getItem('idx-auth') === 'in') return;
      if (sessionStorage.getItem('idx-sync-offer') === '1') return;
      sessionStorage.setItem('idx-sync-offer', '1');
    } catch (e) { return; }
    if (!document.body) return;
    var base = document.body.getAttribute('data-base') || '';
    var d = document.createElement('div');
    d.setAttribute('role', 'status');
    d.setAttribute('dir', 'auto');
    d.style.cssText = 'position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));'
      + 'max-width:520px;margin:0 auto;z-index:70;display:flex;gap:10px;align-items:center;'
      + 'justify-content:space-between;padding:12px 14px;border-radius:14px;'
      + 'background:rgba(12,10,18,.94);color:#F2F5FA;border:1px solid rgba(255,255,255,.16);'
      + 'box-shadow:0 10px 30px rgba(0,0,0,.5);font:400 14px/1.45 system-ui,-apple-system,sans-serif';
    d.innerHTML = '<span>Saved in this browser. <a href="' + base + 'account/" '
      + 'style="color:#B79BFF;text-decoration:underline">Sign in</a> to keep your list on your other devices.</span>'
      + '<button type="button" aria-label="Dismiss" style="flex:0 0 auto;background:none;border:0;color:#8A94A8;'
      + 'font-size:20px;line-height:1;cursor:pointer;padding:0 4px">&times;</button>';
    document.body.appendChild(d);
    var kill = function () { if (d.parentNode) d.parentNode.removeChild(d); };
    d.querySelector('button').addEventListener('click', kill);
    setTimeout(kill, 10000);
  }

  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('[data-fav]') : null;
    if (!b) return;
    e.preventDefault();
    e.stopPropagation();
    var on = toggle(itemFrom(b));
    if (on) offerSync();
    b.classList.add('pop');
    setTimeout(function () { b.classList.remove('pop'); }, 320);
    if (typeof onToggle === 'function') onToggle(on, b);
  }, true);

  /* share tokens: the list travels in the URL fragment, never to a server */
  function b64encode(str) {
    return btoa(unescape(encodeURIComponent(str))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function b64decode(str) {
    var s = String(str || '').replace(/-/g, '+').replace(/_/g, '/');
    while (s.length % 4) s += '=';
    return decodeURIComponent(escape(atob(s)));
  }
  function shareToken(list) {
    var urls = (list || read()).map(function (x) { return x.u; });
    return b64encode(JSON.stringify(urls));
  }
  function readToken(tok) {
    try {
      var urls = JSON.parse(b64decode(tok));
      if (!Array.isArray(urls)) return [];
      return urls.filter(function (u) { return typeof u === 'string' && /^https?:\/\//i.test(u); });
    } catch (e) { return []; }
  }

  /* replace the whole list: an account sync needs to write what the server has,
     not merge into what the tab already holds */
  function replace(list) {
    var clean = (Array.isArray(list) ? list : []).filter(function (x) {
      return x && typeof x.u === 'string' && x.u;
    }).map(function (x) {
      return { u: x.u, n: x.n || '', d: x.d || '', c: x.c || '', s: x.s || '', t: x.t || 0 };
    });
    write(clean);
    return clean;
  }

  var onChange = null, onToggle = null;

  /* pages without app.js (site pages, /saved/) still get a working search box */
  function wireSearch() {
    var q = $('#q');
    if (!q) return;
    var base = document.body.getAttribute('data-base') || '';
    q.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      var v = q.value.trim();
      if (!v) return;
      e.preventDefault();
      location.href = base + '#/search/' + encodeURIComponent(v);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); }
    });
  }

  window.FAV = {
    list: read, has: has, find: find, add: add, remove: remove, toggle: toggle, replace: replace,
    sync: sync, shareToken: shareToken, readToken: readToken, key: key,
    removed: removedAll, removedMark: removedMark, removedClear: removedClear,
    onChange: function (fn) { onChange = fn; },
    onToggle: function (fn) { onToggle = fn; }
  };

  /* pages that do not load app.js still carry the language switch: it flips the
     direction and the four words of chrome around the data */
  function wireLang() {
    var btn = $('#lang');
    if (!btn) return;
    if (document.querySelector('script[src*="app.js"]') || window.NEWS) return;
    var L = {
      en: { home: 'Home', saved: 'Saved', news: 'News', search: 'Search every site', lang: 'Switch language' },
      ar: { home: '\u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629', saved: '\u0627\u0644\u0645\u062d\u0641\u0648\u0638\u0629',
            news: '\u0627\u0644\u0623\u062e\u0628\u0627\u0631', search: '\u0627\u0628\u062d\u062b \u0641\u064a \u0643\u0644 \u0627\u0644\u0645\u0648\u0627\u0642\u0639',
            lang: '\u062a\u063a\u064a\u064a\u0631 \u0627\u0644\u0644\u063a\u0629' }
    };
    function apply(lang) {
      var d = document.documentElement, t = L[lang];
      d.setAttribute('lang', lang);
      d.setAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
      btn.textContent = lang === 'ar' ? 'EN' : 'AR';
      btn.setAttribute('aria-label', t.lang);
      btn.setAttribute('title', t.lang);
      var hb = $('.home-btn:not(.news-btn):not(.saved-btn) span'); if (hb) hb.textContent = t.home;
      var sb = $('.saved-btn span:not(.saved-n)'); if (sb) sb.textContent = t.saved;
      var nb = $('.news-btn span'); if (nb) nb.textContent = t.news;
      var q = $('#q'); if (q) { q.placeholder = t.search; q.setAttribute('aria-label', t.search); }
    }
    var lang = 'en';
    try { lang = localStorage.getItem('idx-lang') === 'ar' ? 'ar' : 'en'; } catch (e) {}
    apply(lang);
    btn.addEventListener('click', function () {
      lang = lang === 'ar' ? 'en' : 'ar';
      try { localStorage.setItem('idx-lang', lang); } catch (e) {}
      apply(lang);
    });
  }

  sync();
  wireLang();
  if (document.body && document.body.getAttribute('data-page') !== 'index') wireSearch();
})();
