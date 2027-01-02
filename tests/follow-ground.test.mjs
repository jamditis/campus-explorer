// Follow me stands on the ground: viewer/follow.js with the real landing rule, walker and collision on the committed tiles of both places. The first fix there, and the
// trip that the offer makes, put the visitor at the same height.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { THREE, campus, plain } from './world-rig.mjs';

const node = () => ({ style: {}, hidden: false, textContent: '', kids: new Map(), classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, append() {}, querySelector(s) { return this.kids.get(s) ?? this.kids.set(s, node()).get(s); }, getBoundingClientRect: () => ({ bottom: 0 }) });
let made = [], on = null;
const stand = {
  document: { body: node(), getElementById: node, createElement: () => { const n = node(); made.push(n); return n; } }, location: { search: '' }, screen: {}, ResizeObserver: class { observe() {} }, addEventListener() {}, removeEventListener() {}, matchMedia: () => ({ matches: false }),
  navigator: { userAgent: '', platform: '', maxTouchPoints: 0, geolocation: { watchPosition(f) { on = f; return 1; }, clearWatch() { on = null; } } },
};
for (const [k, value] of Object.entries(stand)) Object.defineProperty(globalThis, k, { value, configurable: true, writable: true });
const { createFollow } = await import('../viewer/follow.js'), { createLanding } = await import('../viewer/landing.js'), { createPlayer } = await import('../viewer/player.js');
const { levelOf } = await import('../viewer/bloomfield-math.js'), { parsePaths } = await import('../viewer/route-math.js'), { localToLatLon } = await import('../viewer/geo.js');
const read = f => readFileSync(new URL(`../${f}`, import.meta.url)), graph = f => parsePaths(JSON.parse(read(`viewer/${f}`)));
const TOWN = { bounds: [-720, 6480, 560, 7600], graph: graph('paths-bloomfield.json') }, LAND = JSON.parse(read('viewer/bloomfield.json')).ground, CAMPUS = { bounds: [-460, -1520, 590, 470], graph: graph('paths.json') };

/** The place `away` (null: the campus) round (x, z), made of `files`. `from`: the visitor looks at the other place first. */
async function page(away, x, z, files) {
  const bytes = Object.fromEntries(files.map((f, i) => [`t_${i}_0.glb`, plain(read(`models/${f}`))])), { app, close } = await campus({ files: bytes, tiles: Object.keys(bytes).map(file => ({ file, center: [x, z] })), at: { x, z }, whole: true }); made = []; on = null;
  const set = place => { const p = place ? TOWN : CAMPUS, [x0, z0, x1, z1] = p.bounds; app.away = place; app.bounds = new THREE.Box3(new THREE.Vector3(x0, 0, z0), new THREE.Vector3(x1, 300, z1)); app.route = { graph: p.graph, async loadGraph() {} }; };
  if (away) { const roots = app.scene.children.flatMap(g => g.children); app.world.useGuest({ level: (a, b) => levelOf(LAND, a, b) }); for (const root of roots) app.world.addGuest(root); } // as away.js enters a town
  const go = (to, show) => async () => { app.follow.stop(); set(to); await show(); }; // viewer/bloomfield.js go and leave stop it first
  Object.assign(app, { state: { mode: 'walk', view: 'first' }, scene: new THREE.Group(), rooms: { volumes: [] }, out: { add() {}, show() {} }, view: { take() {}, release() {}, define() {} }, toast() {}, home: { x, z }, async setMode(mode, { put }) { app.state.mode = mode; assert.equal(await put(), true); },
    toBloomfield: ({ stand }) => go('bloomfield', stand)(), toMontclair: (_, stand) => go(null, stand)() });
  set(away); app.player = createPlayer(app); app.landing = createLanding(app); app.follow = createFollow(app); const offer = made[1]; let t = 0;
  const fix = async ({ altitude = null } = {}) => { const { lat, lon } = localToLatLon(x, z); on({ timestamp: t += 1000, coords: { latitude: lat, longitude: lon, accuracy: 5, altitude, altitudeAccuracy: altitude && 2, heading: null, speed: null } }); for (let looks = 250; looks && offer.hidden && !app.player.guide; looks--) await new Promise(r => setTimeout(r, 20)); };
  return { app, set, fix, offer, close };
}

const S = 'main/sw_', B = 'bloomfield/bloomfield_';
const SPOTS = [ // the place, what it is, the fix, the ground there, the tiles
  ['bloomfield', 'the platform under its roof', -230.3, 7449.4, 42.36, [`${B}-2_-3.glb`]],
  ['bloomfield', 'the walk under the railway', -250, 7378, 36.87, [`${B}-2_-3.glb`]],
  ['bloomfield', 'an open lot', -21, 7385, 38.09, [`${B}-1_-3.glb`]],
  [null, 'the platform under its roof', -19, -1119.9, 108.49, [`${S}msustationmbpg_t_-1_6.glb`, `${S}msustationmbph_t_-1_7.glb`, `${S}stationgroundmbph_t_-1_7.glb`]],
  [null, 'the track under the footbridge', -36.1, -1063.4, 107.6, [`${S}msustationmbpg_t_-1_6.glb`, `${S}stationgroundmbpg_t_-1_6.glb`, `${S}trackbedmbpg_t_-1_6.glb`]],
  [null, 'an open walk', -168, 78, 130.22, [`${S}quadsmcmb_t_-2_-1.glb`]],
];
for (const [place, what, x, z, ground, files] of SPOTS) test(`${place ?? 'campus'}, ${what}: the first fix and the trip there put the visitor on the ground`, async () => {
  const { app, set, fix, offer, close } = await page(place, x, z, files), at = () => app.player.position, show = () => at().toArray().map(v => v.toFixed(2)).join(', ');
  try {
    await app.follow.start(); await fix(); const first = at().clone(); assert.ok(Math.abs(first.y - ground) < 0.4, `first fix: ${show()}`); assert.ok(Math.hypot(first.x - x, first.z - z) < 12, show());
    app.follow.stop(); set(place ? null : 'bloomfield'); at().set(0, 0, 0); await app.follow.start(); await fix(); assert.equal(offer.hidden, false);
    const trip = offer.onclick(); await trip; assert.ok(at().distanceTo(first) < 0.05, `after the trip: ${show()}, and not ${first.toArray()}`); await fix(); assert.ok(Math.abs(at().y - ground) < 0.4, `and the fix there: ${show()}`);
  } finally { app.follow.stop(); close(); }
});
test('a fix in a building without rooms still puts the visitor outside it', async () => {
  const { app, fix, close } = await page('bloomfield', -295, 7464, [`${B}-2_-3.glb`]), at = () => app.player.position;
  try { await app.follow.start(); await fix(); const all = app.world.groundsAt(at().x, at().z); assert.ok(Math.hypot(at().x + 295, at().z - 7464) > 2 && all[0] - at().y < 0.5, at().toArray().join(', ')); } finally { app.follow.stop(); close(); }
});
test('a movement key ends follow me: the visitor walks on from there, a later fix does not move them, and a look around keeps it on', async () => {
  const { app, fix, close } = await page('bloomfield', -21, 7385, [`${B}-1_-3.glb`]), at = () => app.player.position, still = { moveX: 0, moveZ: 0, lookX: 0, lookY: 0, rise: 0, run: false, jump: false, zoom: 0 };
  const walk = (intent, n) => { for (let i = 0; i < n; i++) { app.emit('frame', { dt: 0.05 }); app.player.step(0.05, { ...still, ...intent }); } };
  try {
    await app.follow.start(); await fix(); walk({ lookX: 0.1 }, 10); assert.ok(app.follow.active, 'a look around'); const from = at().clone();
    walk({ moveZ: 1 }, 20); assert.ok(!app.follow.active && !on && !app.player.guide, 'a step ends it'); const far = Math.hypot(at().x - from.x, at().z - from.z); assert.ok(far > 1.5 && far < 3, `${far} m in a second`);
    const stood = at().clone(); walk({}, 40); assert.ok(at().distanceTo(stood) < 0.6, `it stays: ${at().distanceTo(stood)} m`);
    const again = app.follow.start(); walk({ moveZ: 1 }, 1); await again; assert.ok(!app.follow.active, 'a step while it starts');
    await app.follow.start(); await fix(); walk({}, 80); assert.ok(Math.hypot(at().x - from.x, at().z - from.z) < 0.5, 'one press follows again');
  } finally { app.follow.stop(); close(); }
});
