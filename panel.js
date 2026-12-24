/* The side panel: every section and every category in one floating glass rail,
   with the account card pinned to the bottom.

   The markup is built here, not in the served HTML, because the same panel is on
   8,400+ pages and 7 KB of duplicated nav on every one of them would dwarf the
   pages themselves. The build writes panel.json once and injects only the
   toggle button and this script.

   Closed by default on every page load. Rail or full width is remembered. On a
   phone it is a drawer with a scrim; nothing is focus-trapped, Escape closes it,
   a tap outside closes it, and the page behind cannot scroll while it is open. */

const ICONS = {
  home: 'M2.6 7.6 8 2.6l5.4 5M4.2 6.6V13.2h7.6V6.6',
  news: 'M2.2 3.6h8.2v8.8H2.2zM10.4 6.2h3.4v6.2h-3.4M4.4 6.2h3.8M4.4 8.6h3.8M4.4 11h2.4',
  star: 'M8 2.2l1.7 3.6 3.9.5-2.9 2.7.8 3.9L8 11l-3.5 1.9.8-3.9L2.4 6.3l3.9-.5z',
  swap: 'M3.2 6h7.4l-2.2-2.2M12.8 10H5.4l2.2 2.2',
  cmp: 'M2.4 3.4h4.5v9.2H2.4zM9.1 3.4h4.5v9.2H9.1z',
  cat: 'M2.5 2.5h4.2v4.2H2.5zM9.3 2.5h4.2v4.2H9.3zM2.5 9.3h4.2v4.2H2.5zM9.3 9.3h4.2v4.2H9.3z',
};

const KEY_RAIL = 'idx-pnl-rail';

function svg(name, cls) {
  const d = ICONS[name] || ICONS.cat;
  return `<svg class="${cls || 'pnl-svg'}" viewBox="0 0 16 16" aria-hidden="true"><path d="${d}"/></svg>`;
}

function el(html) {
  const t = document.createElement('template');
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export function start() {
  const btn = document.getElementById('pnl-t');
  if (!btn || btn.dataset.wired === '1') return;
  btn.dataset.wired = '1';

  const up = btn.getAttribute('data-up') || '';
  const jsonHref = btn.getAttribute('data-json') || (up + 'panel.json');

  let panel = null;
  let scrim = null;
  let open = false;
  let loaded = false;
  let rail = false;
  let railMode = false;
  try { rail = localStorage.getItem(KEY_RAIL) === '1'; } catch (e) {}

  const wide = () => window.matchMedia('(max-width: 760px)').matches;

  // on a wide screen the panel takes the place of the site's own rail: same left
  // edge, same width, so it reads as that rail opened up rather than a second
  // one stacked on top of it
  let fullW = 0;

  function place() {
    if (!panel) return;
    panel.style.width = rail ? '74px' : '';
  }

  function build(data) {
    const sections = (data.sections || []).map((s) => (
      `<a class="pnl-i" href="${esc(up + s.href)}">${svg(s.icon)}<span class="pnl-l">${esc(s.label)}</span></a>`
    )).join('');
    const cats = (data.cats || []).map((c) => (
      `<a class="pnl-i pnl-c${c.child ? ' is-child' : ''}" href="${esc(up + c.href)}">` +
      `<span class="pnl-dot" aria-hidden="true"></span><span class="pnl-l">${esc(c.name)}</span>` +
      `<span class="pnl-n" dir="ltr">${esc(c.n)}</span></a>`
    )).join('');
    const counts = data.counts || {};
    const foot = (counts.sites && counts.cats)
      ? `<p class="pnl-foot"><span dir="ltr">${esc(counts.sites)}</span> sites &middot; ` +
        `<span dir="ltr">${esc(counts.cats)}</span> categories</p>` : '';

    scrim = el('<div class="pnl-scrim" hidden></div>');
    panel = el(`<aside class="pnl" id="pnl" aria-label="Menu" data-open="0"${rail ? ' data-mode="rail"' : ' data-mode="full"'}>
      <div class="pnl-dots" aria-hidden="true"><i></i><i></i><i></i></div>
      <div class="pnl-head">
        <span class="pnl-title">Menu</span>
        <button class="pnl-x-t" type="button" aria-label="Close menu" title="Close menu">
          <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>
        </button>
        <button class="pnl-rail-t" type="button" aria-label="Narrow the menu" aria-pressed="${rail ? 'true' : 'false'}" title="Narrow the menu">
          <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M9.5 4 6 8l3.5 4"/></svg>
        </button>
      </div>
      <div class="pnl-scroll">
        <nav class="pnl-nav" aria-label="Sections">${sections}</nav>
        <div class="pnl-div" role="presentation"></div>
        <p class="pnl-h">Categories</p>
        <nav class="pnl-cats" aria-label="Categories">${cats}</nav>
        ${foot}
      </div>
      <div class="pnl-acct" data-panel-acct>
        <a class="pnl-signin" href="${esc(up + 'account/')}">
          <span class="pnl-av pnl-av-ph" aria-hidden="true">
            <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 8.4a2.7 2.7 0 1 0 0-5.4 2.7 2.7 0 0 0 0 5.4zM2.9 13.6c0-2.2 2.3-3.6 5.1-3.6s5.1 1.4 5.1 3.6"/></svg>
          </span>
          <span class="pnl-l">Sign in with Google</span>
          <span class="pnl-chev" aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M6 3.5 10.5 8 6 12.5"/></svg></span>
        </a>
      </div>
    </aside>`);
    document.body.appendChild(scrim);
    document.body.appendChild(panel);

    panel.querySelector('.pnl-rail-t').addEventListener('click', () => {
      rail = !rail;
      railMode = rail;
      panel.dataset.mode = rail ? 'rail' : 'full';
      panel.querySelector('.pnl-rail-t').setAttribute('aria-pressed', rail ? 'true' : 'false');
      place();
      try { localStorage.setItem(KEY_RAIL, rail ? '1' : '0'); } catch (e) {}
    });

    scrim.addEventListener('click', () => setOpen(false));
    const closeBtn = panel.querySelector('.pnl-x-t');
    if (closeBtn) closeBtn.addEventListener('click', () => setOpen(false));

    // following a link closes the drawer instead of leaving it over the new page
    panel.addEventListener('click', (e) => {
      if (e.target.closest('a') && wide()) setOpen(false);
    });

    // the account card is the only part that needs the network, so it loads when
    // the panel is first opened, and only when the build wrote a config.
    // A plain module script tag, not import(): a dynamic import of a same-origin
    // module is refused in some browsers, and the card then silently never
    // mounts, which is how the signed-in card failed to appear.
    if (data.fb && !document.getElementById('pnl-auth-s')) {
      window.__PANEL_FB__ = { cfg: data.fb, up };
      const t = document.createElement('script');
      t.id = 'pnl-auth-s';
      t.src = up + 'panel-auth.js' + (data.pv ? '?v=' + data.pv : '');
      document.head.appendChild(t);
    }
  }

  function setOpen(next) {
    if (next === open) return;
    open = next;
    if (panel) {
      panel.dataset.open = open ? '1' : '0';
      panel.setAttribute('aria-hidden', open ? 'false' : 'true');
      if (open) place();
    }
    if (scrim) scrim.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.documentElement.classList.toggle('pnl-open', open);
    if (!open && panel && panel.contains(document.activeElement)) btn.focus();
  }

  async function toggle() {
    if (!loaded) {
      loaded = true;
      try {
        const res = await fetch(jsonHref, { cache: 'force-cache' });
        build(await res.json());
      } catch (e) {
        loaded = false;
        return;
      }
    }
    setOpen(!open);
  }

  btn.addEventListener('click', (e) => { e.preventDefault(); toggle(); });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && open) { setOpen(false); }
  });

  // a tap anywhere outside closes it, which is the only way out on a phone
  document.addEventListener('click', (e) => {
    if (!open) return;
    if (panel && panel.contains(e.target)) return;
    if (btn.contains(e.target)) return;
    setOpen(false);
  });

  window.addEventListener('resize', () => {
    if (scrim) scrim.hidden = !open;
    if (open) place();
    document.documentElement.classList.toggle('pnl-open', open);
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', start);
} else {
  start();
}
