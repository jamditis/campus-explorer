import test from 'node:test';
import assert from 'node:assert/strict';
import { FADE_MS, createWetGround } from '../viewer/wet-ground.js';

const turn = () => new Promise(r => setTimeout(r));
function rig({ seen = true } = {}) {
  const r = { t: 0, built: [], used: 0, changes: 0 };
  r.ground = createWetGround({ build: () => new Promise(done => r.built.push(done)), use: () => { r.used++; }, atOnce: () => !seen, change: () => { r.changes++; }, now: () => r.t });
  return r;
}

test('the ground stays dry until its programs are there, and turns wet over a while', async () => {
  const r = rig(); r.ground.want(); r.ground.want(); assert.equal(r.built.length, 1, 'asked for once');
  r.t = 9000; assert.equal(r.ground.step(), false); assert.equal(r.ground.share, 0); assert.equal(r.used, 0);
  r.built[0](); await turn(); assert.equal(r.built.length, 2, 'what came meanwhile has a pass of its own'); assert.equal(r.used, 0);
  r.built[1](); await turn(); assert.equal(r.used, 1);
  r.t += FADE_MS / 2; assert.equal(r.ground.step(), true); assert.equal(r.ground.share, 0.5);
  r.t += FADE_MS; r.ground.step(); assert.equal(r.ground.share, 1); assert.equal(r.ground.step(), false, 'then it asks for no more pictures');
});

test('before the first picture it is wet at once', () => {
  const r = rig({ seen: false }); r.ground.want(); assert.equal(r.ground.share, 1); assert.equal(r.used, 1); assert.equal(r.built.length, 0);
});

test('tiles that never stop coming do not hold it up for ever', async () => {
  const r = rig(); r.ground.want();
  for (let i = 0; i < 4; i++) { r.t += 1000; r.built[i](); await turn(); }
  assert.equal(r.built.length, 4); assert.equal(r.used, 1);
});

test('a failure leaves it dry, and the next rain tries again', async () => {
  let n = 0; const warn = console.warn; console.warn = () => {};
  const g = createWetGround({ build: async () => { n++; throw new Error('no'); }, use() {}, atOnce: () => false, change() {} });
  g.want(); await turn(); g.want(); await turn(); console.warn = warn; assert.equal(n, 2); assert.equal(g.share, 0);
});
