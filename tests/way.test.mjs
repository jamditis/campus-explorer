// The one owner of where the visitor wants to go (viewer/route.js): what else comes on the screen leaves the wish, and a
// link holds it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRoute } from '../viewer/route.js';
import { createViewOwner } from '../viewer/view-owner.js';

const HALL = { name: 'Hall', kind: 'building', x: 100, z: 0, r: 5 }, GYM = { name: 'Gym', kind: 'building', x: 0, z: 100, r: 5 };
const GRAPH = { nodes: [0, 0, 100, 0, 0, 100], edges: [[0, 1, 0, 0], [0, 2, 0, 0]] };
const later = () => new Promise(r => setTimeout(r, 20));

/** An element that takes whatever the picker does with one. */
const element = () => ({ hidden: false, append() {}, replaceChildren() {}, setAttribute() {}, querySelector: () => element() });

function page(t) {
  const was = { document: globalThis.document, fetch: globalThis.fetch };
  globalThis.document = { createElement: element, getElementById: element };
  globalThis.fetch = async url => (/blocked/.test(url) ? { ok: false, status: 404 } : { ok: true, json: async () => GRAPH });
  t.after(() => Object.assign(globalThis, was));
  const on = {}, heard = { route: [], way: [] };
  const app = {
    on: (type, fn) => (on[type] ??= []).push(fn),
    emit: (type, detail) => { heard[type]?.push(detail); for (const fn of on[type] ?? []) fn(detail); },
    state: { mode: 'walk' }, away: null, places: [HALL, GYM], follow: null, gliding: false,
    player: { position: { x: 0, y: 1, z: 0 }, placed: true, busy: false, guide: null },
    finder: { load: async () => {}, find: (q, { only }) => ({ results: (only === null ? [HALL, GYM] : []).filter(p => p.name === q).map(place => ({ place })) }) },
    toast() {}, walked: [],
    setMode: async (mode, { at } = {}) => { app.walked.push(at); app.state.mode = mode; app.emit('mode', { mode }); },
    walkIn: async () => app.setMode('walk'),
  };
  app.view = createViewOwner({ changed: d => app.emit('view', d) });
  app.view.define('tour', { stop: () => {}, mode: 'orbit' });
  const route = createRoute(app, { picked() {} });
  const to = async mode => { app.state.mode = mode; app.emit('mode', { mode }); await later(); };
  const drawn = () => heard.route.at(-1)?.place.name ?? null;
  return { app, route, heard, to, drawn };
}

test('a way waits in another view and comes back with the walk; End ends it', async t => {
  const { route, heard, to, drawn } = page(t);
  await route.go(HALL);
  assert.equal(drawn(), 'Hall');
  for (const mode of ['orbit', 'fly']) {
    await to(mode);
    assert.equal(drawn(), null, `no line in ${mode}`);
    assert.equal(route.wish.name, 'Hall');
    assert.deepEqual(heard.way.at(-1), { name: 'Hall', waiting: true, ended: false });
  }
  await to('walk');
  assert.equal(drawn(), 'Hall');
  route.clear();
  await to('orbit'); await to('walk');
  assert.equal(drawn(), null);
  assert.equal(route.wish, null);
});

test('a new destination takes the place of the old one', async t => {
  const { route, drawn, to } = page(t);
  await route.go(HALL); await route.go(GYM);
  await to('orbit'); await to('walk');
  assert.equal(drawn(), 'Gym');
});

test('a trip to the other place leaves the way, and the way back draws it again', async t => {
  const { app, route, heard, drawn } = page(t);
  await route.go(HALL);
  app.travelling = true; app.away = 'bloomfield'; app.emit('away', { place: 'bloomfield' }); await later();
  assert.equal(drawn(), null);
  assert.equal(route.link(), null, 'the town\'s address holds no way of the campus');
  assert.equal(heard.way.at(-1).waiting, false);
  app.away = null; app.emit('away', { place: null }); app.travelling = false; app.emit('travel'); await later();
  assert.equal(drawn(), 'Hall');
});

test('a closed tour gives the walk back; one that ran to its end leaves the overview', async t => {
  const { app, route, drawn } = page(t);
  const tour = async () => { app.view.take('tour'); app.state.mode = 'orbit'; app.emit('mode', { mode: 'orbit' }); await later(); };
  await route.go(HALL);
  await tour();
  assert.equal(drawn(), null);
  app.view.release('tour'); app.emit('tour', { running: false, index: 1, count: 3 }); await later(); // closed
  assert.equal(app.state.mode, 'walk');
  assert.deepEqual(app.walked.at(-1), { x: 0, y: 1, z: 0 }, 'where the walker stood');
  assert.equal(drawn(), 'Hall');
  await tour();
  app.view.release('tour'); app.emit('tour', { running: false, index: 3, count: 3 }); await later(); // it ran to its end
  assert.equal(app.state.mode, 'orbit');
  assert.equal(route.wish.name, 'Hall');
});

test('the link holds where the walk began, and never the position of follow me', async t => {
  const { app, route } = page(t);
  await route.go(HALL, { stepFree: true });
  app.player.position.x = 50;
  assert.deepEqual(route.link(), { name: 'Hall', at: [100, 0], stepFree: true, from: [0, 1, 0] });
  app.follow = { private: true };
  assert.equal(route.link().from, null);
});

test('a way from a link is looked up by its name and drawn once the visitor walks', async t => {
  const { app, route, to, drawn } = page(t);
  app.state.mode = 'orbit';
  route.restore({ name: 'Gym', at: [0, 100], stepFree: false }, null);
  await later();
  assert.equal(drawn(), null);
  await to('walk');
  assert.equal(drawn(), 'Gym');
  route.restore({ name: 'No such hall', at: [0, 0], stepFree: false }, null);
  await later();
  assert.equal(route.wish, null);
  assert.equal(drawn(), null);
});

test('a reload in the tab keeps the way, also from the other place, whose address holds none', async t => {
  const kept = new Map(), was = { sessionStorage: globalThis.sessionStorage, performance: globalThis.performance };
  Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, writable: true, value: { setItem: (k, v) => kept.set(k, v), getItem: k => kept.get(k) ?? null } });
  t.after(() => Object.assign(globalThis, was));
  await page(t).route.go(HALL);
  globalThis.performance = { getEntriesByType: () => [{ type: 'reload' }] };
  const after = page(t);
  assert.equal(after.route.wish.name, 'Hall');
  await after.to('walk');
  assert.equal(after.drawn(), 'Hall');
  after.route.clear();
  assert.equal(page(t).route.wish, null, 'End is the end, also after a reload');
});

test('after Follow me has run, no spot of the walker is kept for a link or a way back', async t => {
  const { app, route, to } = page(t);
  app.emit('follow', { on: true });
  await route.go(HALL);
  assert.equal(route.link().from, null);
  await to('orbit');
  assert.equal(route.back, null);
});

test('a new destination takes the old line off the screen before the new one is found', async t => {
  const { route, drawn } = page(t);
  await route.go(HALL);
  const next = route.go(GYM);
  assert.equal(drawn(), null);
  await next;
  assert.equal(drawn(), 'Gym');
});
