/* The saved list: what this browser holds, and a link that carries it.
   Rendering only. The storage and the buttons live in fav.js. */
(function () {
  'use strict';

  var body = document.body;
  if (!window.FAV || !body || body.getAttribute('data-page') !== 'saved') return;

  var $ = function (s) { return document.querySelector(s); };
  var listEl = $('#saved-list'), emptyEl = $('#saved-empty'), noteEl = $('#saved-note');
  var shareBtn = $('#share'), shareBox = $('#sharebox'), shareUrl = $('#shareurl');
  var copyBtn = $('#copy'), shareNote = $('#share-note'), clearBtn = $('#clear');
  var importWrap = $('#import'), importNote = $('#import-note'), importAdd = $('#import-add');
  var importList = $('#import-list');

  var INDEX = null;          // url -> { n, d, c } once the index is fetched
  var incoming = [];         // urls arriving from a share link

  function fmt(n) { return Number(n).toLocaleString('en-US'); }
  function domain(u) { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; } }
  function el(t, c) { var n = document.createElement(t); if (c) n.className = c; return n; }

  var STAR = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z"/></svg>';

  function row(item) {
    var li = el('li', 'saved-item');
    var info = el('div');
    var a = el('a', 'sv-n');
    a.href = item.u; a.target = '_blank'; a.rel = 'noopener noreferrer';
    a.textContent = item.n || domain(item.u);
    info.appendChild(a);
    if (item.d) { var d = el('span', 'sv-d'); d.textContent = item.d; info.appendChild(d); }
    var m = el('span', 'sv-m');
    m.textContent = (item.c ? item.c + ' \u00b7 ' : '') + domain(item.u);
    info.appendChild(m);
    var x = el('div', 'sv-x');
    var det = el('a', 'row-more');
    det.href = '#'; det.setAttribute('aria-label', 'Details for ' + (item.n || domain(item.u)));
    det.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.1"/><path d="M8 7.3v3.6M8 5.1v.1"/></svg>';
    if (item.s) det.href = '../s/' + item.s + '/'; else det.hidden = true;
    var b = el('button', 'row-fav is-on');
    b.type = 'button';
    b.innerHTML = STAR;
    b.setAttribute('data-fav', item.u);
    b.setAttribute('data-label', item.n || domain(item.u));
    b.setAttribute('aria-pressed', 'true');
    b.setAttribute('aria-label', 'Remove ' + (item.n || domain(item.u)));
    b.setAttribute('title', 'Remove');
    x.appendChild(det); x.appendChild(b);
    li.appendChild(info); li.appendChild(x);
    return li;
  }

  /* the line under the list has to tell the truth about where the list lives:
     signed out it stays in this browser, signed in it is also kept with the
     account. The flag is the one gate.js and the account page already keep. */
  function noteLine(n) {
    if (!n) return '';
    var signedIn = false;
    try { signedIn = localStorage.getItem('idx-auth') === 'in'; } catch (e) {}
    var what = fmt(n) + (n === 1 ? ' site saved' : ' sites saved');
    return signedIn
      ? what + '. Kept with your account, and in this browser.'
      : what + ' in this browser. Nothing is uploaded.';
  }

  function render() {
    var list = FAV.list();
    listEl.textContent = '';
    list.forEach(function (it) { listEl.appendChild(row(it)); });
    emptyEl.hidden = list.length > 0;
    clearBtn.hidden = list.length < 2;
    noteEl.textContent = noteLine(list.length);
    if (!list.length) { shareBtn.hidden = true; shareBox.hidden = true; shareNote.hidden = true; }
    else { shareBtn.hidden = false; }
    if (window.FAV) FAV.sync();
  }

  function currentShareUrl() {
    var tok = FAV.shareToken(FAV.list());
    return location.origin + location.pathname + '#/l/' + tok;
  }

  shareBtn.addEventListener('click', function () {
    shareUrl.value = currentShareUrl();
    shareBox.hidden = false;
    shareNote.hidden = false;
    shareUrl.focus();
    shareUrl.select();
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(shareUrl.value).then(function () {
        copyBtn.textContent = 'Copied';
        setTimeout(function () { copyBtn.textContent = 'Copy link'; }, 1800);
      }).catch(function () {});
    }
  });

  copyBtn.addEventListener('click', function () {
    shareUrl.select();
    var done = function () { copyBtn.textContent = 'Copied'; setTimeout(function () { copyBtn.textContent = 'Copy link'; }, 1800); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(shareUrl.value).then(done).catch(function () { try { document.execCommand('copy'); done(); } catch (e) {} });
    } else { try { document.execCommand('copy'); done(); } catch (e) {} }
  });

  clearBtn.addEventListener('click', function () {
    FAV.list().slice().forEach(function (it) { FAV.remove(it.u); });
  });

  /* ---- a list that arrived in the link ---- */
  function loadIndex() {
    if (INDEX) return Promise.resolve(INDEX);
    return fetch('../data-current.txt?t=' + Date.now())
      .then(function (r) { return r.ok ? r.text() : 'sites.json'; })
      .then(function (t) { return (t || '').trim() || 'sites.json'; })
      .catch(function () { return 'sites.json'; })
      .then(function (name) { return fetch('../' + name); })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        INDEX = {};
        (d.sites || []).forEach(function (s) {
          INDEX[FAV.key(s.u)] = { u: s.u, n: s.n, d: s.d, c: (d.categories[s.c[0]] || {}).name || '' };
        });
        return INDEX;
      })
      .catch(function () { INDEX = {}; return INDEX; });
  }

  function showImport(urls) {
    incoming = urls;
    importWrap.hidden = false;
    var mine = FAV.list().map(function (x) { return FAV.key(x.u); });
    var fresh = urls.filter(function (u) { return mine.indexOf(FAV.key(u)) < 0; });
    importNote.textContent = fmt(urls.length) + (urls.length === 1 ? ' site' : ' sites') + ' shared with you'
      + (fresh.length !== urls.length ? ', ' + fmt(urls.length - fresh.length) + ' already in your list' : '')
      + '.';
    importAdd.textContent = fresh.length ? 'Add ' + fmt(fresh.length) + ' to my list' : 'Already in your list';
    importAdd.disabled = !fresh.length;
    loadIndex().then(function (map) {
      importList.textContent = '';
      urls.forEach(function (u) {
        var s = map[FAV.key(u)];
        importList.appendChild(row({ u: u, n: s ? s.n : domain(u), d: s ? s.d : '', c: s ? s.c : '', s: '' }));
      });
      emptyEl.hidden = true;
    });
  }

  importAdd.addEventListener('click', function () {
    incoming.forEach(function (u) {
      var s = (INDEX || {})[FAV.key(u)];
      FAV.add({ u: u, n: s ? s.n : domain(u), d: s ? s.d : '', c: s ? s.c : '' });
    });
    incoming = [];
    importWrap.hidden = true;
    try { history.replaceState(null, '', location.pathname); } catch (e) {}
    render();
  });

  var m = /^#\/l\/(.+)$/.exec(location.hash || '');
  if (m) {
    var urls = FAV.readToken(m[1]);
    if (urls.length) showImport(urls);
  }

  FAV.onChange(render);
  render();
})();
