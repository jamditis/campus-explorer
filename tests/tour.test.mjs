// What the tour asks of the campus as it goes (viewer/tour.js), on a page and an app of stand-ins.
import test from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';

const node = () => { const kids = new Map(); return { setAttribute() {}, addEventListener() {}, appendChild() {}, remove() {}, querySelector: s => kids.get(s) ?? kids.set(s, node()).get(s) }; };
Object.assign(globalThis, { matchMedia: () => ({ matches: false }), addEventListener() {}, removeEventListener() {}, document: { body: node(), createElement: node, getElementById: () => null } });
const { createTour } = await import('../viewer/tour.js'), { TOUR_NAMES } = await import('../viewer/labels-math.js');

test('the tour brings the stop it flies to and the one after it, from where it will look at them while it circles, and nothing once it ends', async () => {
  const seen = [], on = {}, places = TOUR_NAMES.slice(0, 3).map((name, i) => ({ name, kind: 'building', x: i * 500, z: 0, r: 30 }));
  const app = { camera: new THREE.PerspectiveCamera(50), controls: { target: new THREE.Vector3() }, places, state: { mode: 'orbit' }, view: { take() {}, release() {}, define() {} }, on: (k, f) => { on[k] = f; return () => {}; }, emit() {}, out: { add() {}, show() {} }, toast() {}, cancelFly() {}, overview() {},
    world: { prioritize() {}, foresee: (views = []) => seen.push(views) }, placePose: p => ({ target: new THREE.Vector3(p.x, 0, p.z), position: new THREE.Vector3(p.x, 60, p.z + 100) }), flyTo: async () => true };
  const tour = createTour(app); tour.start(); assert.equal(seen.length, 1);
  assert.deepEqual(seen[0].map(v => [v.later, Math.round(v.target[0]), v.fov]), [[0, 0, 50], [0, 0, 50], [1, 500, 50], [1, 500, 50]]);
  const [a, b] = seen[0].map(v => new THREE.Vector3(...v.position)); assert.deepEqual(a.toArray(), [0, 60, 100]); assert.ok(Math.abs(Math.atan2(b.x, b.z) - 28 * Math.PI / 180) < 0.01 && Math.abs(b.y - 60) < 1e-9, 'where it stands after 7 s');
  tour.next(); tour.next(); assert.deepEqual(seen.at(-1).map(v => Math.round(v.target[0])), [1000, 1000], 'the last stop'); tour.stop(); assert.deepEqual(seen.at(-1), []);
});
