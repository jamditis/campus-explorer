// The glide (viewer/wings-math.js) as the walker flies it (viewer/player.js) and the characters show it (viewer/avatar.js, screech.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis; globalThis.document ??= { hidden: false }; let calm = false; globalThis.matchMedia = () => ({ get matches() { return calm; } });
const THREE = await import('three'), { createPlayer } = await import('../viewer/player.js'), { createAvatar } = await import('../viewer/avatar.js');
globalThis.fetch = async name => ({ ok: true, arrayBuffer: async () => { const b = readFileSync(new URL(`../${name.replace(/^\.\//, '')}`, import.meta.url)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); } });
const REST = { moveX: 0, moveZ: 0, rise: 0, lookX: 0, lookY: 0, zoom: 0, run: false, jump: false };

/** A walker on `ground(x, z)` (null: the model ends) who looks along -z, with a wall whose near face is at z = `wall`. */
async function start({ ground = () => 0, wall = -Infinity, who = 'hawk', view = 'third', body = false } = {}) {
  const heard = [], app = { camera: new THREE.PerspectiveCamera(50, 1.6, 0.5, 33000), scene: new THREE.Scene(), state: { mode: 'walk', view }, walker: who, bounds: new THREE.Box3(new THREE.Vector3(-5000, -900, -5000), new THREE.Vector3(5000, 50, 5000)),
    look: { lightMover() {}, roomOf() {}, invalidateShadows() {}, setWalker() {}, arrive: async () => {} }, emit(type, e) { heard.push([type, e]); }, invalidate() {}, on() {}, rooms: null,
    world: { isLoaded: () => true, prioritize() {}, warm: async () => {}, groundAt: ground,
      pushOut(a, b, r, out) { const in_ = wall + r - a.z; if (!(in_ > 0)) return false; out.z += in_; return true; },
      raycast(o, d, far, opts) { if (d.y > -0.9) return null; const y = ground(o.x, o.z); if (y === null || o.y - y > far || o.y < y) return null; return { point: new THREE.Vector3(o.x, y, o.z), normal: new THREE.Vector3(0, 1, 0), distance: o.y - y }; } } };
  const player = createPlayer(app); app.player = player; await player.teleport(0, 0);
  let figure = { step() {} }; if (body) { figure = createAvatar(app, player.avatar); await figure.wear(who); } player.figure = figure;
  const w = { app, player, heard, t: 0, run(seconds, push = {}, fps = 60, each = () => {}) { for (let i = 0; i < Math.round(seconds * fps); i++) { player.step(1 / fps, { ...REST, ...push, jump: !!push.jump && i === 0 }); w.t += 1 / fps; each(w); } return w; },
    /** Run, jump, and open the wings at the top of the jump. */
    off(push = {}, fps = 60) { w.run(1, { moveZ: 1, run: true, ...push }, fps); w.run(0.3, { moveZ: 1, run: true, ...push, jump: true }, fps); w.from = player.position.clone(); w.t = 0; w.run(1 / fps, { moveZ: 1, run: true, ...push, jump: true }, fps); return w; },
    down(push = {}, fps = 60, most = 60) { while (!player.grounded && w.t < most) w.run(1 / fps, push, fps); return w; }, get far() { return Math.hypot(player.position.x - w.from.x, player.position.z - w.from.z); } };
  return w;
}
const AHEAD = { moveZ: 1, run: true }, slope = by => (x, z) => by * z; // downhill ahead

test('from a jump on flat ground a glide is short, and a long slope carries it on and makes it faster', async () => {
  const flat = (await start()).off().down(AHEAD), hill = (await start({ ground: slope(0.25) })).off();
  assert.ok(flat.t > 0.8 && flat.t < 2 && flat.far > 7 && flat.far < 16, `${flat.far} m in ${flat.t} s`);
  let most = 0; hill.run(8, AHEAD, 60, w => { most = Math.max(most, Math.hypot(w.player.position.x - (w.was?.x ?? 0), w.player.position.z - (w.was?.z ?? 0)) * 60 * (w.was ? 1 : 0)); w.was = w.player.position.clone(); });
  assert.equal(hill.player.grounded, false); assert.ok(hill.far > 75 && most > 11 && most < 13.2, `${hill.far} m, ${most} m/s`);
});

test('a glide never climbs: the one beat of the wings comes once for each time off the ground', async () => {
  const w = (await start()).off(); let top = 0;
  for (let i = 0; i < 40 && !w.player.grounded; i++) { w.run(1 / 60, { ...AHEAD, jump: true }); w.run(2 / 60, AHEAD); top = Math.max(top, w.player.position.y); }
  assert.ok(top < 1.6, `${top} m`); assert.equal(w.player.grounded, true);
  w.run(0.5, REST); w.off(); assert.ok(w.player.position.y > 0.8); // and it has it again
});

test('it goes as far at 30, 60 and 120 frames a second', async () => {
  const far = []; for (const fps of [30, 60, 120]) far.push((await start({ ground: slope(0.25) })).off({}, fps).run(5, AHEAD, fps).far);
  assert.ok(Math.max(...far) - Math.min(...far) < 1.5, `${far}`);
});

test('a push to the side is a wide curve, and the view comes round behind it unless the visitor wants less motion', async () => {
  for (const still of [false, true]) {
    calm = still; const w = (await start({ ground: () => -50 })); w.player.position.y = 0; w.run(0.1, AHEAD); w.run(1 / 60, { ...AHEAD, jump: true });
    const yaw = w.player.yaw, a = w.player.position.clone(); w.run(2, { moveX: -1, run: true }); const b = w.player.position.clone(); w.run(2, { moveX: -1, run: true });
    const turned = w.player.yaw - yaw; if (still) assert.equal(turned, 0); else assert.ok(turned > 1 && turned < 4.5, `${turned} rad`);
    assert.ok(a.distanceTo(b) > 6, `${a.distanceTo(b)} m`); calm = false;
  }
});

test('a wall ends it: the walker falls in front of it and is never in it', async () => {
  const w = (await start({ wall: -14 })); w.run(1, AHEAD); w.run(0.3, { ...AHEAD, jump: true }); let near = Infinity;
  w.run(1 / 60, { ...AHEAD, jump: true }); w.run(3, AHEAD, 60, () => { near = Math.min(near, w.player.position.z + 14); });
  assert.ok(near > 0.29 && near < 0.5, `${near} m from the wall`); assert.equal(w.player.grounded, true); assert.ok(Math.abs(w.player.position.y) < 0.01);
  assert.deepEqual(w.heard.filter(e => e[0] === 'glide').map(e => e[1].on), [true, false]);
});

test('a wall high over the ground ends it too: nobody hangs before it on open wings', async () => {
  const w = await start({ ground: () => -40, wall: -14 }); w.player.position.y = 0; w.run(0.1, AHEAD); w.run(1 / 60, { ...AHEAD, jump: true }); w.run(4, AHEAD);
  assert.deepEqual(w.heard.filter(e => e[0] === 'glide').map(e => e[1].on), [true, false]); assert.ok(w.player.position.y < -20, `${w.player.position.y} m`);
});

test('where the model ends the glide ends too, over the last ground', async () => {
  const w = (await start({ ground: (x, z) => (z < -12 ? null : 0) })).off().run(4, AHEAD);
  assert.ok(w.player.position.z >= -12.01); assert.equal(w.player.grounded, true); assert.equal(w.player.position.y, 0);
});

test('a second press closes the wings, the first-person view has none, and a teleport ends them', async () => {
  const w = (await start({ ground: () => -50 })); w.player.position.y = 0; w.run(0.1, AHEAD); w.run(1, { ...AHEAD, jump: true }); const slow = w.player.position.y; w.run(1 / 60, { ...AHEAD, jump: true }); w.run(1, AHEAD);
  assert.ok(slow - w.player.position.y > 5, 'it falls'); assert.deepEqual(w.heard.filter(e => e[0] === 'glide').map(e => e[1].on), [true, false]);
  const first = (await start({ view: 'first' })).off(); assert.ok(!first.heard.some(e => e[0] === 'glide'));
  const gone = (await start({ ground: slope(0.3) })).off(); assert.equal(await gone.player.teleport(5, 5), true); assert.deepEqual(gone.heard.filter(e => e[0] === 'glide').map(e => e[1].on), [true, false]);
});

test('Screech floats slower and less straight than the hawks', async () => {
  const [hawk, screech] = await Promise.all(['hawk', 'screech'].map(who => start({ who, ground: slope(0.3) }))); let side = 0;
  hawk.off().run(4, AHEAD); screech.off().run(4, AHEAD, 60, w => { side = Math.max(side, Math.abs(w.player.position.x)); });
  assert.ok(screech.far < hawk.far * 0.65, `${screech.far} and ${hawk.far} m`); assert.ok(side > 0.3 && side < 1.5, `${side} m to a side`); assert.ok(Math.abs(hawk.player.position.x) < 1e-6);
});

test('the hawks lie flat on wings that are open, brake before the ground, and stand and rest after it', async () => {
  for (const who of ['hawk', 'hawkette']) {
    const w = (await start({ who, body: true, ground: () => -6 })), at = n => w.player.avatar.getObjectByName(n).getWorldPosition(new THREE.Vector3()); w.player.position.y = 0; w.run(0.1, AHEAD); w.run(1.2, { ...AHEAD, jump: true });
    assert.ok(at('handL').distanceTo(at('handR')) > 1.05, 'open'); assert.ok(at('head').y - at('hips').y < 0.3 && at('hips').z - at('head').z > 0.5, 'nearly level');
    assert.ok(at('hips').y - at('footL').y < 0.25 && at('footL').z < at('tail').z + 0.3, 'the feet under the tail'); assert.ok(at('handL').y > at('armL').y && at('handL').z < at('tipL').z + 0.2, 'a shallow V');
    let tall = 0; w.down(AHEAD); tall = at('head').y - at('hips').y; assert.ok(tall > 0.5, `${tall} m from the hips to the head at the ground`);
    let n = 0; while (w.player.avatar && !w.app.still && n < 240) { w.run(1 / 60, REST); n++; if (at('footL').y < -5.85 && at('footR').y < -5.85 && n > 120) w.app.still = true; } assert.ok(n < 240);
  }
});

test('the hawks fly level from a jump on flat ground, rear up for the last half second only, and beat their wings as these open', async () => {
  const w = (await start({ who: 'hawk', body: true, ground: () => 0 })), at = n => w.player.avatar.getObjectByName(n).getWorldPosition(new THREE.Vector3()), rows = [];
  w.off();
  for (let n = 0; n < 240 && !w.player.grounded; n++) { w.run(1 / 60, AHEAD); rows.push({ up: at('head').y - at('hips').y, wing: at('handL').y - at('armL').y }); }
  const level = rows.filter(r => r.up < 0.35).length / 60, last = rows.findLastIndex(r => r.up < 0.35); assert.ok(level > 0.5, `${level} s level`); assert.ok((rows.length - last) / 60 < 0.6, `${(rows.length - last) / 60} s upright at the end`);
  assert.ok(Math.max(...rows.map(r => r.wing)) > 0.15 && Math.min(...rows.map(r => r.wing)) < -0.15, `up and down: ${Math.min(...rows.map(r => r.wing))} to ${Math.max(...rows.map(r => r.wing))} m`);
  calm = true; const still = (await start({ who: 'hawk', body: true, ground: () => 0 })), hand = n => still.player.avatar.getObjectByName(n).getWorldPosition(new THREE.Vector3()).y; still.off(); let least = 1;
  while (!still.player.grounded) { still.run(1 / 60, AHEAD); if (still.t > 0.35) least = Math.min(least, hand('handL') - hand('armL')); } calm = false; assert.ok(least > -0.02, `no beat with reduced motion: ${least} m`);
});

test('Screech is round with the mouth shut while they float, and lets it all out on the ground; with less motion at once', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] }); // the clock to their next fidget
  for (const still of [false, true]) {
    calm = still; const w = (await start({ who: 'screech', body: true, ground: () => -5 })), size = n => w.player.avatar.getObjectByName(n).scale.x; w.player.position.y = 0; w.run(0.1, AHEAD);
    let most = 0; w.run(1.5, { ...AHEAD, jump: true }, 60, () => { most = Math.max(most, size('spine1')); }); assert.ok(Math.abs(size('spine1') - 1.5) < 0.04 && size('hips') > 1.15 && size('cheekL') > 1.6 && size('mouth') < 0.05, `${size('spine1')} ${size('mouth')}`);
    assert.ok(still ? most === 1.5 : most > 1.53, `${most}`); w.down(AHEAD, 60); w.run(0.4, REST); assert.ok(size('mouth') > 0.8); w.run(3, REST); for (const n of ['hips', 'spine1', 'footL', 'armL']) assert.equal(size(n), 1); assert.ok(size('mouth') < 0.05); calm = false;
  }
});
