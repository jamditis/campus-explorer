import test from 'node:test';
import assert from 'node:assert/strict';
import { createHold } from '../viewer/hold.js';

test('a closed hold keeps work in order until it opens; an open one runs it at once', () => {
  const done = [], hold = createHold(true);
  hold.run(() => done.push(1)); hold.run(() => { done.push(2); hold.run(() => done.push(3)); });
  assert.deepEqual(done, []);
  hold.open(); assert.deepEqual(done, [1, 2, 3]); // work asked for while it opens runs too
  hold.open(); assert.deepEqual(done, [1, 2, 3]); // once
  hold.close(); hold.run(() => done.push(4)); assert.deepEqual(done, [1, 2, 3]);
  hold.open(); assert.deepEqual(done, [1, 2, 3, 4]);
});

test('what goes first is in before the rest starts, also when it fails', async () => {
  const done = [], hold = createHold(true);
  let landIn; const land = new Promise(r => { landIn = r; });
  hold.run(() => done.push('tools')); hold.run(() => { done.push('land'); return land; }, true); hold.run(() => done.push('paint'));
  hold.run(() => { done.push('canopy'); return Promise.reject(new Error('lost')); }, true);
  hold.open(); await new Promise(setImmediate); assert.deepEqual(done, ['land', 'canopy']);
  landIn(); await new Promise(setImmediate); assert.deepEqual(done, ['land', 'canopy', 'tools', 'paint']);
});

test('work asked for while the first part loads waits for it too, and a second close keeps the rest', async () => {
  const done = [], hold = createHold(true), settle = () => new Promise(setImmediate);
  let landIn; hold.run(() => new Promise(r => { landIn = r; }), true); hold.run(() => done.push('tools'));
  hold.open(); hold.run(() => done.push('finds')); hold.run(() => done.push('farcover'), true); hold.open();
  await settle(); assert.deepEqual(done, ['farcover']);
  hold.close(); landIn(); await settle(); assert.deepEqual(done, ['farcover']);
  hold.open(); assert.deepEqual(done, ['farcover', 'tools', 'finds']);
});

test('a first part asked for while others load holds the rest back too', async () => {
  const done = [], hold = createHold(true), settle = () => new Promise(setImmediate);
  let landIn, farIn; hold.run(() => new Promise(r => { landIn = r; }), true); hold.run(() => done.push('tools'));
  hold.open(); hold.run(() => new Promise(r => { farIn = r; }), true);
  landIn(); await settle(); assert.deepEqual(done, []);
  farIn(); await settle(); assert.deepEqual(done, ['tools']);
});
