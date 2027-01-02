// The guided tour (viewer/tour.js) and where it looks from (viewer/tour-view.js), on a page and an app of stand-ins.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE } from './world-rig.mjs';

const node = () => { const kids = new Map(), marks = new Set(); return { classList: { toggle: (c, on) => (on ? marks.add(c) : marks.delete(c)), contains: c => marks.has(c) }, setAttribute() {}, addEventListener() {}, appendChild() {}, remove() {}, querySelector: s => kids.get(s) ?? kids.set(s, node()).get(s) }; };
Object.assign(globalThis, { matchMedia: () => ({ matches: false }), addEventListener() {}, removeEventListener() {}, document: { body: node(), createElement: node, getElementById: () => null } });
const { createTour } = await import('../viewer/tour.js'), { TOURS, selectStops } = await import('../viewer/labels-math.js');
const { SPOTS, stopView, UPRIGHT_SPOTS } = await import('../viewer/tour-view.js');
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
  const places = selectStops(json('places').places, TOURS.montclair.slice(0, 3)), { app, log } = stand({ places }), at = i => Math.round(SPOTS[TOURS.montclair[i]].at[0]);
  const tour = createTour(app); tour.start(); assert.equal(log.length, 1);
  assert.deepEqual(log[0].map(v => [v.later, Math.round(v.target[0]), v.fov]), [[0, at(0), 50], [0, at(0), 50], [1, at(1), 50], [1, at(1), 50]]);
  const [a, b] = log[0].map(v => Math.atan2(v.position[0] - v.target[0], v.target[2] - v.position[2]) * 180 / Math.PI + 360); assert.ok(Math.abs(a - b - 28) < 0.01 && log[0][0].position[1] === log[0][1].position[1], 'where it stands after 7 s');
  tour.next(); tour.next(); assert.deepEqual(log.at(-1).map(v => Math.round(v.target[0])), [at(2), at(2)], 'the last stop'); tour.stop(); assert.deepEqual(log.at(-1), []);
});

test('every stop of each tour is a place of that tour’s own town or campus, and has its view', () => {
  for (const [id, count, places] of [['montclair', 15, json('places').places], ['bloomfield', 10, json('bloomfield').places]]) {
    const names = TOURS[id]; assert.equal(names.length, count, id); assert.equal(new Set(names).size, count, `${id}: a stop comes twice`);
    assert.deepEqual(selectStops(places, names).map(p => p.name), names, id); for (const n of names) assert.ok(SPOTS[n], `${n}: no view`);
  }
  for (const n of Object.keys(UPRIGHT_SPOTS)) assert.ok(SPOTS[n], n);
});

test('a tour begins and ends in the place on screen, and a change of place stops it', async () => {
  for (const [away, id, file] of [[null, 'montclair', 'places'], ['bloomfield', 'bloomfield', 'bloomfield']]) {
    const { app, log, fire } = stand({ away, places: json(file).places }), names = TOURS[id];
    const tour = createTour(app); tour.start(); await turns();
    for (let i = 0; i < names.length; i++) { assert.ok(tour.running && tour.index === i, `${id}: stop ${i + 1}`); tour.next(); await turns(3); }
    assert.ok(!tour.running && log.includes('overview') && !log.includes('trip'), `${id}: it ends over the same place`);
    tour.start(); await turns(3); assert.ok(tour.running); fire('away', { place: away ? null : 'bloomfield' }); assert.ok(!tour.running, `${id}: it goes on in the other place`);
    app.travelling = true; tour.start(); assert.ok(!tour.running, `${id}: it starts on a trip`);
  }
});

test('a press on Next flies to the stop at once and one time, also where its ground is not in, in the shape that the screen has now', async () => {
  const places = json('places').places, flown = [], { app } = stand({ places }); app.camera.aspect = 1.6; app.flyTo = async (pose, o) => { flown.push([pose, o]); return true; };
  const tour = createTour(app); tour.start(); await turns(); assert.equal(flown.length, 1);
  app.camera.aspect = 0.46; for (let i = 0; i < 4; i++) tour.next(); await turns();
  assert.equal(flown.length, 5); const [pose, how] = flown.at(-1); assert.deepEqual([how.duration, how.land], [3.2, false]);
  assert.deepEqual(pose.target.toArray(), UPRIGHT_SPOTS['Memorial Auditorium'].at, 'a phone that was turned'); tour.stop();
});

test('the card names a stop when the camera is there, and has only the count on the way', async () => {
  const { app } = stand({ places: json('places').places }), landed = []; let card; app.out.add = (id, root) => { card = root; }; app.flyTo = () => new Promise(done => landed.push(done));
  const text = part => card.querySelector(`.tour-${part}`).textContent, tour = createTour(app); tour.start(); await turns(3);
  assert.deepEqual([text('count'), text('name') ?? '', card.classList.contains('on-its-way')], ['1 of 15', '', true]);
  landed.at(-1)(true); await turns(3); assert.deepEqual([text('name'), card.classList.contains('on-its-way')], [TOURS.montclair[0], false]);
  tour.next(); await turns(3); assert.deepEqual([text('count'), card.classList.contains('on-its-way')], ['2 of 15', true]);
  landed.at(-1)(true); await turns(3); assert.equal(text('name'), TOURS.montclair[1]); tour.stop();
});

test('the camera goes on round a stop until the ground of the next one is there, 12 s at most', async t => {
  let now = 0, ready = false; t.mock.method(performance, 'now', () => now);
  const { app, fire } = stand({ places: json('places').places, world: { isReady: () => ready } }), tour = createTour(app), frame = async ms => { now += ms; fire('frame', { dt: 0.016 }); await turns(3); };
  tour.start(); await turns(); await frame(6900); assert.equal(tour.index, 0); await frame(200); assert.equal(tour.index, 0, 'it waits');
  ready = true; await frame(16); assert.equal(tour.index, 1, 'its ground came'); ready = false;
  await frame(7100); assert.equal(tour.index, 1); await frame(12000); assert.equal(tour.index, 2, 'long enough'); tour.stop();
});

test('the view of a stop looks at its place from inside the limit of the town, in both shapes of picture', () => {
  const town = json('bloomfield'), campus = { places: json('places').places };
  for (const name of Object.keys(SPOTS)) for (const aspect of [1.6, 0.46]) {
    const id = Object.keys(TOURS).find(k => TOURS[k].includes(name)); assert.ok(id, name); const { places, limit } = id === 'bloomfield' ? town : campus, place = places.find(p => p.name === name);
    const spot = { ...SPOTS[name], ...(aspect < 1 && UPRIGHT_SPOTS[name]) };
    assert.ok(Math.hypot(spot.at[0] - place.x, spot.at[2] - place.z) < place.r && (id === 'montclair' || Math.abs(spot.at[1] - place.floor) < 20), `${name}: it looks at the place`);
    const { position, target } = stopView(name, aspect, 28), side = Math.atan2(position.x - target.x, target.z - position.z) * 180 / Math.PI;
    assert.ok(Math.abs(((side - spot.side - 14 + 540) % 360) - 180) < 0.01 && Math.abs(position.distanceTo(target) - spot.far) < 0.01, `${name}: half of the turn before its side`);
    for (const sweep of limit ? [28, 0, -28] : []) { const { position: p } = stopView(name, aspect, sweep); assert.ok(p.x > limit.x0 && p.x < limit.x1 && p.z > limit.z0 && p.z < limit.z1, `${name}: a camera past the town's limit, at ${p.x}, ${p.z}`); }
  }
  assert.equal(stopView('Lot 60', 1.6), null);
});
