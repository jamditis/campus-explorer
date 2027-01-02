// Another place in the campus's scene (viewer/away.js): what stays on the screen there and on the way back.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { createAway } = await import('../viewer/away.js');

const V = () => ({ at: [], set(...a) { this.at = a; }, copy() {} });
function page() {
  const said = [], hud = { map: true, setMap(on) { this.map = on; } }, labels = { visible: true, setVisible(on) { this.visible = on; } }, none = () => {};
  globalThis.document = { body: { classList: { add: none, remove: none }, dataset: {} } };
  const app = {
    said, tools: { hud, labels }, places: ['campus'], roomPlaces: [], names: { places: ['campus'], rooms: [] }, land: 95, scene: { children: [], add: none, remove: none }, limit: 1, spawn: 2, home: 3, clocks: { add: none, forget: none }, doors: { add: none, forget: none },
    bounds: { min: V(), max: V(), clone: none, copy: none }, look: { visit: none, invalidateShadows: none, forget: none }, world: { holdCampus: none, useGuest: none, addGuest: none, clearGuest: none },
    camera: { position: V(), lookAt: none }, player: { faceToward: none, refresh: none }, setMode: async () => {}, invalidate: none, emit: (name, x) => name === 'ground' && said.push(x.fresh),
  };
  return { app, hud, labels, away: createAway(app, { trees: { visit: none, leave: none, prepare: none }, props: { dress: none, visit: none } }) };
}
const root = () => new THREE.Group(), spawn = { x: 0, y: 0, z: 0, lookAt: { x: 1, y: 1, z: 0 } }, stop = { x: 0, y: 0, z: 0, face: { x: 1, z: 0 } };
const place = { bounds: { min: [0, 0, 0], max: [1, 1, 1] }, limit: {}, spawn };

test('the map is of the place that is shown: a new one for the place, for each part that comes, and for the campus again; map and names stay as the visitor left them', async () => {
  const { app, hud, labels, away } = page();
  await away.enter({ ...place, id: 'bloomfield', places: ['town'] }, [root()]); assert.ok(hud.map && labels.visible); assert.deepEqual(app.places, ['town']);
  away.add(root()); hud.setMap(false); labels.setVisible(false); away.leave(stop);
  assert.deepEqual(app.said, [true, false, true]); assert.deepEqual([hud.map, labels.visible], [false, false], 'off, as the visitor left them'); assert.deepEqual(app.places, ['campus']);
});

test('a place brings the height of its land and a ceiling over its whole width; campus names that come meanwhile stand after the way back', async () => {
  const { app, away } = page(), bounds = { min: [0, 33, 0], max: [1280, 160, 1120] };
  await away.enter({ ...place, bounds, land: 40, limit: { x0: 5 }, id: 'bloomfield', places: ['town'] }, [root()]); assert.deepEqual([app.land, app.limit], [40, { x0: 5, y1: 33 + 1.25 * 1280 }]);
  assert.ok(app.limit.y1 > 33 + 1.05 * 1280, 'the top view fits under it'); app.names = { places: ['late'], rooms: ['room'] };
  away.leave(stop); assert.deepEqual([app.land, app.limit, app.places, app.roomPlaces], [95, 1, ['late'], ['room']]);
});

test('squares wear one material where their own are equal; it goes with the last of them, and the pictures of the campus stay', async () => {
  const { app, away } = page(), gone = [], watch = (x, name) => { x.addEventListener('dispose', () => gone.push(name)); return x; }, brick = watch(new THREE.Texture(), 'the brick of the campus');
  Object.assign(app.look, { roundApart: async () => {}, decorateApart: async r => r.traverse(o => { if (o.isMesh && o.material.name === 'brick') o.material.map = brick; }), decorate() {} });
  const square = async n => {
    const r = new THREE.Group(), mesh = m => { const o = new THREE.Mesh(new THREE.BoxGeometry(), m); r.add(o); return o; };
    const wall = mesh(watch(new THREE.MeshStandardMaterial({ name: 'brick' }), `brick ${n}`)), sign = mesh(watch(new THREE.MeshStandardMaterial({ name: 'sign', map: watch(new THREE.Texture(), `picture ${n}`) }), `sign ${n}`));
    await away.dress(r); return { r, wall, sign };
  };
  const [a, b, c] = [await square('a'), await square('b'), await square('c')];
  assert.ok(a.wall.material === b.wall.material && b.wall.material === c.wall.material); assert.notEqual(a.sign.material, b.sign.material, 'each has a picture of its own');
  away.drop(a.r); assert.deepEqual(gone.sort(), ['picture a', 'sign a'], 'the two others still wear the brick');
  gone.length = 0; await away.enter({ ...place, id: 'bloomfield', places: [] }, [b.r, c.r]); away.leave(stop); assert.deepEqual(gone.sort(), ['brick a', 'picture b', 'picture c', 'sign b', 'sign c']);
  gone.length = 0; const d = await square('d'); assert.equal(d.wall.material.userData.common, true); assert.notEqual(d.wall.material, a.wall.material, 'the next trip has a new one'); away.drop(d.r); assert.ok(gone.includes('brick d') && !gone.includes('the brick of the campus'));
});

test('the sky, the lights and the clouds of the weather stay there, the campus does not', async () => {
  const { Sky } = await import('three/addons/objects/Sky.js'), { app, away } = page();
  const named = name => Object.assign(new THREE.Group(), { name }), sky = new Sky(), sun = new THREE.DirectionalLight(), rain = named('wx_rain'), campus = named('t_0_0');
  app.scene.children.push(sky, sun, rain, campus);
  await away.enter({ ...place, id: 'bloomfield', places: [] }, [root()]);
  assert.deepEqual([sky, sun, rain, campus].map(o => o.visible), [true, true, true, false]);
  away.leave(stop); assert.ok(campus.visible && sky.visible);
});
