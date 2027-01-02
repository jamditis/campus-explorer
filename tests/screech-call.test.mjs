// Screech's call (viewer/sound-walk.js): once for a jump, only as Screech in third person, only with the sound on, and never over the last one.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createSoundWalk } from '../viewer/sound-walk.js';

const V = class { constructor(x = 0, y = 0, z = 0) { Object.assign(this, { x, y, z }); } distanceTo() { return 3.6; } };
const soon = () => new Promise(r => setTimeout(r));

test('one jump, one call', async () => {
  const on = {}, played = [], bus = { playing: true, inside: {}, clip: async () => ({ buf: {}, takes: [[0.15, 0.85], [1.15, 0.7]] }),
    ctx: { createBufferSource() { const s = { connect: g => g, disconnect() {}, start(...a) { played.push(a); this.live = true; }, onended: null }; bus.last = s; return s; }, createGain: () => ({ gain: {}, connect: o => o, disconnect() {} }) } };
  const app = { THREE: { Vector3: V }, on(type, fn) { (on[type] ??= []).push(fn); }, walker: 'screech', state: { mode: 'walk', view: 'third' }, camera: { position: new V() }, player: { avatar: { position: new V() } } };
  createSoundWalk(app, bus); const jump = async () => { for (const fn of on.jump) fn({}); await soon(); };
  await jump(); assert.equal(played.length, 1); await jump(); assert.equal(played.length, 1); // still sounding
  bus.last.onended(); await jump(); assert.equal(played.length, 2); bus.last.onended();
  bus.playing = false; await jump(); bus.playing = true; app.state.view = 'first'; await jump(); app.state.view = 'third'; app.walker = 'hawk'; await jump(); assert.equal(played.length, 2);
  app.walker = 'screech'; const clip = bus.clip; bus.clip = async () => { throw new Error('offline'); }; const warn = console.warn; console.warn = () => {}; await jump(); console.warn = warn; bus.clip = clip; await jump(); assert.equal(played.length, 3); // a file that failed is asked for again
});

test('a held breath holds the call too: one that plays stops, one on its way does not come, and it is out on the ground', async () => {
  const on = {}, played = [], stopped = []; let come = null;
  const bus = { playing: true, inside: {}, clip: () => new Promise(r => { come = () => r({ buf: {}, takes: [[0.15, 0.85]] }); }),
    ctx: { currentTime: 0, createBufferSource: () => ({ connect: g => g, disconnect() {}, start(...a) { played.push(a); }, stop(t) { stopped.push(t); } }), createGain: () => ({ gain: { setTargetAtTime() {} }, connect: o => o, disconnect() {} }) } };
  const app = { THREE: { Vector3: V }, on(type, fn) { (on[type] ??= []).push(fn); }, walker: 'screech', state: { mode: 'walk', view: 'third' }, camera: { position: new V() }, player: { avatar: { position: new V() } } };
  createSoundWalk(app, bus); const tell = async (type, e = {}) => { for (const fn of on[type]) fn(e); await soon(); };
  await tell('jump'); const late = come; await tell('glide', { on: true }); late(); await soon(); assert.equal(played.length, 0);
  await tell('glide', { on: false }); come(); await soon(); assert.equal(played.length, 1);
  await tell('glide', { on: true }); assert.equal(stopped.length, 1); await tell('glide', { on: false }); come(); await soon(); assert.equal(played.length, 2);
});
