// Another place in the campus's scene (viewer/away.js): what a place with names keeps on the screen, and what one without does not.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createAway } from '../viewer/away.js';

const V = () => ({ at: [], set(...a) { this.at = a; }, copy() {} });
function page() {
  const said = [], hud = { map: true, setMap(on) { this.map = on; } }, labels = { visible: true, setVisible(on) { this.visible = on; } }, none = () => {};
  globalThis.document = { body: { classList: { add: none, remove: none }, dataset: {} } };
  const app = {
    said, tools: { hud, labels }, places: ['campus'], roomPlaces: [], scene: { children: [], add: none, remove: none }, limit: 1, spawn: 2, home: 3, clocks: { add: none, forget: none },
    bounds: { min: V(), max: V(), clone: none, copy: none }, look: { visit: none, invalidateShadows: none, forget: none }, world: { holdCampus: none, useGuest: none, addGuest: none, clearGuest: none },
    camera: { position: V(), lookAt: none }, player: { faceToward: none, refresh: none }, setMode: async () => {}, invalidate: none, emit: (name, x) => name === 'ground' && said.push(x.fresh),
  };
  return { app, hud, labels, away: createAway(app, { trees: { visit: none, leave: none, prepare: none }, props: { dress: none, visit: none } }) };
}
const root = () => ({ parent: 1, updateMatrixWorld() {}, traverse() {} }), spawn = { x: 0, y: 0, z: 0, lookAt: { x: 1, y: 1, z: 0 } }, stop = { x: 0, y: 0, z: 0, face: { x: 1, z: 0 } };
const place = { bounds: { min: [0, 0, 0], max: [1, 1, 1] }, limit: {}, spawn };

test('a place with names has the map: a new one for the place, for each part that comes, and for the campus again', async () => {
  const { app, hud, labels, away } = page();
  await away.enter({ ...place, id: 'bloomfield', places: ['town'] }, [root()]); assert.ok(hud.map && labels.visible); assert.deepEqual(app.places, ['town']);
  away.add(root()); hud.setMap(false); away.leave(stop);
  assert.deepEqual(app.said, [true, false, true]); assert.equal(hud.map, false, 'off, as the visitor left it'); assert.deepEqual(app.places, ['campus']);
});

test('a place without names has no map and no labels, and the campus gets both back', async () => {
  const { hud, labels, away } = page();
  await away.enter({ ...place, id: 'newark' }, [root()]); assert.ok(!hud.map && !labels.visible);
  away.leave(stop); assert.ok(hud.map && labels.visible);
});
