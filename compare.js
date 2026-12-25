/* Compare: pick two or three tools and see them side by side.

   The facts come from compare/index.json, which the build writes from the same
   data the rest of the site uses. A row is only shown when at least one picked
   tool has a real value for it, so an unknown fact is left out rather than
   printed as a dash across the table.

   The choice lives in the URL (?a=figma&b=penpot), so a comparison can be
   linked, shared and reloaded. */

(function () {
  var up = '../';
  var items = {};
  var aliases = {};
  var picked = [];

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  // a tool listed twice in the index resolves to its real entry, so a link
  // from either of its pages still lands on the right column
  function canon(slug) {
    return items[slug] ? slug : (aliases[slug] && items[aliases[slug]] ? aliases[slug] : '');
  }

  function readUrl() {
    var p = new URLSearchParams(location.search);
    var out = [];
    ['a', 'b', 'c'].forEach(function (k) {
      var v = canon(p.get(k));
      if (v && out.indexOf(v) < 0) out.push(v);
    });
    return out.slice(0, 3);
  }

  function writeUrl() {
    var p = new URLSearchParams(location.search);
    ['a', 'b', 'c'].forEach(function (k, i) {
      if (picked[i]) p.set(k, picked[i]); else p.delete(k);
    });
    var q = p.toString();
    history.replaceState(null, '', location.pathname + (q ? '?' + q : ''));
  }

  function ar() {
    return document.documentElement.getAttribute('lang') === 'ar';
  }

  function render() {
    var chips = document.getElementById('cmp-chips');
    var table = document.getElementById('cmp-table');
    var note = document.getElementById('cmp-note');
    chips.innerHTML = picked.map(function (slug, i) {
      return '<span class="cmp-chip"><a href="' + up + 's/' + esc(slug) + '/">' + esc(items[slug].n) + '</a>'
        + '<button type="button" data-drop="' + i + '" aria-label="Remove ' + esc(items[slug].n) + '">'
        + '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 4.5l7 7M11.5 4.5l-7 7"/></svg></button></span>';
    }).join('');

    if (picked.length < 2) {
      table.hidden = true;
      note.hidden = false;
      note.textContent = picked.length
        ? (ar() ? 'أداة أخرى للمقارنة.' : 'One more to compare.')
        : (ar() ? 'اختر أداتين لتراهما جنبًا إلى جنب.' : 'Pick two tools to see them side by side.');
      return;
    }
    note.hidden = true;
    table.hidden = false;

    var rows = [
      ['Price', 'السعر', 'p', 'pa'],
      ['Category', 'الفئة', 'c', 'c'],
      ['Best at', 'الأفضل في', 'b', 'ba'],
      ['A real substitute for something else', 'بديل حقيقي لشيء آخر', 'w', 'wa'],
    ];

    var html = '<thead><tr><th scope="col" class="cmp-rowhead"></th>'
      + picked.map(function (slug) {
        var it = items[slug];
        return '<th scope="col"><a class="cmp-name" href="' + up + 's/' + esc(slug) + '/">' + esc(it.n) + '</a>'
          + '<span class="cmp-dom" dir="ltr">' + esc(it.d) + '</span></th>';
      }).join('') + '</tr></thead><tbody>';

    rows.forEach(function (row) {
      var label = ar() ? row[1] : row[0], en = row[2], alt = row[3];
      // in Arabic the page shows the Arabic value when the data has one
      var key = ar() ? alt : en;
      var any = picked.some(function (s) { return items[s][en] || items[s][alt]; });
      if (!any) return;
      html += '<tr><th scope="row" class="cmp-rowhead">' + esc(label) + '</th>';
      picked.forEach(function (s) {
        var v = items[s][key] || items[s][en] || '';
        html += '<td>' + (v ? esc(v) : '<span class="cmp-none">' + (ar() ? 'غير مسجل' : 'not recorded') + '</span>') + '</td>';
      });
      html += '</tr>';
    });

    // open source is only a row when the curated data says so for someone
    if (picked.some(function (s) { return items[s].o; })) {
      html += '<tr><th scope="row" class="cmp-rowhead">' + (ar() ? 'مفتوح المصدر' : 'Open source') + '</th>';
      picked.forEach(function (s) {
        html += '<td>' + (items[s].o ? (ar() ? 'نعم' : 'Yes') : '<span class="cmp-none">' + (ar() ? 'غير مذكور' : 'not stated') + '</span>') + '</td>';
      });
      html += '</tr>';
    }

    html += '<tr><th scope="row" class="cmp-rowhead">' + (ar() ? 'فتح' : 'Open') + '</th>';
    picked.forEach(function (s) {
      var it = items[s];
      html += '<td><a class="cmp-go" href="' + esc(it.u) + '" rel="noopener" target="_blank">'
        + esc(it.d) + ' <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 12 12 4M6.4 4H12v5.6"/></svg></a></td>';
    });
    html += '</tr></tbody>';
    table.innerHTML = html;
  }

  function add(slug) {
    slug = canon(slug);
    if (!slug || picked.indexOf(slug) >= 0) return;
    if (picked.length >= 3) picked.pop();
    picked.push(slug);
    writeUrl();
    render();
    var q = document.getElementById('cmp-q');
    q.value = '';
    document.getElementById('cmp-results').hidden = true;
    q.focus();
  }

  function search(term) {
    var box = document.getElementById('cmp-results');
    var t = term.trim().toLowerCase();
    if (!t) { box.hidden = true; box.innerHTML = ''; return; }
    var hits = [];
    Object.keys(items).forEach(function (slug) {
      var it = items[slug];
      if (it.n.toLowerCase().indexOf(t) < 0 && it.d.toLowerCase().indexOf(t) < 0) return;
      hits.push([slug, it]);
    });
    hits.sort(function (x, y) {
      var a = x[1].n.toLowerCase().indexOf(t), b = y[1].n.toLowerCase().indexOf(t);
      return a - b || x[1].n.localeCompare(y[1].n);
    });
    box.innerHTML = hits.slice(0, 8).map(function (h) {
      return '<li><button type="button" data-add="' + esc(h[0]) + '">'
        + '<span class="cmp-r-n">' + esc(h[1].n) + '</span>'
        + '<span class="cmp-r-d" dir="ltr">' + esc(h[1].d) + '</span>'
        + (h[1].p ? '<span class="cmp-r-p">' + esc(h[1].p) + '</span>' : '')
        + '</button></li>';
    }).join('') || '<li class="cmp-empty">Nothing in the index matches that.</li>';
    box.hidden = false;
  }

  fetch('index.json', { cache: 'no-cache' })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      items = d.items || {};
      aliases = d.aliases || {};
      picked = readUrl();
      render();

      var q = document.getElementById('cmp-q');
      var box = document.getElementById('cmp-results');
      q.addEventListener('input', function () { search(q.value); });
      q.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { box.hidden = true; return; }
        if (e.key !== 'Enter') return;
        var first = box.querySelector('[data-add]');
        if (first) { e.preventDefault(); add(first.getAttribute('data-add')); }
      });
      box.addEventListener('click', function (e) {
        var b = e.target.closest('[data-add]');
        if (b) add(b.getAttribute('data-add'));
      });
      document.getElementById('cmp-chips').addEventListener('click', function (e) {
        var b = e.target.closest('[data-drop]');
        if (!b) return;
        picked.splice(Number(b.getAttribute('data-drop')), 1);
        writeUrl();
        render();
      });
      document.addEventListener('click', function (e) {
        if (!box.hidden && !box.contains(e.target) && e.target !== q) box.hidden = true;
      });
      // fav.js owns the language switch on every page. Watching the document's
      // lang attribute is independent of who flipped it, and it is the moment
      // the Arabic values should replace the English ones.
      new MutationObserver(function () { render(); }).observe(document.documentElement,
        { attributes: true, attributeFilter: ['lang', 'dir'] });
    })
    .catch(function () {
      var note = document.getElementById('cmp-note');
      note.textContent = 'The comparison data did not load. Reload the page.';
    });
})();
