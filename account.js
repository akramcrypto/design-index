/* Account: Google sign-in and the saved list kept with the account.
   Loaded only on /account/ and on pages that show the account button.

   Nothing here runs unless the build injected a Firebase web config, so a site
   without one behaves exactly as it did before: favourites stay in the browser.
   The web config is public by design; the Firestore rules are what protect the
   data, and they only ever let a signed-in user touch their own document. */

import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js';
import {
  getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged, setPersistence, browserLocalPersistence
} from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js';
import {
  getFirestore, doc, getDoc, setDoc, onSnapshot, serverTimestamp, deleteDoc
} from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js';

const CFG = window.__FB__ || null;
const KEY = 'idx-saved';

function localList() {
  try {
    const a = JSON.parse(localStorage.getItem(KEY) || '[]');
    return Array.isArray(a) ? a.filter((x) => x && typeof x.u === 'string' && x.u) : [];
  } catch (e) { return []; }
}

// true while the account's copy is being written into the browser, so the star
// listener below does not bounce that same list straight back to Firestore
let applying = false;

function saveLocal(list) {
  try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) {}
  if (window.FAV && window.FAV.sync) {
    applying = true;
    try { window.FAV.sync(); } finally { applying = false; }
  }
}

function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function keyOf(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }

// Every removal this device or the account remembers, newest timestamp wins.
function tombstones(...maps) {
  const out = {};
  for (const m of maps) {
    for (const k of Object.keys(m || {})) {
      const v = Number(m[k]) || 0;
      if (!out[k] || v > out[k]) out[k] = v;
    }
  }
  return out;
}

// The union of what the account has and what this device has, minus anything
// removed later than it was added. A plain union put removed sites straight
// back on the next page load, which is why removing never stuck.
function merge(a, b, gone) {
  const seen = new Set();
  const out = [];
  const dead = gone || {};
  for (const item of [...a, ...b]) {
    const k = keyOf(item && item.u);
    if (!k || seen.has(k)) continue;
    const t = Number(item.t) || 0;
    if (dead[k] && !(t > dead[k])) continue;
    seen.add(k);
    out.push({ u: item.u, n: item.n || '', d: item.d || '', c: item.c || '', s: item.s || '', t });
  }
  return out;
}

function localRemoved() {
  return (window.FAV && window.FAV.removed) ? window.FAV.removed() : {};
}

function paint(state) {
  const root = document.getElementById('acct');
  if (!root) return;
  const { status, user, error, saved } = state;
  root.dataset.state = status;
  const who = root.querySelector('[data-who]');
  const btn = root.querySelector('[data-signin]');
  const out = root.querySelector('[data-signout]');
  const note = root.querySelector('[data-note]');
  const list = root.querySelector('[data-list]');
  const del = root.querySelector('[data-delete]');
  const savedBlock = root.querySelector('[data-saved-block]');
  if (savedBlock) savedBlock.hidden = status !== 'in';

  if (status === 'unconfigured') {
    note.textContent = 'Sign-in is not set up on this copy of the site yet. Everything you save stays in this browser.';
    btn.hidden = true;
    return;
  }
  if (status === 'loading') {
    note.textContent = 'Checking your session…';
    return;
  }
  if (status === 'out') {
    who.innerHTML = '<p class="acct-lead">Save sites with your Google account and they come back on any device. Without signing in, the list stays in this browser exactly as it is now.</p>';
    btn.hidden = false;
    out.hidden = true;
    if (del) del.hidden = true;
    note.textContent = error || '';
    if (list) list.innerHTML = '';
    return;
  }
  // signed in
  const photo = user.photoURL
    ? `<img class="acct-photo" src="${esc(user.photoURL)}" alt="" referrerpolicy="no-referrer" width="56" height="56">`
    : '<span class="acct-photo acct-photo-ph" aria-hidden="true"></span>';
  who.innerHTML = `${photo}<div><p class="acct-name">${esc(user.displayName || 'Signed in')}</p>
    <p class="acct-mail" dir="ltr">${esc(user.email || '')}</p></div>`;
  btn.hidden = true;
  out.hidden = false;
  if (del) del.hidden = false;
  note.textContent = saved.length
    ? `${saved.length} saved ${saved.length === 1 ? 'site' : 'sites'}, kept with your account.`
    : 'Nothing saved yet. Tap the star on any site and it lands here, on every device you sign in on.';
  if (list) {
    list.innerHTML = saved.map((s) => `<li class="saved-item"><div>
      <a class="sv-n" href="${esc(s.s || s.u)}" rel="noopener" target="_blank">${esc(s.n || s.u)}</a>
      ${s.d ? `<span class="sv-d">${esc(s.d)}</span>` : ''}
      <span class="sv-m" dir="ltr">${esc((s.u || '').replace(/^https?:\/\//, '').replace(/\/$/, ''))}</span>
      </div></li>`).join('');
  }
}

async function start() {
  const root = document.getElementById('acct');
  if (!root) return;
  if (!CFG) { paint({ status: 'unconfigured' }); return; }
  paint({ status: 'loading' });

  const app = initializeApp(CFG);
  const auth = getAuth(app);
  const db = getFirestore(app);
  try { await setPersistence(auth, browserLocalPersistence); } catch (e) {}

  const userDoc = (uid) => doc(db, 'users', uid);
  let unsub = null;

  async function syncFor(user) {
    const ref = userDoc(user.uid);
    let remote = [];
    let remoteGone = {};
    try {
      const snap = await getDoc(ref);
      if (snap.exists()) {
        const d = snap.data() || {};
        if (Array.isArray(d.saved)) remote = d.saved;
        if (d.removed && typeof d.removed === 'object') remoteGone = d.removed;
      }
    } catch (e) {
      paint({ status: 'in', user, error: 'Could not read your list: ' + e.code, saved: localList() });
      return;
    }
    // first sign-in on this device: keep what is already here and what the account has,
    // but never resurrect something either side removed
    const gone = tombstones(remoteGone, localRemoved());
    const merged = merge(remote, localList(), gone);
    // tombstones that no longer hide anything are dropped so the map stays small
    const keepGone = {};
    for (const k of Object.keys(gone)) {
      if (!merged.some((i) => keyOf(i.u) === k)) keepGone[k] = gone[k];
    }
    saveLocal(merged);
    try {
      await setDoc(ref, { saved: merged, removed: keepGone, updated: serverTimestamp() }, { merge: true });
    } catch (e) {
      paint({ status: 'in', user, error: 'Could not save: ' + e.code, saved: merged });
      return;
    }
    paint({ status: 'in', user, saved: merged });
    if (unsub) unsub();
    unsub = onSnapshot(ref, (snap) => {
      const list = snap.exists() && Array.isArray(snap.data().saved) ? snap.data().saved : [];
      saveLocal(list);
      paint({ status: 'in', user, saved: list });
    }, () => {});
    // a star tapped on this device goes up to the account
    if (window.FAV && window.FAV.onChange) {
      window.FAV.onChange((list) => {
        if (applying) return;
        // push the removals too: a star taken off has to reach the account, not
        // only this browser's copy
        const gone = localRemoved();
        const keepGone = {};
        for (const k of Object.keys(gone)) {
          if (!list.some((i) => keyOf(i.u) === k)) keepGone[k] = gone[k];
        }
        setDoc(ref, { saved: list, removed: keepGone, updated: serverTimestamp() }, { merge: true }).catch(() => {});
        paint({ status: 'in', user, saved: list });
      });
    }
  }

  onAuthStateChanged(auth, (user) => {
    // keeps the sign-in screen for actions in step with the real session
    try { user ? localStorage.setItem('idx-auth', 'in') : localStorage.removeItem('idx-auth'); } catch (e) {}
    if (user) syncFor(user);
    else {
      if (unsub) { unsub(); unsub = null; }
      paint({ status: 'out' });
    }
  });

  const btn = root.querySelector('[data-signin]');
  if (btn) btn.addEventListener('click', async () => {
    const provider = new GoogleAuthProvider();
    try { await signInWithPopup(auth, provider); }
    catch (e) { paint({ status: 'out', error: e.code === 'auth/popup-closed-by-user' ? '' : ('Sign-in failed: ' + e.code) }); }
  });
  const out = root.querySelector('[data-signout]');
  if (out) out.addEventListener('click', () => signOut(auth));
  const del = root.querySelector('[data-delete]');
  if (del) del.addEventListener('click', async () => {
    const u = auth.currentUser;
    if (!u) return;
    if (!confirm('Delete the saved list stored with your account? Your list in this browser stays.')) return;
    try { await deleteDoc(userDoc(u.uid)); paint({ status: 'in', user: u, saved: [] }); }
    catch (e) { alert('Could not delete: ' + e.code); }
  });
}

start();
