import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ENTRY, INWARD, KIND, OPENING, TRADES, USES, alone, openingsOf, roomLights, roomLightsOf, litShare, tradeAt, useAt } from '../viewer/window-math.js';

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
test('an opening gives each corner its place: how far inward, how high and how far across, whichever way the wall runs', () => {
  const quad = (a, b, c, d) => [a, b, c, a, c, d].flat();
  for (const turn of [0, 0.7, 2.5, 4]) {
    const at = (s, y, deep) => [30 + s * Math.cos(turn) + deep * Math.sin(turn), y, -12 - s * Math.sin(turn) + deep * Math.cos(turn)]; // the street is where `deep` is under 0
    const put = (...p) => quad(...p.map(q => at(...q))), W = 8, H = 4, D = 5; // the five faces of royal.py hole, seen from inside
    const box = [put([0, 0, 0], [0, 0, D], [0, H, D], [0, H, 0]), put([W, 0, D], [W, 0, 0], [W, H, 0], [W, H, D]), put([0, H, D], [W, H, D], [W, H, 0], [0, H, 0]), put([0, 0, 0], [W, 0, 0], [W, 0, D], [0, 0, D]), put([W, 0, D], [0, 0, D], [0, H, D], [W, H, D])];
    const faced = box.map(f => { const [a, b, c] = [0, 1, 2].map(i => f.slice(3 * i, 3 * i + 3)), e = b.map((v, k) => v - a[k]), g = c.map((v, k) => v - a[k]), n = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]], mid = at(W / 2, H / 2, D / 2); return n.reduce((t, v, k) => t + v * (mid[k] - a[k]), 0) > 0 ? f : [0, 2, 1, 3, 5, 4].flatMap(i => f.slice(3 * i, 3 * i + 3)); });
    const xyz = new Float32Array(faced.flat()), out = openingsOf({ xyz, index: null }), seen = new Set(), sides = new Set();
    for (let v = 0; v < xyz.length / 3; v++) {
      const [x, y, z] = xyz.subarray(3 * v), deep = (x - 30) * Math.sin(turn) + (z + 12) * Math.cos(turn), [inward, mark, up, across] = out.subarray(4 * v);
      assert.equal(mark, OPENING); assert.equal(up, y > 1 ? 255 : 0); assert.ok(Math.abs(inward - 255 * deep / INWARD) < 1); assert.ok(across === 0 || across === 254);
      const s = (x - 30) * Math.cos(turn) - (z + 12) * Math.sin(turn); sides.add(`${s > 1} ${across > 1}`); seen.add(`${inward} ${up} ${across}`);
    }
    assert.equal(seen.size, 8, 'its eight corners'); assert.equal(sides.size, 2, 'one side is one end of the scale');
  }
});
test('a flat dark wall behind an opening stands a little inward, and the glass beside it has the light it has alone', () => {
  const dark = { xyz: new Float32Array(pane(0, 0, 20, 3)), index: null, open: true }, glass = { xyz: new Float32Array(pane(0, 5)), index: null };
  const [a, b] = roomLightsOf([dark, glass]); assert.ok(a[0] > 0 && a[0] === a[4]); assert.equal(a[1], OPENING);
  assert.deepEqual([...b], [...roomLightsOf([glass])[0]]); assert.notEqual(b[1], OPENING);
});
test('an instanced pane is one window by itself in a detail level: no hall and no stair of a deck stands behind it', () => {
  const all = Array.from({ length: 300 }, (_, i) => alone(i * 1.7, i % 9, -i)); assert.ok(all.every(([a, b]) => a <= 255 && b >> 6 === KIND.home)); assert.ok(new Set(all.map(r => r[0])).size > 100);
});
test('a wide window under a round arch is the hall of a church, not a shop', () => {
  const round = (x, wide, foot, head, z = 7110) => { const r = wide / 2, top = Array.from({ length: 9 }, (_, i) => [x + r + r * Math.cos(i * Math.PI / 8), head - r + r * Math.sin(i * Math.PI / 8)]), ring = [[x, foot], [x + wide, foot], ...top]; return ring.slice(2).flatMap((c, i) => [ring[0], ring[i + 1], c]).flatMap(([a, b]) => [a, b, z]); };
  const [church, shop] = roomLightsOf([{ xyz: new Float32Array(round(0, 2, 1, 5)), index: null }, { xyz: new Float32Array(pane(-246.5, 1, 3, 3, 7592)), index: null }]); assert.equal(church[1] >> 6, KIND.hall); assert.ok((church[1] & 63) < 32); assert.equal(shop[1] >> 6, KIND.shop);
  const [hx, hz] = USES.home[0], inHall = round(hx, 2, 1, 5, hz); assert.equal(roomLights(new Float32Array(inHall), null)[1] >> 6, KIND.home, 'none in a residence hall');
  const night = church[0] / 255; assert.ok(night < litShare(20) && night > litShare(2), 'lit in the evening and dark after midnight');
});
test('what a building of the campus is for sets its light: students are in, lecture rooms are empty, the stairs of a deck are white', () => {
  for (const [use, list] of Object.entries(USES)) for (const [x, z] of list) assert.equal(useAt(x, z), use, `${use} ${x} ${z}`);
  const halls = JSON.parse(readFileSync(new URL('../viewer/places.json', import.meta.url), 'utf8')).places.filter(p => p.tags?.building === 'dormitory');
  assert.ok(halls.length > 10); for (const p of halls) assert.equal(useAt(p.x, p.z), 'home', `${p.name} is a residence hall on the map: no room may be drawn behind its glass, so it belongs in USES`);
  const plan = JSON.parse(readFileSync(new URL('../tools/town/bloomfield/plan.json', import.meta.url), 'utf8')).buildings; // its z runs north from 7040
  for (const id of ['786595789', '1288467568', '786603378', '786595799', '786595802', '1288467573', '1288467571']) for (const [ring] of plan.find(b => String(b.id) === id).body) for (const [x, y] of ring) assert.equal(useAt(x, 7040 - y), 'home', `a corner of residence hall ${id} in Bloomfield at ${x}, ${7040 - y}`);
  assert.equal(useAt(-82, 7309), null, 'a shop in Bloomfield has none');
  const lit = ([x, z], share) => { const a = lights(Array.from({ length: 400 }, (_, i) => pane(x - 12 + (i % 20) * 1.35, Math.floor(i / 20) * 4, 0.9, 1.4, z))); return a.filter(p => p.on < share * 255).length / a.length; };
  const evening = litShare(20), home = lit(USES.home[0], evening), teach = lit(USES.teach[3], evening), deck = lit(USES.deck[0], litShare(4));
  assert.ok(home > 0.78 && home < 0.92, `${home}`); assert.ok(teach > 0.14 && teach < 0.3, `${teach}`); assert.equal(deck, 1);
  const look = c => lights([pane(c[0], 5, 0.9, 1.4, c[1])])[0].room.split(',')[1], n = +look(USES.home[0]), o = +look(USES.teach[3]), d = +look(USES.deck[0]);
  const [hx, hz] = USES.home[0], lobby = lights([pane(hx, 0, 4, 2.6, hz)])[0].room.split(',')[1] >> 6; assert.equal(lobby, KIND.home, 'no room is drawn behind the large glass of a residence hall');
  assert.ok(n >= 32 && n < 64 && o < 32, 'a student\'s window and a lecture room have different numbers'); assert.equal(d >> 6, KIND.hall); assert.ok((d & 63) < 12);
});
test('a shop has the room of its trade, each front its own, and large glass where no shop is known is an entrance', () => {
  const kinds = Object.keys(TRADES); for (const [k, list] of Object.entries(TRADES)) for (const [x, z] of list) assert.equal(kinds[tradeAt(x, z)], k, `${k} ${x} ${z}`);
  assert.equal(tradeAt(400, 7000), null);
  const look = (x, z) => +lights([pane(x - 1.5, 0.4, 3, 2.6, z)])[0].room.split(',')[1], [x, z] = TRADES.eat[0]; assert.equal(look(x, z) >> 6, KIND.shop); assert.equal(kinds[look(x, z) >> 4 & 3], 'eat');
  const room = (...p) => +lights([pane(...p)])[0].room.split(',')[1];
  for (const wide of [2, 4]) { const door = room(400, 0, wide, 2.6, 7000); assert.equal(door >> 6, KIND.hall); assert.ok((door & 63) >= ENTRY && (door & 63) < ENTRY + 8, 'no goods and no sign behind the door of a house'); }
  assert.equal(room(400, 1, 3.2, 1.9, 7000) >> 6, KIND.home, 'the wide window of a living room has curtains like the others');
});
