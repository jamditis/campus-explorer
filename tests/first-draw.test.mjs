import test from 'node:test';
import assert from 'node:assert/strict';
import { drawUnderCover, kindOf, nextStep } from '../viewer/first-draw-math.js';

const rig = () => {
  const on = {}, app = { covered: true, away: null, view: {}, idle: 0, sinceInput: () => app.idle, on: (e, f) => { (on[e] ??= []).push(f); } }, asked = [];
  const draw = wanted => new Promise(done => { asked.push({ wanted, done }); });
  return { app, asked, emit: (e, v) => on[e].forEach(f => f(v)), drawn: drawUnderCover(app, draw) };
};
const turn = () => new Promise(r => setTimeout(r));

test('what comes under the cover is drawn ahead, one pass at a time', async () => {
  const { asked, emit } = rig();
  emit('progress', { tiles: 0 }); emit('frame'); await turn(); assert.equal(asked.length, 0, 'bytes alone bring nothing to draw');
  emit('progress', { tiles: 1 }); emit('frame'); emit('level'); emit('frame'); await turn(); assert.equal(asked.length, 1);
  asked[0].done(true); await turn(); emit('frame'); await turn(); assert.equal(asked.length, 2, 'the level that came meanwhile has its own pass');
});

test('the cover waits for one last pass, and the next cover for its own', async () => {
  const { app, asked, drawn } = rig();
  assert.equal(drawn(), false); assert.equal(drawn(), false); await turn(); assert.equal(asked.length, 1);
  asked[0].done(); await turn(); assert.equal(drawn(), true); assert.equal(drawn(), false);
  app.covered = false; assert.equal(asked[0].wanted(), false, 'a pass ends when the view shows');
});

test('a last pass that nobody waited for does not count for the next cover', async () => {
  const { app, asked, emit, drawn } = rig();
  drawn(); await turn(); app.covered = false; asked[0].done(); await turn(); emit('frame'); app.covered = true;
  assert.equal(drawn(), false); await turn(); assert.equal(asked.length, 2);
});

test('later it goes on while the walker stands still, and takes up again what a step broke off', async () => {
  const { app, asked, emit } = rig(); app.covered = false;
  emit('progress', { tiles: 1 }); emit('frame'); await turn(); assert.equal(asked.length, 0, 'the walker is on their way');
  app.idle = 1; emit('frame'); await turn(); assert.equal(asked.length, 1); assert.equal(asked[0].wanted(), true);
  app.idle = 0; assert.equal(asked[0].wanted(), false); asked[0].done(false); await turn();
  app.idle = 1; emit('frame'); await turn(); assert.equal(asked.length, 2); asked[1].done(true); await turn(); emit('frame'); await turn(); assert.equal(asked.length, 2, 'nothing is left');
});

test('two things of one program, layout and blend are one kind', () => {
  const attr = (n, T) => ({ itemSize: n, normalized: false, array: new T(n) }), mesh = (o = {}) => ({ type: 'Mesh', geometry: { attributes: { position: attr(3, Float32Array) }, index: null, ...o } }), m = { side: 0, blending: 1 };
  assert.equal(kindOf(mesh(), m, 7), kindOf(mesh(), { ...m }, 7));
  assert.notEqual(kindOf(mesh(), m, 7), kindOf(mesh(), m, 8));
  assert.notEqual(kindOf(mesh(), m, 7), kindOf(mesh(), { ...m, side: 2 }, 7));
  assert.notEqual(kindOf(mesh(), m, 7), kindOf(mesh({ attributes: { position: attr(3, Int16Array) } }), m, 7));
});

test('a slow step is followed by a small one', () => { assert.equal(nextStep(8, 200), 1); assert.equal(nextStep(4, 5), 8); assert.equal(nextStep(16, 5), 16); });
