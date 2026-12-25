/* The sign-in screen for actions.

   Pages stay public: nothing here runs until someone tries to do something that
   needs an identity - save a site, open a comparison, open the account page. Then
   a glass card in the site's own language asks for the one thing that is needed,
   the Google button is the primary action, and "Keep browsing" leaves without
   signing in.

   After a successful sign-in the person is returned to exactly what they were
   doing: the site they pressed save on is saved, the comparison they opened opens.

   Whether someone is signed in is cached in localStorage as idx-auth, written by
   this file and by the account page and the panel card whenever the auth state
   changes. That keeps a signed-out visitor from getting the screen on every tap,
   without loading the Firebase SDK on pages nobody signs in on. */

(function () {
  'use strict';
  var SDK = 'https://www.gstatic.com/firebasejs/10.12.2/';
  var KEY = 'idx-saved';
  var FLAG = 'idx-auth';

  var pending = null;
  var dialog = null;
  var lastFocus = null;
  var sdkReady = null;

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function signedIn() {
    try { return localStorage.getItem(FLAG) === 'in'; } catch (e) { return false; }
  }

  function setFlag(v) {
    try {
      if (v) localStorage.setItem(FLAG, v); else localStorage.removeItem(FLAG);
    } catch (e) {}
  }

  function localList() {
    try {
      var a = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(a) ? a.filter(function (x) { return x && typeof x.u === 'string' && x.u; }) : [];
    } catch (e) { return []; }
  }

  function keyOf(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }

  function merge(a, b) {
    var seen = {}, out = [];
    [a, b].forEach(function (list) {
      (list || []).forEach(function (item) {
        var k = keyOf(item && item.u);
        if (!k || seen[k]) return;
        seen[k] = 1;
        out.push({ u: item.u, n: item.n || '', d: item.d || '', c: item.c || '', s: item.s || '' });
      });
    });
    return out;
  }

  function load(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { reject(new Error('could not load ' + src)); };
      document.head.appendChild(s);
    });
  }

  function firebaseReady(cfg) {
    if (sdkReady) return sdkReady;
    sdkReady = load(SDK + 'firebase-app-compat.js')
      .then(function () { return load(SDK + 'firebase-auth-compat.js'); })
      .then(function () { return load(SDK + 'firebase-firestore-compat.js'); })
      .then(function () {
        var app = firebase.apps && firebase.apps.length ? firebase.app() : firebase.initializeApp(cfg);
        return app;
      });
    return sdkReady;
  }

  /* The Firebase config used to reach the gate only through panel.js, which
     sets window.__PANEL_FB__ when the drawer is opened. A save pressed on a page
     where the drawer was never opened therefore had no config, and the gate
     answered "Sign-in is not set up on this copy of the site yet." The gate now
     reads panel.json itself, next to this script, so every page can sign in. */
  var BASE = (function () {
    try {
      var s = document.currentScript;
      if (s && s.src) return s.src.replace(/[^/]*$/, '');
    } catch (e) {}
    return '';
  })();
  var cfgPromise = null;

  function config() {
    var boot = window.__PANEL_FB__;
    if (boot && boot.cfg) return boot.cfg;
    if (window.__FB__) return window.__FB__;
    return null;
  }

  function loadConfig() {
    var known = config();
    if (known) return Promise.resolve(known);
    if (cfgPromise) return cfgPromise;
    cfgPromise = fetch(BASE + 'panel.json', { cache: 'force-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { return d && d.fb ? d.fb : null; })
      .catch(function () { return null; });
    return cfgPromise;
  }

  /* ---------- the screen ---------- */

  function build() {
    var el = document.createElement('div');
    el.className = 'gate';
    el.id = 'gate';
    el.hidden = true;
    el.innerHTML =
      '<div class="gate-scrim" data-gate-close></div>' +
      '<div class="gate-card" role="dialog" aria-modal="true" aria-labelledby="gate-h" dir="ltr">' +
      '  <button class="gate-x" type="button" data-gate-close aria-label="Close">' +
      '    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg></button>' +
      '  <p class="gate-kicker">Sign in</p>' +
      '  <h2 class="gate-h" id="gate-h">Sign in to continue</h2>' +
      '  <p class="gate-why">Save sites with your Google account and they come back on any device.</p>' +
      '  <button class="gate-google" type="button" id="gate-google">' +
      '    <svg class="gate-g" viewBox="0 0 18 18" aria-hidden="true">' +
      '      <path fill="#4285F4" d="M17.6 9.2c0-.6-.1-1.2-.2-1.8H9v3.4h4.8a4.1 4.1 0 0 1-1.8 2.7v2.2h2.9c1.7-1.6 2.7-3.9 2.7-6.5z"/>' +
      '      <path fill="#34A853" d="M9 18c2.4 0 4.5-.8 6-2.2l-2.9-2.2c-.8.5-1.8.9-3.1.9a5.4 5.4 0 0 1-5.1-3.7H.9v2.3A9 9 0 0 0 9 18z"/>' +
      '      <path fill="#FBBC05" d="M3.9 10.8a5.4 5.4 0 0 1 0-3.5V5H.9a9 9 0 0 0 0 8.1l3-2.3z"/>' +
      '      <path fill="#EA4335" d="M9 3.6c1.3 0 2.5.5 3.4 1.3l2.6-2.6A9 9 0 0 0 .9 5l3 2.3A5.4 5.4 0 0 1 9 3.6z"/></svg>' +
      '    <span>Sign in with Google</span>' +
      '  </button>' +
      '  <p class="gate-note" id="gate-note"></p>' +
      '  <button class="gate-back" type="button" data-gate-close>Keep browsing</button>' +
      '</div>';
    document.body.appendChild(el);
    return el;
  }

  function open(reason, run) {
    pending = run || null;
    if (!dialog) dialog = build();
    lastFocus = document.activeElement;
    var head = dialog.querySelector('#gate-h');
    var why = dialog.querySelector('.gate-why');
    var note = dialog.querySelector('#gate-note');
    note.textContent = '';
    if (reason === 'save') {
      head.textContent = 'Sign in to save this site';
      why.textContent = 'Saved sites are kept with your Google account, so the list is the same on your phone and on your laptop.';
    } else if (reason === 'compare') {
      head.textContent = 'Sign in to compare tools';
      why.textContent = 'Comparisons are kept with your Google account. The index itself stays open to anyone.';
    } else if (reason === 'account') {
      head.textContent = 'Sign in to your account';
      why.textContent = 'Your saved list, your name and your photo live here. Without signing in the index works exactly as before.';
    } else {
      head.textContent = 'Sign in to continue';
      why.textContent = 'Save sites with your Google account and they come back on any device.';
    }
    dialog.hidden = false;
    document.documentElement.classList.add('gate-open');
    setTimeout(function () {
      var b = dialog.querySelector('#gate-google');
      if (b) b.focus();
    }, 30);
  }

  function close() {
    if (!dialog) return;
    dialog.hidden = true;
    document.documentElement.classList.remove('gate-open');
    pending = null;
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function runPending(user) {
    var act = pending;
    pending = null;
    if (!act) return;
    if (act.type === 'save') {
      var item = act.item;
      if (window.FAV && window.FAV.add) window.FAV.add(item);
      var cfg = config();
      if (cfg && user) {
        firebaseReady(cfg).then(function (app) {
          var db = app.firestore();
          var ref = db.collection('users').doc(user.uid);
          return ref.get().then(function (snap) {
            var remote = snap.exists && snap.data() && Array.isArray(snap.data().saved) ? snap.data().saved : [];
            return ref.set({
              saved: merge(remote, localList()),
              updated: firebase.firestore.FieldValue.serverTimestamp()
            }, { merge: true });
          });
        }).catch(function () {});
      }
    } else if (act.type === 'go' && act.href) {
      location.href = act.href;
    }
  }

  function signIn() {
    var note = dialog.querySelector('#gate-note');
    loadConfig().then(function (cfg) {
    if (!cfg) {
      note.textContent = 'Sign-in is not set up on this copy of the site yet.';
      return;
    }
    window.__FB__ = cfg;
    note.textContent = 'Opening Google…';
    firebaseReady(cfg).then(function (app) {
      var auth = app.auth();
      var provider = new firebase.auth.GoogleAuthProvider();
      return auth.signInWithPopup(provider).then(function (res) {
        setFlag('in');
        var user = res && res.user ? res.user : auth.currentUser;
        // run the action the gate interrupted BEFORE closing: close() drops
        // `pending`, so closing first threw the save away after a good sign-in
        runPending(user);
        close();
      }).catch(function (err) {
        if (err && err.code === 'auth/popup-closed-by-user') { note.textContent = ''; return; }
        note.textContent = 'Sign-in failed: ' + ((err && err.code) || 'unknown error') + '. Try again.';
      });
    }).catch(function () {
      note.textContent = 'Could not reach Google. Check the connection and try again.';
    });
    });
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

  function start() {
    // one capture-phase listener: an action that needs an identity opens the
    // screen instead of doing half the job and failing silently
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('[data-gate-close]')) { e.preventDefault(); close(); return; }
      if (t.closest('#gate-google')) { e.preventDefault(); signIn(); return; }

      if (signedIn()) return;

      // every real save control carries data-fav. The saved page's "Clear the
      // list" button shares the .btn-save class, so matching the class would
      // put the sign-in screen in front of clearing, which needs no identity.
      var save = t.closest('[data-fav]');
      if (save) {
        e.preventDefault();
        // fav.js listens on document in the capture phase too, so this has to
        // stop the other listener on the same target, not only the propagation
        e.stopImmediatePropagation();
        open('save', { type: 'save', item: itemFrom(save) });
        return;
      }
      var cmp = t.closest('a[href*="compare/"]');
      if (cmp) {
        e.preventDefault();
        e.stopImmediatePropagation();
        open('compare', { type: 'go', href: cmp.href });
      }
    }, true);

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && dialog && !dialog.hidden) close();
    });
  }

  start();

  window.GATE = { open: open, close: close, setFlag: setFlag };
})();
