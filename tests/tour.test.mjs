// The guided tour (viewer/tour.js) and where it looks from (viewer/tour-view.js), on a page and an app of stand-ins.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE } from './world-rig.mjs';

const node = () => { const kids = new Map(); return { setAttribute() {}, addEventListener() {}, appendChild() {}, remove() {}, querySelector: s => kids.get(s) ?? kids.set(s, node()).get(s) }; };
Object.assign(globalThis, { matchMedia: () => ({ matches: false }), addEventListener() {}, removeEventListener() {}, document: { body: node(), createElement: node, getElementById: () => null } });
const { createTour } = await import('../viewer/tour.js'), { TOURS, selectStops } = await import('../viewer/labels-math.js');
const { distanceFor, frameStop, roughView, sideOf, SPOTS, UPRIGHT_SPOTS } = await import('../viewer/tour-view.js');
const json = f => JSON.parse(readFileSync(new URL(`../viewer/${f}.json`, import.meta.url), 'utf8'));
const turns = async (n = 20) => { for (let i = 0; i < n; i++) await new Promise(r => setTimeout(r)); };

/** An app whose moves arrive at once. `log`: what the tour asks of it, in order. */
function stand({ away = null, places, world = {} }) {
  const on = {}, log = [];
  const app = { away, places, camera: new THREE.PerspectiveCamera(50), controls: { target: new THREE.Vector3() }, state: { mode: 'orbit' }, view: { take() {}, release() {}, define() {} },
    on: (k, f) => { (on[k] ??= []).push(f); return () => {}; }, emit() {}, out: { add() {}, show() {} }, toast() {}, cancelFly() {}, overview() { log.push('overview'); }, toMontclair() { log.push('trip'); }, toBloomfield() { log.push('trip'); },
    world: { prioritize() {}, isReady: () => false, foresee: (views = []) => log.push(views), ...world }, landing: { bring: async () => {} }, route: { graph: null }, flyTo: async () => true,
    placePose: (p, from) => { log.push([p.name, from]); return { target: new THREE.Vector3(p.x, 0, p.z), position: new THREE.Vector3(p.x, 60, p.z + 100) }; } };
  return { app, log, fire: (k, e) => on[k]?.forEach(f => f(e)) };
}

test('the tour brings the stop it flies to and the one after it, from where it will look at them while it circles, and nothing once it ends', () => {
  const places = TOURS.montclair.names.slice(0, 3).map((name, i) => ({ name, kind: 'building', x: i * 500, z: 0, r: 30 }));
  const { app, log } = stand({ places }), seen = () => log.filter(l => Array.isArray(l) && typeof l[0] !== 'string');
  const tour = createTour(app); tour.start(); assert.equal(seen().length, 1);
  assert.deepEqual(seen()[0].map(v => [v.later, Math.round(v.target[0]), v.fov]), [[0, 0, 50], [0, 0, 50], [1, 500, 50], [1, 500, 50]]);
  const [a, b] = seen()[0].map(v => new THREE.Vector3(...v.position)); assert.deepEqual(a.toArray(), [0, 60, 100]); assert.ok(Math.abs(Math.atan2(b.x, b.z) - 28 * Math.PI / 180) < 0.01 && Math.abs(b.y - 60) < 1e-9, 'where it stands after 7 s');
  tour.next(); tour.next(); assert.deepEqual(seen().at(-1).map(v => Math.round(v.target[0])), [1000, 1000], 'the last stop'); tour.stop(); assert.deepEqual(seen().at(-1), []);
  assert.ok(log.filter(l => typeof l[0] === 'string' && l !== 'overview').every(([, from]) => from === 'southwest'), 'without its ground a stop of the campus is seen from the south-west');
});

test('every stop of each tour is a place of that tour’s own town or campus', () => {
  for (const [id, count, places] of [['montclair', 15, json('places').places], ['bloomfield', 10, json('bloomfield').places]]) {
    const { names, except = [] } = TOURS[id]; assert.ok(except.every(n => names.includes(n)), `${id}: a stop it does not have`); assert.equal(names.length, count, id); assert.equal(new Set(names).size, count, `${id}: a stop comes twice`);
    assert.deepEqual(selectStops(places, names).map(p => p.name), names, id);
  }
});

test('a tour begins and ends in the place on screen, and a change of place stops it', async () => {
  for (const [away, id, file] of [[null, 'montclair', 'places'], ['bloomfield', 'bloomfield', 'bloomfield']]) {
    const { app, log, fire } = stand({ away, places: json(file).places }), names = TOURS[id].names;
    const tour = createTour(app); tour.start(); await turns();
    for (let i = 0; i < names.length; i++) { assert.ok(tour.running && tour.index === i, `${id}: stop ${i + 1}`); tour.next(); await turns(3); }
    assert.ok(!tour.running && log.includes('overview') && !log.includes('trip'), `${id}: it ends over the same place`);
    tour.start(); await turns(3); assert.ok(tour.running); fire('away', { place: away ? null : 'bloomfield' }); assert.ok(!tour.running, `${id}: it goes on in the other place`);
    app.travelling = true; tour.start(); assert.ok(!tour.running, `${id}: it starts on a trip`);
  }
});

test('the view of the next stop is worked out when its ground comes during a hold, and the camera then flies to it at once', async () => {
  const two = TOURS.bloomfield.names.slice(1, 2).concat('Westminster Arts Center'), places = json('bloomfield').places.filter(p => two.includes(p.name)), flown = []; let ready = false;
  const { app, fire } = stand({ away: 'bloomfield', places, world: { isReady: x => ready || Math.abs(x - places.find(p => p.name === 'Six Points').x) < 60, warm: async () => {}, groundsAt: () => [40], topAt: () => ({ y: 50 }), raycast: () => null } });
  app.camera.aspect = 1.6; app.flyTo = async (pose, o) => { flown.push(o); return true; };
  const tour = createTour(app); tour.start(); await turns(150); assert.equal(flown.length, 1, 'it holds at the first stop');
  ready = true; fire('tile', {}); await turns(150); tour.next(); await turns(20);
  assert.deepEqual(flown.map(o => [o.duration, o.land]), [[3.2, false], [3.2, false]], 'one flight for each stop, to its own view'); tour.stop();
});

test('a spot chosen by hand belongs to a stop, looks at it, and holds for the shape of picture it was chosen for', async () => {
  const town = json('bloomfield'), campus = { places: json('places').places, limit: { x0: -Infinity, x1: Infinity, z0: -Infinity, z1: Infinity } }, shape = aspect => ({ camera: { aspect } });
  for (const [name, spot, aspect] of [...Object.entries(SPOTS).map(e => [...e, 1.6]), ...Object.entries({ ...SPOTS, ...UPRIGHT_SPOTS }).map(e => [...e, 0.46])]) {
    const id = Object.keys(TOURS).find(k => TOURS[k].names.includes(name)); assert.ok(id && !TOURS[id].except?.includes(name), name); const { places, limit } = id === 'bloomfield' ? town : campus, place = places.find(p => p.name === name);
    assert.ok(Math.hypot(spot.at[0] - place.x, spot.at[2] - place.z) < place.r && (id === 'montclair' || Math.abs(spot.at[1] - place.floor) < 12), `${name}: it looks at the place`);
    const { position, target } = await frameStop(shape(aspect), place, 28), side = Math.atan2(position.x - target.x, target.z - position.z) * 180 / Math.PI;
    assert.ok(Math.abs(((side - spot.side - 14 + 540) % 360) - 180) < 0.01 && Math.abs(position.distanceTo(target) - spot.far) < 0.01, `${name}: half of the turn before its side`);
    for (const sweep of [28, 0, -28]) { const { position: p } = await frameStop(shape(aspect), place, sweep); assert.ok(p.x > limit.x0 && p.x < limit.x1 && p.z > limit.z0 && p.z < limit.z1, `${name}: a camera past the town's limit, at ${p.x}, ${p.z}`); }
  }
});

test('the side of a place is toward its street, else where its mapped entrances are', () => {
  const at = { x: 100, z: 50, osm: 'way/1' };
  assert.equal(Math.round(sideOf({ ...at, foot: { x: 130, z: 50 } })), 90); assert.equal(Math.round(sideOf({ ...at, foot: { x: 100, z: 90 } })), 180);
  const graph = mapped => ({ x: [100], z: [10], adj: [[0]], edges: [{ a: 0, b: 0, flags: 0, grade: 0, length: 5 }], entrances: new Map([['way/1', [{ osm: 'way/1', node: 0, mapped }]]]) });
  const north = sideOf(at, graph(true)); assert.ok(north !== null && Math.abs(Math.sin(north * Math.PI / 180)) < 1e-9 && Math.cos(north * Math.PI / 180) > 0, `${north}`); assert.equal(sideOf(at, graph(false)), null, 'a guess at a door is no side'); assert.equal(sideOf(at), null);
  const app = { route: { graph: graph(true) }, placePose: p => ({ target: new THREE.Vector3(p.x, 5, p.z), position: new THREE.Vector3(p.x - 30, 65, p.z + 40) }) }, { position, target } = roughView(app, at);
  assert.deepEqual([position, target].map(p => p.toArray().map(v => Math.round(v) + 0)), [[100, 65, 0], [100, 5, 50]], 'a first guess is from that side, as far off and as high as from the south-west');
  app.route.graph = null; assert.deepEqual(roughView(app, at).position.toArray(), [70, 65, 90]);
});

test('a stop is seen from its street, nearer and lower when it is small, and over or past what stands in the way', async () => {
  const world = boxes => {
    const all = boxes.map(b => new THREE.Box3(new THREE.Vector3(b[0], 0, b[1]), new THREE.Vector3(b[2], b[4], b[3]))), ray = new THREE.Ray(), hit = new THREE.Vector3();
    return { isReady: () => true, warm: async () => {}, groundsAt: () => [0], topAt: (x, z) => ({ y: Math.max(0, ...all.filter(b => x >= b.min.x && x <= b.max.x && z >= b.min.z && z <= b.max.z).map(b => b.max.y)) }),
      raycast(o, d, far) { ray.set(o, d); const near = Math.min(...all.map(b => (ray.intersectBox(b, hit) ? hit.distanceTo(o) : Infinity))); return near < far ? { distance: near } : null; } };
  };
  const house = [-10, -10, 10, 10, 9], place = { x: 0, z: 0, r: 11, floor: 0, foot: { x: 0, z: 16 } };
  const shot = (boxes, { trees = [], p = place, sweep = 0 } = {}) => frameStop({ world: world(boxes), camera: new THREE.PerspectiveCamera(50, 1.6), landing: { bring: async () => {} }, route: { graph: null }, treesNear: () => trees }, p, sweep);
  const free = await shot([house]); assert.ok(Math.abs(free.position.x) < 0.01 && free.position.z > 20, 'from the south, where its street is');
  assert.ok(free.target.y > 2 && free.target.y < 9 && free.position.y < 16, 'at its walls, from low down');
  const walled = await shot([house, [-60, 18, 60, 20, 12]]); assert.ok(walled.position.y > free.position.y + 3, 'over a wall');
  const tree = { c: new THREE.Vector3(0, 6, 20), s: new THREE.Vector3(6, 6, 4) }, past = await shot([house], { trees: [tree] }); assert.ok(past.position.distanceTo(free.position) > 3, 'past a tree');
  const two = await shot([house], { sweep: 28 }); assert.ok(Math.abs(Math.atan2(two.position.x - two.target.x, two.position.z - two.target.z) * 180 / Math.PI + 14) < 0.1, 'the circle has the front in its middle');
  const slim = { c: new THREE.Vector3(0, 5, 20), s: new THREE.Vector3(3.5, 7, 3.5) }, arc = await shot([house], { trees: [slim], sweep: 28 }); // it stands before the middle of the turn
  const middle = arc.position.clone().sub(arc.target).applyAxisAngle(new THREE.Vector3(0, 1, 0), 14 * Math.PI / 180).add(arc.target), sight = new THREE.Ray(middle, arc.target.clone().sub(middle).normalize()), at = new THREE.Vector3(); sight.closestPointToPoint(slim.c, at);
  assert.ok(Math.hypot((at.x - slim.c.x) / 3.5, (at.y - slim.c.y) / 7, (at.z - slim.c.z) / 3.5) > 1, 'no tree before the place in the middle of the turn');
  assert.ok(distanceFor(30, 20, 1.6) > distanceFor(11, 9, 1.6) && distanceFor(20, 45, 1.6) > distanceFor(20, 10, 1.6) && distanceFor(20, 10, 0.46) > distanceFor(20, 10, 1.6), 'by size, height and the shape of the screen');
  const asked = [], away = { world: { isReady: () => false, prioritize: (x, z) => asked.push([x, z]) }, landing: { bring: async () => {} }, route: {} };
  assert.equal(await frameStop(away, place), null, 'its ground is not in');
  assert.ok(asked.length === 2 && asked.some(([x, z]) => x === place.x && z === place.z) && asked.some(([x, z]) => Math.hypot(x - place.x, z - place.z) > place.r), 'it asks for the ground under the place and before it');
});
