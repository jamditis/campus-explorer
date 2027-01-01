import test from 'node:test';
import assert from 'node:assert/strict';
import { KIND, roomLights, roomLightsOf, litShare } from '../viewer/window-math.js';

/** An upright pane on the wall z = `z`, two triangles without an index: [x, y] its lower left corner. */
const pane = (x, y, w = 1, h = 1.4, z = 0) => [[x, y], [x + w, y], [x + w, y + h], [x, y], [x + w, y + h], [x, y + h]].flatMap(([a, b]) => [a, b, z]);
/** Per pane: the room's two numbers, the height of its foot and head in the room, and the mark that it has a room. */
const lights = panes => {
  const out = roomLights(new Float32Array(panes.flat()), null);
  assert.equal(out.length, panes.length * 24);
  return panes.map((_, i) => { const v = [...out.subarray(24 * i, 24 * i + 24)]; return { room: `${v[0]},${v[1]}`, on: v[0], foot: v[2], head: v[10], mark: v[3] }; });
};

test('the panes of one window are one room, the next storey and the next window are others', () => {
  const [low, high, side, up, far] = lights([pane(0, 0), pane(0, 1.45), pane(1.1, 0), pane(0, 4), pane(7, 0)]);
  assert.equal(low.room, high.room, 'two sashes'); assert.equal(low.room, side.room, 'a double window');
  assert.notEqual(low.room, up.room, 'the storey above'); assert.notEqual(low.room, far.room, 'the next room along the wall');
  assert.deepEqual([low.foot, high.head, low.mark], [0, 255, 0], 'dark at the foot, bright at the head: the lamps hang from the ceiling');
  assert.ok(low.head > 110 && low.head < 135 && Math.abs(high.foot - low.head) < 8, 'and even across the sashes');
});
test('a long glass wall is many rooms, and what is lit does not depend on the order or the tile version', () => {
  const wall = Array.from({ length: 40 }, (_, i) => pane((i % 20) * 1.55, Math.floor(i / 20) * 3.7, 1.5, 3.6)), a = lights(wall);
  assert.ok(new Set(a.map(p => p.room)).size >= 10, `${new Set(a.map(p => p.room)).size} rooms`);
  const back = lights([...wall].reverse()).reverse(), moved = lights(wall.map(p => p.map(v => v + 0.0004)));
  const same = (p, q) => p.filter((v, i) => v.room === q[i].room).length;
  assert.ok(same(a, moved) >= 38, 'a fraction of a millimetre, as a detail level of the tile has it'); assert.equal(same(a, back), 40, 'any order of the triangles');
});
test('a hall stays lit, and about the share of the rooms that shall be lit is', () => {
  assert.equal(lights([pane(0, 0, 6.5, 5)])[0].on, 0, 'one pane larger than a room is a hall or a stair: its light stays on');
  const big = x => Array.from({ length: 9 }, (_, i) => pane(x + (i % 3) * 1.05, Math.floor(i / 3) * 1.45, 1, 1.4));
  assert.ok(lights([0, 9, 18, 27, 36, 45].flatMap(big)).every(p => p.on === 0), 'the tall windows of a hall light together');
  assert.equal(new Set(lights([0, 9, 18].flatMap(big)).map(p => p.room)).size, 1, 'in one colour');
  assert.ok(lights(Array.from({ length: 80 }, (_, i) => pane((i % 40) * 1.05, Math.floor(i / 40) * 3.65, 1, 3.6))).some(p => p.on > 0), 'a glass wall is no hall');
  const many = lights(Array.from({ length: 900 }, (_, i) => pane((i % 30) * 9, Math.floor(i / 30) * 9)));
  for (const share of [0.2, 0.5, 0.8]) { const lit = many.filter(p => p.on < share * 255).length / 900; assert.ok(Math.abs(lit - share) < 0.06, `${lit} for ${share}`); }
});
test('a door in a glass wall has the light of the pane it stands in', () => {
  // the Student Center's front: one pane 17 m wide and 8 m high, and three pairs of doors just before it
  const wall = pane(0, 0, 17, 8), doors = [4.2, 7, 9.8].flatMap(x => [pane(x, 0, 0.9, 2.1, 0.05), pane(x + 0.95, 0, 0.9, 2.1, 0.05)]);
  const all = lights([...doors, wall]), of = all.at(-1).room;
  assert.deepEqual(all.map(p => p.room), all.map(() => of), 'one light, whatever the hour');
  const inWall = lights([...doors, ...Array.from({ length: 12 }, (_, i) => pane(i * 1.5, 2.2, 1.45, 5))]);
  assert.ok(new Set(inWall.map(p => p.room)).size > 1, 'a wall of many panes keeps its rooms');
});
test('panes of two meshes that make one window have one light: a door leaf that opens, and the glass beside it', () => {
  const xyz = p => ({ xyz: new Float32Array(p), index: null }), side = pane(1, 0, 1, 2.1), leaf = pane(0, 0, 0.95, 2.1);
  const [a, b] = roomLightsOf([xyz(side), xyz(leaf)]), alone = roomLights(new Float32Array([...side, ...leaf]), null);
  assert.deepEqual([...a.subarray(0, 2)], [...b.subarray(0, 2)]); assert.deepEqual([...a, ...b], [...alone], 'as if they were one mesh');
});
test('evening rooms are lit, the small hours are dark, and the light changes a little at a time', () => {
  assert.ok(litShare(19) >= 0.5 && litShare(19) <= 0.7, 'about two thirds at dusk'); assert.ok(litShare(3) < 0.25 && litShare(3) > 0.05, 'stairs and corridors');
  for (let h = 0; h < 24; h += 0.05) assert.ok(Math.abs(litShare(h) - litShare((h + 0.05) % 24)) < 0.02, `at ${h}`);
});
test('the shape of its glass says what a room is: a shop at the pavement, a home over it, offices behind a glass wall', () => {
  const kind = p => +p.room.split(',')[1] >> 6, wall = Array.from({ length: 24 }, (_, i) => pane((i % 12) * 1.5, 12 + Math.floor(i / 12) * 3.9, 1.45, 3.85));
  const [shop, flat, picture, ...office] = lights([pane(0, 0.4, 4, 2.6), pane(0, 5, 1, 1.5), pane(6, 0.6, 1.9, 1.5), ...wall]).map(kind);
  assert.deepEqual([shop, flat, picture], [KIND.shop, KIND.home, KIND.home], 'the large window of a house is no shop');
  assert.ok(office.every(k => k === KIND.office));
  assert.equal(kind(lights([pane(0, 0, 1, 1), pane(0, 6, 4, 2.6)])[1]), KIND.home, 'large glass high up is no shop');
});
test('a vertex knows how far across its room it is, whichever way the wall runs, and never has the mark of no room', () => {
  const across = (panes, turn = false) => { const xyz = new Float32Array(panes.flat()); if (turn) for (let i = 0; i < xyz.length; i += 3) [xyz[i], xyz[i + 2]] = [xyz[i + 2], xyz[i]]; return Array.from({ length: xyz.length / 3 }, (_, v) => roomLights(xyz, null)[4 * v + 3]); };
  for (const turn of [false, true]) {
    const a = across([pane(0, 0), pane(1.1, 0)], turn); assert.deepEqual([a[0], a[1], a[6], a[7]], [0, 121, 133, 254], 'over both leaves of a double window');
    assert.ok(Math.max(...across(Array.from({ length: 20 }, (_, i) => pane(i * 1.55, 0, 1.5, 3.6)), turn)) <= 254);
  }
});
