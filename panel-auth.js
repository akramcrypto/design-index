/* The account card at the bottom of the side panel.

   Loaded only when the panel is opened, so a visitor who never opens it never
   downloads the Firebase SDK. It shows the Google photo and name when someone is
   signed in and a "Sign in with Google" control when nobody is, in the same slot.

   The saved list itself stays the account page's job: this card signs you in and
   points at that page. It does merge the browser's list into the account on a
   first sign-in here, because otherwise signing in from the panel would look like
   it did nothing to the stars already tapped on this device. */

const KEY = 'idx-saved';

let app = null;

function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function localList() {
  try {
    const a = JSON.parse(localStorage.getItem(KEY) || '[]');
    return Array.isArray(a) ? a.filter((x) => x && typeof x.u === 'string' && x.u) : [];
  } catch (e) { return []; }
}

function keyOf(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }

function merge(a, b) {
  const seen = new Set();
  const out = [];
  for (const item of [...a, ...b]) {
    const k = keyOf(item && item.u);
    if (!k || seen.has(k)) continue;
    seen.add(k);
    out.push({ u: item.u, n: item.n || '', d: item.d || '', c: item.c || '', s: item.s || '' });
  }
  return out;
}

function paint(slot, up, state) {
  if (state.status === 'in') {
    const u = state.user;
    const photo = u.photoURL
      ? `<img class="pnl-av" src="${esc(u.photoURL)}" alt="" referrerpolicy="no-referrer" width="30" height="30">`
      : '<span class="pnl-av pnl-av-ph" aria-hidden="true"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 8.4a2.7 2.7 0 1 0 0-5.4 2.7 2.7 0 0 0 0 5.4zM2.9 13.6c0-2.2 2.3-3.6 5.1-3.6s5.1 1.4 5.1 3.6"/></svg></span>';
    slot.innerHTML = `<a class="pnl-user" href="${esc(up + 'account/')}" title="Your account">${photo}` +
      `<span class="pnl-l"><b>${esc(u.displayName || 'Signed in')}</b>` +
      `<small dir="ltr">${esc(u.email || '')}</small></span>` +
      '<span class="pnl-chev" aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M6 3.5 10.5 8 6 12.5"/></svg></span></a>';
    return;
  }
  slot.innerHTML = `<a class="pnl-signin" href="${esc(up + 'account/')}">` +
    '<span class="pnl-av pnl-av-ph" aria-hidden="true"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 8.4a2.7 2.7 0 1 0 0-5.4 2.7 2.7 0 0 0 0 5.4zM2.9 13.6c0-2.2 2.3-3.6 5.1-3.6s5.1 1.4 5.1 3.6"/></svg></span>' +
    '<span class="pnl-l">Sign in with Google</span>' +
    '<span class="pnl-chev" aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M6 3.5 10.5 8 6 12.5"/></svg></span></a>';
}

export async function mount(slot, cfg, up) {
  if (!slot || slot.dataset.mounted === '1') return;
  slot.dataset.mounted = '1';

  let auth;
  let db;
  try {
    const [{ initializeApp, getApps, getApp }, authMod, fsMod] = await Promise.all([
      import('https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js'),
      import('https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js'),
      import('https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js'),
    ]);
    app = getApps().length ? getApp() : initializeApp(cfg);
    auth = authMod.getAuth(app);
    db = fsMod.getFirestore(app);
    try { await authMod.setPersistence(auth, authMod.browserLocalPersistence); } catch (e) {}

    authMod.onAuthStateChanged(auth, (user) => {
      if (!user) { paint(slot, up, { status: 'out' }); return; }
      paint(slot, up, { status: 'in', user });
      // the account page owns the saved list when it is the page you are on
      if (window.__ACCT__) return;
      const ref = fsMod.doc(db, 'users', user.uid);
      fsMod.getDoc(ref).then((snap) => {
        const remote = snap.exists() && Array.isArray(snap.data().saved) ? snap.data().saved : [];
        const merged = merge(remote, localList());
        return fsMod.setDoc(ref, { saved: merged, updated: fsMod.serverTimestamp() }, { merge: true });
      }).catch(() => {});
      if (window.FAV && window.FAV.onChange) {
        window.FAV.onChange((list) => {
          fsMod.setDoc(ref, { saved: list, updated: fsMod.serverTimestamp() }, { merge: true }).catch(() => {});
        });
      }
    });

    slot.addEventListener('click', async (e) => {
      const a = e.target.closest('a.pnl-signin');
      if (!a) return;
      e.preventDefault();
      const provider = new authMod.GoogleAuthProvider();
      try { await authMod.signInWithPopup(auth, provider); }
      catch (err) {
        if (err && err.code === 'auth/popup-closed-by-user') return;
        // the account page carries the full explanation; send them there
        location.href = up + 'account/';
      }
    });
  } catch (e) {
    // no config, offline, or a blocked CDN: leave the plain sign-in link in place
  }
}
