#!/usr/bin/env node
/* Prove the Firestore rules, without needing the live project.
 *
 *   cd /path/to/design-index
 *   firebase emulators:exec --only firestore --project demo-rules "node tools/rules_test.js"
 *
 * Each line below is a claim the rules make. A failure here means the rules do
 * not say what the site says they say.
 */
const fs = require('fs');
const path = require('path');
const {
  initializeTestEnvironment, assertFails, assertSucceeds,
} = require('@firebase/rules-unit-testing');
const {
  doc, getDoc, setDoc, deleteDoc, collection, getDocs, updateDoc,
} = require('firebase/firestore');

const ALICE = 'alice-uid-0001';
const BOB = 'bob-uid-0002';
const results = [];

function ok(name, pass, detail) {
  results.push({ name, pass, detail: detail || '' });
  console.log('%s %s%s', pass ? 'ok  ' : 'FAIL', name, detail ? '  ' + detail : '');
}

async function main() {
  const env = await initializeTestEnvironment({
    projectId: 'demo-rules',
    firestore: {
      rules: fs.readFileSync(path.join(__dirname, '..', 'firestore.rules'), 'utf8'),
      host: '127.0.0.1',
      port: 8081,
    },
  });

  // Bob's document exists, put there with the rules switched off
  await env.withSecurityRulesDisabled(async (ctx) => {
    await setDoc(doc(ctx.firestore(), 'users', BOB), { saved: [{ u: 'https://bob.example' }] });
  });

  const alice = env.authenticatedContext(ALICE).firestore();
  const bob = env.authenticatedContext(BOB).firestore();
  const anon = env.unauthenticatedContext().firestore();

  const save = { saved: [{ u: 'https://figma.com', n: 'Figma' }], updated: new Date() };

  await assertSucceeds(setDoc(doc(alice, 'users', ALICE), save));
  ok('a signed-in user writes their own document', true);

  await assertSucceeds(getDoc(doc(alice, 'users', ALICE)));
  ok('a signed-in user reads their own document', true);

  await assertFails(getDoc(doc(alice, 'users', BOB)));
  ok("a signed-in user cannot read another user's document", true);

  await assertFails(setDoc(doc(alice, 'users', BOB), { saved: [{ u: 'https://evil.example' }] }));
  ok("a signed-in user cannot write another user's document", true);

  await assertFails(deleteDoc(doc(alice, 'users', BOB)));
  ok("a signed-in user cannot delete another user's document", true);

  await assertFails(getDocs(collection(alice, 'users')));
  ok('the users collection cannot be listed', true);

  await assertFails(getDoc(doc(anon, 'users', ALICE)));
  ok('a signed-out visitor cannot read a user document', true);

  await assertFails(setDoc(doc(anon, 'users', ALICE), save));
  ok('a signed-out visitor cannot write a user document', true);

  await assertFails(setDoc(doc(alice, 'users', ALICE), { saved: [], admin: true }));
  ok('the document cannot carry fields beyond the saved list', true);

  await assertFails(setDoc(doc(alice, 'users', ALICE), { saved: 'not a list' }));
  ok('the saved field must be a list', true);

  await assertFails(setDoc(doc(alice, 'notes', 'n1'), { text: 'anything' }));
  ok('no other collection is writable', true);

  await assertFails(getDoc(doc(alice, 'notes', 'n1')));
  ok('no other collection is readable', true);

  await assertSucceeds(updateDoc(doc(alice, 'users', ALICE), { saved: [] }));
  ok('a user can empty their own saved list', true);

  await assertSucceeds(deleteDoc(doc(alice, 'users', ALICE)));
  ok('a user can delete their own document', true);

  // Bob's document survived everything Alice tried
  await env.withSecurityRulesDisabled(async (ctx) => {
    const snap = await getDoc(doc(ctx.firestore(), 'users', BOB));
    ok("the other user's document is untouched", snap.exists() && Array.isArray(snap.data().saved));
  });

  await env.cleanup();
  const failed = results.filter((r) => !r.pass).length;
  console.log('\n%d rules checks passed, %d failed', results.length - failed, failed);
  process.exit(failed ? 1 : 0);
}

main().catch((e) => {
  console.error('rules test crashed:', e && e.message ? e.message : e);
  process.exit(1);
});
