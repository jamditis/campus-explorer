import test from 'node:test';
import assert from 'node:assert/strict';
import { createCardPatch } from '../viewer/card-patch.js';
import { COMES, GOES, WIDE, OFF, patchOf, patchAt, glowAt, breathes } from '../viewer/patch-math.js';

const ids = Array.from({ length: 200 }, (_, i) => `room-${i}`);

test('a patch holds its thing, and never has it in the middle', () => {
  for (const id of ids) { const p = patchOf(id, { x: 10, z: -20 }), d = Math.hypot(p.x - 10, p.z + 20); assert.ok(d >= OFF[0] - 1e-9 && d <= OFF[1] + 1e-9 && d < WIDE, `${id}: ${d}`); }
});
test('a patch is the same each time, and things do not share a side', () => {
  assert.deepEqual(patchOf('a', { x: 1, z: 2 }), patchOf('a', { x: 1, z: 2 }));
  const quarters = [0, 0, 0, 0]; for (const id of ids) { const p = patchOf(id, { x: 0, z: 0 }); quarters[(p.x > 0 ? 1 : 0) + (p.z > 0 ? 2 : 0)]++; }
  assert.ok(Math.min(...quarters) > ids.length / 8, String(quarters));
});
test('the nearest patch comes at COMES, and the one that is out stays until GOES', () => {
  const a = { id: 'a', x: 0, z: 0 }, b = { id: 'b', x: 60, z: 0 }, at = x => ({ x, z: 0 });
  assert.equal(patchAt([a], at(-COMES - 0.1)), null);
  assert.equal(patchAt([a], at(-COMES)), a);
  assert.equal(patchAt([a], at(-GOES + 0.1), a), a);
  assert.equal(patchAt([a], at(-GOES - 0.1), a), null);
  assert.equal(patchAt([a, b], at(29)), a); assert.equal(patchAt([a, b], at(31)), b);
  assert.equal(patchAt([a, b], at(31), a), a, 'no flicker halfway between two');
  assert.equal(patchAt([b], at(31), a), b, 'the one that is gone gives way');
});
test('a patch breathes three times and then stands still; with reduced motion it only stands', () => {
  const seen = []; let end = 0; for (let t = 0; breathes(t); t += 0.01) { seen.push(glowAt(t)); end = t; }
  assert.equal(seen[0], 0); assert.ok(seen.every(g => g >= 0 && g <= 1));
  assert.ok(seen.every((g, i) => !i || Math.abs(g - seen[i - 1]) < 0.03), 'no jump'); assert.ok(Math.abs(glowAt(end) - glowAt(1e6)) < 0.01);
  assert.equal(seen.filter((g, i) => i && g > seen[i - 1] && g >= (seen[i + 1] ?? 0) && g > 0.95).length, 3);
  for (const t of [0, 1, 5, 99]) assert.equal(glowAt(t, true), glowAt(1e6));
});

/** A walker at the card of `open`, with the lists that are in so far. */
function page(rooms) {
  const on = {}, seen = [], app = {
    cards: { sets: [{ cards: [{ id: 'one', room: 'bench' }, { id: 'two', room: 'house' }] }], record: { found: {} } }, smallRooms: rooms && { rooms }, state: { mode: 'walk' }, player: { placed: true, busy: false, position: { x: 0, z: 0 } },
    on(e, f) { (on[e] ??= []).push(f); }, emit(e, d) { if (e === 'patch') seen.push(d.patch?.id ?? null); for (const f of on[e] ?? []) f(d); },
  };
  return { app, seen };
}
const bench = { id: 'bench', open: true, card: { at: [5, 1, 5] } }, house = { id: 'house', card: { at: [1, 1, 1] } };
test('a card outdoors has a patch on foot until it is found, and a card behind a door has none', () => {
  const { app, seen } = page([house, bench]); createCardPatch(app); assert.deepEqual(seen, ['bench']);
  app.emit('camera'); assert.equal(seen.length, 1, 'no second event for the same patch');
  app.state.mode = 'orbit'; app.emit('mode'); app.state.mode = 'walk'; app.emit('mode'); assert.deepEqual(seen, ['bench', null, 'bench']);
  app.cards.record = { found: { one: '2027-01-02' } }; app.emit('card'); assert.deepEqual(seen.slice(3), [null]);
});
test('a walker who stands still gets the patch when the list of rooms comes late, and a late map can ask for it', () => {
  const { app, seen } = page(null); createCardPatch(app); assert.deepEqual([seen, app.cardPatch.now], [[], null]);
  app.smallRooms = { rooms: [bench] }; app.emit('room', { id: 'bench' }); assert.deepEqual(seen, ['bench']); assert.equal(app.cardPatch.now.id, 'bench');
});
