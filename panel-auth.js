/* The account card at the bottom of the side panel.

   Loaded the first time the panel is opened, so a visitor who never opens it
   never downloads the Firebase SDK. It shows the Google photo and name when
   someone is signed in and a "Sign in with Google" control when nobody is, in
   the same slot, and it follows the auth state live: signing in or out anywhere
   repaints this card without a reload.

   A classic script, not a module: the panel is opened long after the page has
   parsed, and a module injected at that point is refused in some browsers, which
   left the card stuck on "Sign in with Google" after a real sign-in. The compat
   build of the SDK loads as plain scripts for the same reason.

   panel.js puts the config and the page's relative prefix on window.__PANEL_FB__
   before injecting this file. The saved list itself stays the account page's job:
   this card signs you in, and merges the browser's list into the account on a
   first sign-in here, because otherwise signing in from the panel would look like
   it did nothing to the stars already tapped on this device. */

(function () {
  var KEY = 'idx-saved';
  var SDK = 'https://www.gstatic.com/firebasejs/10.12.2/';

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function localList() {
    try {
      var a = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(a) ? a.filter(function (x) { return x && typeof x.u === 'string' && x.u; }) : [];
    } catch (e) { return []; }
  }

  function keyOf(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }

  function removedLocal() {
    try {
      var o = JSON.parse(localStorage.getItem('idx-removed') || '{}');
      return o && typeof o === 'object' ? o : {};
    } catch (e) { return {}; }
  }

  // union of the account's list and this browser's, minus anything removed after
  // it was added - a plain union brought removed sites back on the next load
  function merge(a, b, gone) {
    var seen = {};
    var out = [];
    var dead = gone || {};
    [a, b].forEach(function (list) {
      (list || []).forEach(function (item) {
        var k = keyOf(item && item.u);
        if (!k || seen[k]) return;
        var t = Number(item.t) || 0;
        if (dead[k] && !(t > dead[k])) return;
        seen[k] = 1;
        out.push({ u: item.u, n: item.n || '', d: item.d || '', c: item.c || '', s: item.s || '', t: t });
      });
    });
    return out;
  }

  function liveGone(gone, list) {
    var keep = {};
    Object.keys(gone || {}).forEach(function (k) {
      var still = (list || []).some(function (i) { return keyOf(i && i.u) === k; });
      if (!still) keep[k] = gone[k];
    });
    return keep;
  }

  var CHEV = '<span class="pnl-chev" aria-hidden="true"><svg viewBox="0 0 16 16">'
    + '<path d="M6 3.5 10.5 8 6 12.5"/></svg></span>';
  var AV_PH = '<span class="pnl-av pnl-av-ph" aria-hidden="true"><svg viewBox="0 0 16 16" aria-hidden="true">'
    + '<path d="M8 8.4a2.7 2.7 0 1 0 0-5.4 2.7 2.7 0 0 0 0 5.4zM2.9 13.6c0-2.2 2.3-3.6 5.1-3.6s5.1 1.4 5.1 3.6"/></svg></span>';

  function paint(slot, up, state) {
    if (state.status === 'in') {
      var u = state.user;
      var photo = u.photoURL
        ? '<img class="pnl-av" src="' + esc(u.photoURL) + '" alt="" referrerpolicy="no-referrer" width="30" height="30">'
        : AV_PH;
      slot.innerHTML = '<a class="pnl-user" href="' + esc(up + 'account/') + '" title="Your account">' + photo
        + '<span class="pnl-l"><b>' + esc(u.displayName || 'Signed in') + '</b>'
        + '<small dir="ltr">' + esc(u.email || '') + '</small></span>' + CHEV + '</a>';
      return;
    }
    slot.innerHTML = '<a class="pnl-signin" href="' + esc(up + 'account/') + '">' + AV_PH
      + '<span class="pnl-l">Sign in with Google</span>' + CHEV + '</a>';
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

  function start() {
    var slot = document.querySelector('[data-panel-acct]');
    var boot = window.__PANEL_FB__;
    if (!slot || !boot || !boot.cfg || slot.dataset.mounted === '1') return;
    slot.dataset.mounted = '1';
    var up = boot.up || '';

    load(SDK + 'firebase-app-compat.js')
      .then(function () { return load(SDK + 'firebase-auth-compat.js'); })
      .then(function () { return load(SDK + 'firebase-firestore-compat.js'); })
      .then(function () {
        var app = firebase.apps && firebase.apps.length ? firebase.app() : firebase.initializeApp(boot.cfg);
        var auth = app.auth();
        var db = app.firestore();
        auth.setPersistence(firebase.auth.Auth.Persistence.LOCAL).catch(function () {});

        auth.onAuthStateChanged(function (user) {
          // the sign-in screen for actions reads this flag instead of loading
          // the SDK on pages nobody signs in on
          try { user ? localStorage.setItem('idx-auth', 'in') : localStorage.removeItem('idx-auth'); } catch (e) {}
          if (!user) { paint(slot, up, { status: 'out' }); return; }
          paint(slot, up, { status: 'in', user: user });
          if (window.__ACCT__) return;
          var ref = db.collection('users').doc(user.uid);
          ref.get().then(function (snap) {
            var d = snap.exists && snap.data() ? snap.data() : {};
            var remote = Array.isArray(d.saved) ? d.saved : [];
            var gone = Object.assign({}, d.removed || {}, removedLocal());
            var merged = merge(remote, localList(), gone);
            return ref.set({ saved: merged, removed: liveGone(gone, merged), updated: firebase.firestore.FieldValue.serverTimestamp() }, { merge: true });
          }).catch(function () {});
          if (window.FAV && window.FAV.onChange) {
            window.FAV.onChange(function (list) {
              var gone = removedLocal();
              ref.set({ saved: list, removed: liveGone(gone, list), updated: firebase.firestore.FieldValue.serverTimestamp() }, { merge: true }).catch(function () {});
            });
          }
        });

        slot.addEventListener('click', function (e) {
          var a = e.target.closest && e.target.closest('a.pnl-signin');
          if (!a) return;
          e.preventDefault();
          var provider = new firebase.auth.GoogleAuthProvider();
          auth.signInWithPopup(provider).catch(function (err) {
            if (err && err.code === 'auth/popup-closed-by-user') return;
            location.href = up + 'account/';
          });
        });
      })
      .catch(function () {
        // offline or a blocked CDN: the plain sign-in link stays in place
        slot.dataset.mounted = '';
      });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
