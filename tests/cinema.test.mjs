import { campusTiles } from './campus-tiles.mjs';
import { builtRooms } from './built-rooms.mjs';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  ease, glide, planPlay, arcFor, walksFor, insideFor, poseAt, pathOf, spotsOf, lightMinutes, idleBlock, restoreOf,
  resample, smooth, LIGHT, MIDDLE_END, LITE_REACH, VIEWS, opening, closing,
} from '../viewer/cinema-math.js';
import { parsePaths, STREET, STEPS } from '../viewer/route-math.js';
import { parseRooms } from '../viewer/rooms-math.js';
import { flightLimit, clampToLimit } from '../viewer/flight-math.js';

const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}`, import.meta.url)));
const seeded = (seed = 1) => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// a small campus: five buildings, a lawn, a car park, and a footway grid 10 m apart with one street row and one
// column of steps
const PLACES = [
  { name: 'Hall A', kind: 'building', x: 0, z: 0, r: 30 },
  { name: 'Hall B', kind: 'building', x: 200, z: 0, r: 25 },
  { name: 'Far Hall', kind: 'building', x: 1500, z: 0, r: 40 },
  { name: 'Hall C', kind: 'building', x: 100, z: -100, r: 20 },
  { name: 'Hall D', kind: 'building', x: 250, z: 200, r: 20 },
  { name: 'The Green', kind: 'landmark', x: 100, z: 60, r: 40 },
  { name: 'Lot 1', kind: 'parking', x: -100, z: 0, r: 50 },
  { name: 'Shed', kind: 'building', x: 50, z: 50, r: 5 },
];
function grid() {
  const N = 50, nodes = [], edges = [], id = (i, j) => i * (N + 1) + j;
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) nodes.push(-150 + j * 10, -150 + i * 10);
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    if (j < N) edges.push([id(i, j), id(i, j + 1), i === 25 ? STREET : 0, 0]);
    if (i < N) edges.push([id(i, j), id(i + 1, j), j === 3 ? STEPS : 0, 0]);
  }
  return parsePaths({ nodes: nodes.flat(), edges });
}
const ROOM = { id: 'box', building: 'Hall A', ring: [[-20, -10], [20, -10], [20, 10], [-20, 10]], levels: [{ floor: 1, y: 140 }, { floor: 2, y: 144 }] };

test('glide: eased, with some speed left at each end for the cross-fade', () => {
  assert.equal(ease(0), 0); assert.equal(ease(1), 1); assert.equal(glide(0), 0); assert.equal(glide(1), 1); assert.equal(glide(2), 1);
  const d = 1e-4, v0 = (glide(d) - glide(0)) / d;
  assert.ok(v0 > 0.3 && v0 < 0.4, `end speed ${v0}`);
  for (let k = 0; k < 1; k += 0.05) assert.ok(glide(k + 0.05) > glide(k));
});

test('a play: the opening, a generated middle by kind, the closing; each seed a different play', () => {
  const plan = planPlay({ places: PLACES, volumes: [ROOM], graph: grid(), rng: seeded(3) });
  assert.equal(plan.opening.caption, 'Montclair State University');
  assert.equal(plan.closing.caption, 'The skyline after dark');
  const kinds = plan.middle.map(s => s.kind);
  assert.ok(kinds.includes('arc') && kinds.includes('walk') && kinds.includes('inside') && kinds.includes('view'), kinds.join());
  for (const s of plan.middle) {
    if (s.kind === 'walk') assert.equal(s.subject.kind, 'building', 'walks head for a building');
    if (s.kind === 'arc') assert.ok(s.subject.r >= 15, 'no arcs round a shed');
    assert.notEqual(s.subject?.kind, 'parking');
  }
  const inside = plan.middle.find(s => s.kind === 'inside');
  assert.ok(inside.fallbacks.length >= 1 && inside.fallbacks[0][0].eyeY !== inside.eyeY, 'the other storey is its fallback');
  // each place once
  const names = plan.middle.filter(s => s.subject?.name).map(s => s.subject.name);
  assert.equal(new Set(names).size, names.length);
  const again = planPlay({ places: PLACES, volumes: [ROOM], graph: grid(), rng: seeded(3) });
  assert.deepEqual(again.middle.map(s => s.caption), plan.middle.map(s => s.caption), 'a seed gives the same play');
  const other = [4, 5, 6, 7].map(n => planPlay({ places: PLACES, volumes: [ROOM], graph: grid(), rng: seeded(n) }).middle.map(s => `${s.kind}:${s.caption}`).join());
  assert.ok(other.some(p => p !== plan.middle.map(s => `${s.kind}:${s.caption}`).join()), 'plays differ');
});

test('lite: shots near where the user was, no far views, the opening and closing circle that spot', () => {
  const plan = planPlay({ places: PLACES, volumes: [ROOM], graph: grid(), rng: seeded(2), lite: true, focus: [10, 0] });
  assert.ok(!plan.middle.some(s => s.kind === 'view'));
  for (const s of plan.middle) if (s.subject) assert.ok(Math.hypot(s.subject.x - 10, s.subject.z) <= LITE_REACH + 1, s.caption);
  assert.ok(!plan.middle.some(s => s.caption === 'Far Hall'));
  assert.deepEqual([plan.opening.cx, plan.opening.cz], [10, 0]);
  assert.deepEqual([plan.closing.cx, plan.closing.cz], [10, 0]);
});

test('no path network or no interiors: walks become arcs, interiors are left out', () => {
  const plan = planPlay({ places: PLACES, rng: seeded(1) });
  assert.ok(plan.middle.length >= 3);
  assert.ok(plan.middle.every(s => s.kind === 'arc' || s.kind === 'view'));
});

test('walks follow footways toward their building and end near it, several to choose from', () => {
  const g = grid(), hall = PLACES[0];
  for (let seed = 1; seed < 6; seed++) {
    const ws = walksFor(g, hall, seeded(seed));
    assert.ok(ws.length >= 2 && ws.length <= 8, `seed ${seed}`);
    for (let i = 1; i < ws.length; i++) assert.ok(ws[i].len <= ws[i - 1].len, 'longest first');
    const w = ws[0];
    const first = w.line[0], last = w.line[w.line.length - 1];
    const d0 = Math.hypot(first[0] - hall.x, first[1] - hall.z), d1 = Math.hypot(last[0] - hall.x, last[1] - hall.z);
    assert.ok(d0 - hall.r >= 30 - 1e-6 && d1 < d0 - 20 && d1 - hall.r >= 15 - 1e-6, `from ${d0} to ${d1}`);
    for (let i = 1; i < w.line.length; i++) {
      const [ax, az] = w.line[i - 1], [bx, bz] = w.line[i];
      assert.ok(!(Math.abs(az - 100) < 1e-6 && Math.abs(bz - 100) < 1e-6), 'never along the street row');
    }
    assert.ok(w.seconds >= 22 && w.seconds <= 40);
    for (let i = 1; i < w.line.length; i++) assert.ok(Math.hypot(w.line[i][0] - w.line[i - 1][0], w.line[i][1] - w.line[i - 1][1]) <= 2 + 1e-6);
  }
  assert.deepEqual(walksFor(null, hall), []);
  assert.deepEqual(walksFor(g, { name: 'Off map', kind: 'building', x: 5000, z: 5000, r: 20 }), []);
});

test('resample and smooth keep the ends', () => {
  const r = resample([[0, 0], [10, 0], [10, 5]], 2);
  assert.deepEqual(r[0], [0, 0]); assert.deepEqual(r[r.length - 1], [10, 5]);
  assert.equal(r.length, 9);
  const s = smooth(r, 2);
  assert.deepEqual(s[0], r[0]); assert.deepEqual(s[s.length - 1], r[r.length - 1]);
});

test('interior glide candidates: from rooms and a grid inside the walls, at eye height on their storey, room ahead in the plan', () => {
  const c = insideFor(ROOM, ROOM.levels[1]);
  assert.ok(c.length > 10);
  for (const s of c) {
    assert.equal(s.eyeY, 144 + 1.65); assert.equal(s.caption, 'Hall A, floor 2');
    assert.ok(Math.abs(Math.hypot(...s.dir) - 1) < 1e-9 && s.glide >= 4 && s.glide <= 16);
    const [x, z] = s.from;
    assert.ok(Math.abs(x) <= 17.5 + 1e-9 && Math.abs(z) <= 7.5 + 1e-9, `start ${s.from} 2.5 m inside the walls`);
    // the plan leaves at least 12 m ahead (the end of the glide plus 8 m stays inside)
    const end = [x + s.dir[0] * (s.glide + 8), z + s.dir[1] * (s.glide + 8)];
    assert.ok(Math.abs(end[0]) <= 20 + 1e-6 && Math.abs(end[1]) <= 10 + 1e-6, `${s.from} ${s.dir}`);
  }
  assert.equal(insideFor({ ...ROOM, ring: [[0, 0], [8, 0], [8, 8], [0, 8]] }, ROOM.levels[0]).length, 0, 'too small for a glide');
  const withRoom = insideFor(ROOM, ROOM.levels[0], [{ x: 10.3, z: 5.1 }]);
  assert.ok(withRoom.some(s => s.from[0] === 10.3 && s.from[1] === 5.1), 'glides from the room');
});

test('every frame of every shot: the subject in the middle of the frame, aerial and interior targets below the camera, inside the flight limit', () => {
  const limit = flightLimit(campusTiles(), { skirtHalf: 2000, floorY: 100 });
  const graph = parsePaths(json('paths.json')), rooms = parseRooms(builtRooms());
  const places = json('places.json').places;
  for (let seed = 1; seed <= 6; seed++) {
    const plan = planPlay({ places, volumes: rooms.volumes, rooms: rooms.rooms, graph, rng: seeded(seed), lite: seed > 4, focus: [-77, -32] });
    for (const s of [plan.opening, ...plan.middle, plan.closing]) {
      s.base = 130; if (s.kind === 'walk') { s.heights = s.line.map(() => 130); s.subjectY = 133; }
      assert.ok(spotsOf(s).length >= 2, `${s.caption} names its tiles`);
      for (const { position: p, target: t } of pathOf(s, 20)) {
        const d = Math.hypot(t[0] - p[0], t[2] - p[2]);
        if (s.kind === 'walk') assert.equal(t[1], 133 + 4, `${s.caption}: looks at the building's lower storeys`);
        else assert.ok(t[1] < p[1] - d * Math.tan(0.9 * Math.PI / 180), `${s.kind} ${s.caption}: target below the camera`);
        if (s.kind === 'arc' || s.kind === 'walk') assert.deepEqual([t[0], t[2]], [s.subject?.x ?? s.cx, s.subject?.z ?? s.cz], `${s.caption} looks at its subject`);
        if (s.kind === 'walk') assert.ok(d >= (s.subject.r || 0) + 10, `${s.caption}: never closer than 10 m to its edge (${d})`);
        const c = clampToLimit({ x: p[0], y: p[1], z: p[2] }, limit);
        assert.deepEqual([c.x, c.y, c.z], p, `${s.caption} inside the limit`);
      }
    }
  }
});

test('the authored shots and the big views', () => {
  for (const s of [opening(), opening(true, [0, 0]), closing(), closing(true, [0, 0]), ...VIEWS]) {
    assert.ok(s.caption && s.seconds >= 20);
    const a = poseAt({ ...s, base: 100 }, 0), b = poseAt({ ...s, base: 100 }, s.seconds);
    assert.notDeepEqual(a.position, b.position, `${s.caption} moves`);
    assert.deepEqual(poseAt({ ...s, base: 100 }, 0, true), poseAt({ ...s, base: 100 }, s.seconds, true), 'reduced motion holds one pose');
  }
  assert.ok(VIEWS.every(v => v.far), 'the big views need the skirt the lite profile leaves out');
});

test('the clock: golden hour into night across a play', () => {
  assert.equal(lightMinutes(0), LIGHT.start);
  assert.equal(lightMinutes(MIDDLE_END), LIGHT.dusk);
  assert.equal(lightMinutes(MIDDLE_END * 3), LIGHT.dusk, 'held at dusk until the closing');
  assert.equal(lightMinutes(200, 200, 30), LIGHT.dusk);
  assert.equal(lightMinutes(230, 200, 30), LIGHT.end);
  let last = -Infinity;
  for (let t = 0; t <= 260; t += 5) { const m = lightMinutes(t, 220, 30); assert.ok(m >= last); last = m; }
  assert.ok(LIGHT.start < 0 && LIGHT.dusk < 15 && LIGHT.end > 60, 'golden hour through the middle, night falls in the closing');
});

test('idle start: blocked while anything else is going on', () => {
  const calm = { ready: true, hidden: false, owner: null, route: false, hunt: false, search: false, dialog: false, sheet: false, lowBattery: false };
  assert.equal(idleBlock(calm), null);
  for (const k of Object.keys(calm)) {
    const f = { ...calm, [k]: k === 'ready' ? false : true };
    assert.ok(idleBlock(f), `${k} blocks it`);
  }
});

test('stop gives back the time and the view it found', () => {
  const walker = { x: 1, y: 2, z: 3 };
  assert.deepEqual(restoreOf({ preset: true, mode: 'orbit' }), { time: 'preset', pose: 'orbit', walkAt: null });
  assert.deepEqual(restoreOf({ preset: false, mode: 'walk', walker }), { time: 'date', pose: 'walk', walkAt: walker });
  assert.deepEqual(restoreOf({ preset: false, mode: 'fly' }), { time: 'date', pose: 'fly', walkAt: null });
  assert.deepEqual(restoreOf({ preset: true, mode: 'walk', walker }, true), { time: 'preset', pose: null, walkAt: null }, 'a mode key keeps the view');
});
