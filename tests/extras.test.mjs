import test from 'node:test';
import assert from 'node:assert/strict';
import { joinFooting } from '../viewer/footing-glsl.js';
import { joinLamps } from '../viewer/lamp-glsl.js';
import { LAMPS_LIT, createExtras, freeMarks } from '../viewer/extras.js';

const turn = () => new Promise(r => setTimeout(r)), fade = { wet: 3000, lamps: 1000 };
function rig({ seen = true } = {}) {
  const r = { t: 0, built: [], used: [], changes: 0, seen };
  r.extras = createExtras({ fade, build: names => new Promise(done => r.built.push({ names, done })), use: names => { r.used.push(names.join()); }, atOnce: () => !r.seen, change: () => { r.changes++; }, now: () => r.t });
  return r;
}

test('an extra waits until its programs are there, and fades in', async () => {
  const r = rig(), x = r.extras; x.want('wet'); x.want('wet'); assert.equal(r.built.length, 1, 'asked for once');
  r.t = 9000; assert.equal(x.step(), false); assert.equal(x.share('wet'), 0); assert.deepEqual(r.used, []);
  r.built[0].done(); await turn(); assert.equal(r.built.length, 2, 'what came meanwhile has a pass of its own'); assert.deepEqual(r.used, []);
  r.built[1].done(); await turn(); assert.deepEqual(r.used, ['wet']);
  r.t += 1500; assert.equal(x.step(), true); assert.equal(x.share('wet'), 0.5); assert.equal(x.share('lamps'), 0);
  r.t += 3000; x.step(); assert.equal(x.share('wet'), 1); assert.equal(x.step(), false, 'then it asks for no more pictures');
});

test('a second one keeps the first, and its programs know both', async () => {
  const r = rig(), x = r.extras; x.want('lamps'); r.built[0].done(); await turn(); assert.deepEqual(r.used, ['lamps']); r.t = 2000; x.step();
  x.want('wet'); assert.deepEqual(r.built[1].names, ['wet', 'lamps']); r.built[1].done(); await turn();
  assert.deepEqual(r.used, ['lamps', 'wet,lamps']); r.t = 2100; x.step(); assert.equal(x.share('lamps'), 1, 'it does not fade again'); assert.ok(x.share('wet') < 0.1);
});

test('two asked for while programs are built come together', async () => {
  const r = rig(), x = r.extras; x.want('wet'); x.want('lamps'); assert.equal(r.built.length, 1);
  r.built[0].done(); await turn(); assert.deepEqual(r.built[1].names, ['wet', 'lamps']); assert.deepEqual(r.used, []);
  r.built[1].done(); await turn(); assert.deepEqual(r.used, ['wet,lamps']);
});

test('before the first picture it is there at once', () => {
  const r = rig({ seen: false }); r.extras.want('wet'); assert.equal(r.extras.share('wet'), 1); assert.deepEqual(r.used, ['wet']); assert.equal(r.built.length, 0);
});

test('tiles that never stop coming do not hold it up for ever', async () => {
  const r = rig(); r.extras.want('wet');
  for (let i = 0; i < 4; i++) { r.t += 1000; r.built[i].done(); await turn(); }
  assert.equal(r.built.length, 4); assert.deepEqual(r.used, ['wet']);
});

test('a failure leaves it out, and the next use tries again', async () => {
  let n = 0; const warn = console.warn; console.warn = () => {};
  const x = createExtras({ fade, build: async () => { n++; throw new Error('no'); }, use() {}, atOnce: () => false, change() {} });
  x.want('wet'); await turn(); x.want('wet'); await turn(); console.warn = warn; assert.equal(n, 2); assert.equal(x.share('wet'), 0);
});

test("the counts of point and spot lights are free: three.js's own code for them goes out, and lamps and body stand under them", async () => {
  const { ShaderChunk } = await import('../vendor/three.module.js'), chunk = { ...ShaderChunk };
  assert.deepEqual(freeMarks(chunk), []); joinFooting(chunk); assert.deepEqual(joinLamps(chunk, 0), []);
  for (const [name, n] of [['lights_pars_begin', 0], ['lights_fragment_begin', 2], ['lights_physical_pars_fragment', 2], ['aomap_fragment', 1]]) assert.equal(chunk[name].match(/NUM_(POINT|SPOT)_LIGHTS > 0/g)?.length ?? 0, n, name);
  assert.ok(chunk.lights_fragment_begin.indexOf(LAMPS_LIT) < chunk.lights_fragment_begin.indexOf('lampBox'));
});
