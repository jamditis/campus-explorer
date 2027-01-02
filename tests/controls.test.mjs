// The one list of controls: each row has its function, and no two share a name or a key.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CONTROLS, controlOf, tip } from '../viewer/controls.js';
import { walkerOf } from '../viewer/avatar-math.js';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), page = read('index.html');

test('no id and no key stands twice', () => {
  for (const field of ['id', 'key', 'shown']) { const all = CONTROLS.map(c => c[field]).filter(Boolean); assert.deepEqual(all.filter((v, i) => all.indexOf(v) !== i), [], field); }
});
test('a key has the sign that the help shows, and a control can be reached', () => {
  for (const c of CONTROLS) { assert.equal(!!c.key, !!c.shown, c.id); assert.ok(c.part || c.key, c.id); }
});
test('each part has its group in the page, and what a control opens is there', () => {
  for (const c of CONTROLS) for (const id of [c.part && `menu-${c.part}`, c.opens].filter(Boolean)) assert.ok(page.includes(`id="${id}"`), `${c.id}: ${id}`);
});
test('a control that not every place has names places of the menu', () => {
  const all = CONTROLS.filter(c => c.part === 'place').map(c => c.id);
  for (const c of CONTROLS.filter(c => c.places)) assert.ok(c.places.length && c.places.every(p => all.includes(p)), c.id);
});
test('each figure but the own eyes is a character', () => {
  for (const c of CONTROLS.filter(c => c.part === 'figure').slice(1)) assert.equal(walkerOf(c.id), c.id);
});
test('the key with Shift is the row that asks for it, else the row of the bare key', () => {
  const at = (code, shiftKey) => controlOf({ code, shiftKey })?.id;
  assert.deepEqual([at('Slash', false), at('Slash', true), at('KeyU', true), at('KeyM', true), at('KeyP', false)], ['find', 'help', 'sky', 'map', undefined]);
});
test('a button and its tip are short', () => {
  for (const c of CONTROLS.filter(c => c.part)) { assert.ok(c.words.length <= 17, c.words); if (c.shown) assert.ok(tip(c).length <= 22, tip(c)); }
});
