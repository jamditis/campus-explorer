// Where a walker is put down (viewer/landing.js): a made-up block of a town, whose shapes are the worst cases of a grid of 34,000 presses on the small map of both places.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { glance, SEE_M, shutIn, walksNear } from '../viewer/landing-math.js';
import { parsePaths } from '../viewer/route-math.js';

register('./three-hook.mjs', import.meta.url);
const { createLanding } = await import('../viewer/landing.js');

// the street runs along z = 0, with a walk at z = 6; the houses stand wall to wall from x -40 to 40, z 10 to 30, round a court (x -6..6, z 18..24) that no way leads into;
// behind them a slit of 3 m and a second row; the open field is at z < -10; a parking deck stands at x 60..90
const box = (x0, x1, z0, z1, y = 8, mat = 'BF_roof') => ({ x0, x1, z0, z1, y, mat });
const HOUSES = [box(-40, -6, 10, 30), box(6, 40, 10, 30), box(-6, 6, 10, 18), box(-6, 6, 24, 30), box(-40, 40, 33, 50), box(60, 90, 10, 40, 6, 'parking_deck_top')];
const at = (x, z) => HOUSES.find(h => x > h.x0 && x < h.x1 && z > h.z0 && z < h.z1);
const tops = (x, z) => { const h = at(x, z); return h ? [h.y, 0] : [0]; };
const world = {
  topAt: (x, z) => ({ mat: at(x, z)?.mat ?? 'grass', name: '' }), groundsAt: tops,
  groundAt: (x, z, from = null) => tops(x, z).find(y => from === null || y <= from) ?? null,
  raycast(o, d, far) { // the nearest wall on a level ray
    if (d.y > 0.5) return null; let best = null;
    for (const h of HOUSES) {
      if (o.y > h.y) continue; let t0 = -Infinity, t1 = Infinity;
      for (const [p, v, a, b] of [[o.x, d.x, h.x0, h.x1], [o.z, d.z, h.z0, h.z1]]) {
        if (Math.abs(v) < 1e-9) { if (p < a || p > b) t1 = -Infinity; continue; }
        const m = (a - p) / v, n = (b - p) / v; t0 = Math.max(t0, Math.min(m, n)); t1 = Math.min(t1, Math.max(m, n));
      }
      const t = t0 > 0 ? t0 : t1; if (t1 >= t0 && t > 0 && t <= far && (best === null || t < best)) best = t;
    }
    return best === null ? null : { distance: best };
  },
};
const PATHS = { nodes: [-60, 0, 60, 0, -60, 6, 60, 6, -40, 31.5, 40, 31.5], edges: [[0, 1, 4, 0], [2, 3, 0, 0], [4, 5, 1, 0]], entrances: [] }; // the street, its walk, and steps in the slit
function start({ volumes = [], small = [], paths = PATHS, away = null } = {}) {
  const heard = {}, went = [], app = { world, camera: { position: { x: 0, y: 40, z: 60 } }, on: (event, hear) => { heard[event] = hear; return () => {}; }, away, rooms: { volumes }, smallRooms: { rooms: small }, route: { graph: paths && parsePaths(paths), loadGraph: async () => {} } };
  app.player = { position: { x: 0, y: 0, z: 0 }, async teleport(x, z, y, { outside }) { const to = await outside() ?? { x, z }; went.push([to.x, to.z, y]); return true; }, faceToward: (x, z) => went.at(-1).push([x, z]) };
  return { landing: createLanding(app), app, went, choose: place => heard.place({ place }) };
}
const clear = (p, far = 20) => { const dx = p.face.x - p.x, dz = p.face.z - p.z, l = Math.hypot(dx, dz); return world.raycast({ x: p.x, y: 1.65, z: p.z }, { x: dx / l, y: 0, z: dz / l }, far)?.distance ?? far; };

test('open ground is taken as it is, also close to a house and on a parking deck', async () => {
  const { landing } = start(); for (const [x, z] of [[0, -30], [0, 0], [20, 8], [-50, 20], [75, 25]]) assert.equal(await landing.spot(x, z), null, `${x} ${z}`);
});
test('a building without rooms: on the walk before it, seen from there, and never in the slit behind it', async () => {
  const { landing } = start();
  for (const [x, z] of [[0, 14], [20, 12], [-30, 20], [25, 28], [-10, 29]]) { const p = await landing.spot(x, z); assert.ok(p && !at(p.x, p.z) && p.z < 9, `${x} ${z}: ${p?.x} ${p?.z}`); assert.ok(clear(p) >= SEE_M, `${x} ${z}: a wall ${clear(p)} m ahead`); assert.ok(p.face.z > p.z, 'toward it'); }
});
test('a court that no way leads out of counts as the building round it', async () => {
  const { landing } = start(), p = await landing.spot(0, 21); assert.ok(p && p.z < 9, `${p?.x} ${p?.z}`);
});
test('without the paths: open ground with a way out, not the court', async () => {
  const { landing } = start({ paths: null }), p = await landing.spot(0, 16); assert.ok(p && !at(p.x, p.z) && !(Math.abs(p.x) < 6 && p.z > 18 && p.z < 24), `${p?.x} ${p?.z}`);
});
test('a long search leaves time for pictures: what waits for its turn has it before the answer is there', async t => {
  let now = 0; t.mock.method(performance, 'now', () => now++); const { landing } = start({ paths: null }); let turns = 0, going = true; // each look at the clock: a millisecond later
  (function tick() { setTimeout(() => { turns++; if (going) tick(); }); })();
  assert.ok(await landing.spot(0, 21)); going = false; assert.ok(turns > 3, `${turns}`);
});
test('a room one can go into keeps its walker; a height of its own stands only where a walker can walk away', async () => {
  const ring = [[-40, 10], [-6, 10], [-6, 30], [-40, 30]], hall = { ring, y0: 0, y1: 8, levels: [{ y: 0 }], blocks: [] }, { landing } = start({ volumes: [hall] });
  assert.ok(landing.stands(-20, 0, 20), 'in the hall'); assert.ok(!landing.stands(20, 0, 20), 'in a shell'); assert.ok(!landing.stands(0, 0, 21), 'in the court'); assert.ok(landing.stands(0, 0, 3) && landing.stands(0, null, 3));
});
test('the map puts a walker on the floor of a hall, else before the building, looking at it', async () => {
  const ring = [[-40, 10], [-6, 10], [-6, 30], [-40, 30]], { landing, went } = start({ volumes: [{ ring, y0: 0, y1: 8, levels: [{ y: 0.5 }], blocks: [] }] });
  await landing.go(-20, 20); assert.deepEqual(went.pop(), [-20, 20, 0.5]); await landing.go(0, -30); assert.deepEqual(went.pop(), [0, -30, null]);
  const core = start({ volumes: [{ ring, y0: 0, y1: 8, levels: [{ y: 0.5 }], blocks: [{ ring: [[-22, 18], [-18, 18], [-18, 22], [-22, 22]], y0: 0, y1: 8 }] }] }); await core.landing.go(-20, 20); assert.deepEqual(core.went, [[-20, 20, null]], 'a stair core: its top');
  assert.deepEqual([core.landing.stands(-30, 0.5, 20), core.landing.stands(-20, 0.5, 20)], [true, false], 'a link to a floor of the hall, and into its core');
  await landing.go(20, 20); const [, z, y, face] = went.pop(); assert.ok(z < 9 && y === null && face[1] > z);
});
test('follow me keeps its side of a building while the fix moves about in the middle of it', async () => {
  const { landing } = start(), first = await landing.aim(0, 14); assert.ok(first.z < 9);
  const next = await landing.aim(3, 15, first); assert.ok(next.z < 9 && Math.hypot(next.x - first.x, next.z - first.z) < 8, `${next.x} ${next.z}`); assert.deepEqual(await landing.aim(0, -30, next), { x: 0, z: -30 });
});
test('a station in a cutting is looked at from its own floor, not from the street over it', async () => {
  const on = {}, { app } = start(), low = { ...world, groundsAt: (x, z) => (Math.abs(x) < 15 ? [6, 0] : Math.abs(x) < 20 ? [6] : [0]), groundAt: (x, z, from = null) => low.groundsAt(x, z).find(y => from === null || y <= from) ?? null, topAt: () => ({ mat: 'walk_squares', name: '' }), raycast: () => null };
  Object.assign(app, { world: low, away: 'bloomfield', on: (type, fn) => { on[type] = fn; } }); const landing = createLanding(app);
  assert.equal(await landing.spot(0, -30), null, 'the street over it, pressed on the map'); on.place({ place: { kind: 'station', x: 0, z: -30, floor: 0 } });
  assert.deepEqual(await landing.aim(0, -30), { x: 0, z: -30 }, 'a phone on that street');
  const p = await landing.spot(0, -30); assert.ok(p && low.groundsAt(p.x, p.z)[0] === 0, `${p?.x} ${p?.z}`);
});
test('walks: no stairs, the walk before its street, on one side alone when asked', () => {
  const g = parsePaths(PATHS), all = walksNear(g, 0, 20); assert.ok(!all.some(w => w.z === 31.5)); assert.equal(all[0].z, 6); assert.ok(all.some(w => w.road));
  assert.ok(walksNear(g, 0, 20, { toward: 0 }).length > 0); assert.equal(walksNear(g, 0, 20, { toward: Math.PI }).length, 0); assert.deepEqual(walksNear(null, 0, 0), []);
});
test('shut in, and the way to look', () => {
  const flat = { ground: () => 0, wall: () => false }; assert.equal(shutIn(0, 0, 0, flat), false); assert.equal(shutIn(0, 0, 0, { ...flat, wall: () => true }), true);
  assert.equal(shutIn(0, 0, 0, { ...flat, ground: (x, z) => (Math.hypot(x, z) < 5 ? 0 : -9) }), true, 'a roof, or a wall one cannot get down from');
  const known = new Set(); let asked = 0; const pen = { ground: (x, z) => (asked++, Math.hypot(x, z) < 5 ? 0 : -9), wall: () => false }; assert.equal(shutIn(0, 0, 0, pen, { known }), true); asked = 0; assert.equal(shutIn(2, 0, 2, pen, { known }), true); assert.equal(asked, 0, 'the pen is known'); assert.equal(shutIn(30, 0, 0, flat, { known }), false);
  const on = f => t => [f(t), f(t), f(t)]; assert.equal(glance(on(() => 12)).turn, 0); const side = glance(on(t => (t > 0.7 ? 9 : 2))); assert.ok(side.turn > 0.7 && side.clear === 9 && !side.front);
  // a front 3 m away that ends after 4 m to the left: along it to the right, though past its end there is more to see; a narrow one: as little aside as will do
  const wall = glance(on(t => (Math.tan(t) * 3 < -4 ? 40 : 3 / Math.cos(t)))); assert.ok(wall.front && wall.turn === 0.8 && wall.clear < 5, JSON.stringify(wall));
  assert.equal(Math.abs(glance(on(t => 3 / Math.cos(t)), 3.3).turn), 0.5); assert.ok(!glance(t => [4, 4, Math.abs(t) > 0.3 ? 20 : 4]).turn, 'the edge of a house with the street beside it is no longer its front');
});

test('a spot on the map with nothing to stand on is told', async () => {
  const { landing, app } = start(), told = []; app.toast = text => told.push(text); app.player.teleport = async () => false;
  assert.equal(await landing.go(5, 5), false); assert.deepEqual(told, ['Nothing to stand on there']);
});

test('a chosen building of a town with a known door: 9 m before the door, looking at it', async () => {
  // the door is in the south face of the east house, which faces the street
  const place = { osm: 'way/1', kind: 'building', x: 23, z: 20, floor: 0 };
  const paths = { ...PATHS, entrances: [{ osm: 'way/1', node: 2, mapped: true, door: [20, 10], out: [0, -1] }] };
  const { landing, choose } = start({ paths, away: 'bloomfield' }); choose(place);
  const p = await landing.spot(23, 20); assert.deepEqual([p.x, p.z, p.face], [20, 1, { x: 20, z: 10 }]);
  // a spot set by hand, where a tree would hide the door from straight ahead, is taken as it is
  const hand = start({ paths: { ...PATHS, entrances: [{ ...paths.entrances[0], from: [22, 3] }] }, away: 'bloomfield' }); hand.choose(place);
  const h = await hand.landing.spot(23, 20); assert.deepEqual([h.x, h.z, h.face], [22, 3, { x: 20, z: 10 }]);
  // without the door the same place is reached by the walk before it, as before
  const other = start({ away: 'bloomfield' }); other.choose(place);
  const q = await other.landing.spot(23, 20); assert.ok(q && q.z !== 1, `${q?.x} ${q?.z}`);
});
