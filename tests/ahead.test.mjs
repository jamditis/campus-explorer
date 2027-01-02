import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { bringAhead, wallpapers } from '../viewer/ahead.js';

test('every picture that is brought ahead is there, and each one once', () => {
  const all = wallpapers(); assert.ok(all.length > 10); assert.equal(new Set(all).size, all.length);
  for (const f of all) assert.ok(existsSync(new URL(`../${f}`, import.meta.url)), f);
});
/** An app that writes down what it is asked for. */
function app(saver = false) { const did = []; return { did, saver, wear: async () => did.push('wear'), expectBloomfield: () => did.push('town'), props: { load: async () => did.push('kit') } }; }
test('what both places need comes one after another while nobody has chosen, and a failure stops none of the rest', async () => {
  const a = app(), got = []; let busy = 0;
  const turn = async job => { assert.equal(busy++, 0); try { return await job(); } finally { busy--; } };
  await bringAhead(a, { chosen: () => false, turn, get: async f => { got.push(f); if (got.length === 2) throw new Error('lost'); } });
  assert.deepEqual(a.did, ['wear', 'town', 'kit']); assert.deepEqual(got, wallpapers());
});
test('after the choice, and with data saver on, nothing more comes ahead', async () => {
  const a = app(); let n = 0; assert.equal(await bringAhead(a, { chosen: () => n >= 3, turn: job => job(), get: async () => { n++; } }), 4); assert.deepEqual(a.did, ['wear']);
  const b = app(true); assert.equal(await bringAhead(b, { chosen: () => false, turn: job => job(), get: async () => {} }), 0); assert.deepEqual(b.did, []);
});
