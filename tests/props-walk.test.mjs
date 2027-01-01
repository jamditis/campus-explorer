// A walker and the boxes of parked cars (viewer/player.js, viewer/props-math.js createBoxes): no way in, and out at once for who stands in one.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { createBoxes, rowProps } from '../viewer/props-math.js';

register('./three-hook.mjs', import.meta.url);
globalThis.matchMedia ??= () => ({ matches: false });
const THREE = await import('three'), { createPlayer } = await import('../viewer/player.js');
const REST = { moveX: 0, moveZ: 0, rise: 0, lookX: 0, lookY: 0, zoom: 0, run: false, jump: false };
const kinds = { car: { solid: [-2.4, -0.95, 2.4, 0.95, 1.7] }, low: { solid: [-2.3, -0.9, 2.3, 0.9, 1.45] }, bench: { solid: [-0.8, -0.3, 0.8, 0.3, 0.45] }, sign: {} };
const prop = (kind, x, z, turn = 0, y = 0) => rowProps({ kinds: [kind], rows: [0, x, y, z, turn, 1, -1, 0, 0] }, kinds)[0];

/** Flat ground at 0 and the sides and tops of level boxes that look along x, the way the viewer's collision sees them: faces without a filling. */
function town(props) {
  const box = p => { const [x0, y0, x1, y1, h] = kinds[p.kind].solid; return { x0: p.x + x0, x1: p.x + x1, z0: p.z - y1, z1: p.z - y0, h }; }, all = props.filter(p => kinds[p.kind].solid).map(box);
  const under = (x, z, y) => Math.max(0, ...all.filter(b => x > b.x0 && x < b.x1 && z > b.z0 && z < b.z1 && b.h <= y).map(b => b.h));
  return {
    isLoaded: () => true, prioritize() {}, warm: async () => {}, groundAt: (x, z, from) => under(x, z, from ?? 99),
    raycast(o, d, far) {
      if (d.y > -0.9) return null;
      const y = under(o.x, o.z, o.y); return o.y - y <= far ? { point: new THREE.Vector3(o.x, y, o.z), normal: new THREE.Vector3(0, 1, 0), distance: o.y - y } : null;
    },
    pushOut(a, b, r, out) {
      let hit = false;
      for (const c of all) {
        const up = Math.max(0, a.y - c.h), x = a.x + out.x, z = a.z + out.z, long = z > c.z0 && z < c.z1, wide = x > c.x0 && x < c.x1;
        const sides = [...(long ? [[x - c.x0, 1, 0], [x - c.x1, 1, 0]] : []), ...(wide ? [[z - c.z0, 0, 1], [z - c.z1, 0, 1]] : [])];
        for (const [d, i, k] of sides) { const far = Math.hypot(d, up); if (far >= r || !d) continue; const by = Math.sign(d) * (r - far); out.x += i * by; out.z += k * by; hit = true; }
      }
      return hit;
    },
  };
}
async function walker(props, { at = [0, 5] } = {}) {
  const app = { camera: new THREE.PerspectiveCamera(50, 1, 0.5, 33000), scene: new THREE.Scene(), state: { mode: 'walk', view: 'first' }, bounds: new THREE.Box3(new THREE.Vector3(-500, 0, -500), new THREE.Vector3(500, 50, 500)),
    look: { invalidateShadows() {} }, emit() {}, invalidate() {}, on() {}, rooms: null, world: town(props), props: { boxes: createBoxes(props, kinds) } };
  const player = createPlayer(app); app.player = player; await player.teleport(...at, 0); return { app, player };
}
const inside = (props, p) => !!createBoxes(props, kinds).holding(p.x, p.y, p.z);

test('a box holds who stands in it, not who stands beside it, on it or under its square', () => {
  const props = [prop('car', 10, 20, Math.PI / 2, 5), prop('bench', 30, 20, 0, 5), prop('sign', 40, 20)], { holding } = createBoxes(props, kinds);
  assert.equal(holding(10, 5, 22), props[0]); // it looks north: long in z
  assert.equal(holding(12, 5, 20), null); assert.equal(holding(10, 6.7, 20), null); assert.equal(holding(10, 9, 20), null); assert.equal(holding(10, 2, 20), null);
  assert.equal(holding(30, 5, 20), null, 'a step takes the walker onto the bench'); assert.equal(holding(40, 0, 20), null);
});

test('the ways out lie off every side, the nearest first, and none in the box', () => {
  const car = prop('car', 10, 20, 0.7), { holding, waysOut } = createBoxes([car], kinds), ways = waysOut(car, 10.2, 20.1, 0.4);
  assert.ok(ways.length > 20 && Math.hypot(ways[0][0] - 10.2, ways[0][1] - 20.1) < 1.6);
  assert.ok(ways.every(([x, z], i) => !holding(x, 0, z) && (i === 0 || ways[i - 1][2] <= ways[i][2])));
});

test('a car on a slope holds who stands under the corner its roof leans over, in the next cell of the index too', () => {
  const [car] = rowProps({ kinds: ['car'], rows: [0, 5.3, 0, 4, 0, 1, -1, 0.35, 0] }, kinds), { holding } = createBoxes([car], kinds); let found = 0;
  const slow = (x, y, z) => { const [dx, dy, dz] = [x - car.x, y + 0.5 - car.y, z - car.z], q = [0, 8, 4].map((c, n) => (n === 1 ? -1 : 1) * (dx * car.m[c] + dy * car.m[c + 1] + dz * car.m[c + 2])), [x0, y0, x1, y1, h] = kinds.car.solid;
    return q[0] > x0 && q[0] < x1 && q[1] > y0 && q[1] < y1 && q[2] < h && q[2] > -1.25; };
  for (let x = 1; x < 10; x += 0.05) for (let y = -2; y < 2; y += 0.1) { const is = slow(x, y, 4); assert.equal(!!holding(x, y, 4), is, `${x.toFixed(2)} ${y.toFixed(1)}`); found += is && x >= 8; }
  assert.ok(found > 0, 'some of it lies in the next cell');
});

test('nobody is taken through the next prop, a thin one too, and a way along it is free', () => {
  const thin = { ...kinds, fence: { solid: [-3, -0.02, 3, 0.02, 1.2] } }, rows = [0, 0, 0, 0, 0, 1, -1, 0, 0, 1, 0, 0, 1.5, 0, 1, -1, 0, 0], { crossed } = createBoxes(rowProps({ kinds: ['car', 'fence'], rows }, thin), thin);
  assert.equal(crossed(0, 0, 0.5, 0, 0, 2), true); assert.equal(crossed(0, 0, 0.5, 0, 0, 1.3), false, 'the car round the start does not count'); assert.equal(crossed(0, 0, 0.5, 0, 0, -3), false); assert.equal(crossed(0, 3, 0.5, 0, 3, 2), false, 'over it');
});

test('a jump at a parked car never ends in it, at any distance and frame rate', async () => { // the low one is the trap: the feet are high enough for the capsule to pass its side, and still under its roof
  for (const kind of ['low', 'car']) for (const run of [false, true]) for (const fps of [10, 15, 30, 60]) for (let from = 0.5; from < 4.5; from += 0.05) {
    const props = [prop(kind, 0, 0)], { player } = await walker(props, { at: [0, 0.95 + from] });
    for (let i = 0; i < fps * 3; i++) player.step(1 / fps, { ...REST, moveZ: i < fps * 2.5 ? 1 : 0, run, jump: i === Math.round(fps * 0.3) });
    assert.ok(!inside(props, player.position), `in the car: ${fps} a second, from ${from.toFixed(1)} m, ${run ? 'running' : 'walking'}`);
  }
});

test('who is put into a car stands beside it, and between two cars finds the free side', async () => {
  const one = [prop('car', 0, 0)], { player } = await walker(one, { at: [0.3, 0.2] });
  assert.ok(!inside(one, player.position) && Math.hypot(player.position.x, player.position.z) < 2 && player.position.y < 0.1);
  const row = [prop('car', 0, 0), prop('car', 0, 2.2), prop('car', 0, -2.2)], b = await walker(row, { at: [0, 0.1] });
  assert.ok(!inside(row, b.player.position)); const was = b.player.position.clone(); let far = 0;
  for (const yaw of [0, 1.57, 3.14, 4.71]) { b.player.yaw = yaw; for (let i = 0; i < 60; i++) b.player.step(1 / 60, { ...REST, moveZ: 1 }); far = Math.max(far, b.player.position.distanceTo(was)); }
  assert.ok(far > 1, `moves on: ${far} m`);
});

test('a square that comes in round a walker who stands there lets go of them at the next frame', async () => {
  const props = [prop('car', 0, 0)], { app, player } = await walker([], { at: [0.2, 0] });
  app.world = Object.assign(app.world, town(props)); app.props.boxes = createBoxes(props, kinds); assert.ok(inside(props, player.position));
  player.step(1 / 60, REST); assert.ok(!inside(props, player.position));
});
