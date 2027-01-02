import test from 'node:test';
import assert from 'node:assert/strict';
import { createAreas, AREAS } from '../viewer/areas.js';
import { createEvents } from '../viewer/events.js';

const page = () => { const held = [], app = { ...createEvents(), draws: 0, invalidate() { app.draws++; }, hold: { run: fn => held.push(fn) } }; return { app, go: () => Promise.all(held.splice(0).map(fn => fn())) }; };

test('a part that cannot start leaves the others, and what comes after it does not start', async t => {
  t.mock.method(console, 'warn', () => {});
  const { app, go } = page(), late = [], list = [
    { name: 'a', code: async () => ({ make: () => 'A' }), start: m => m.make() },
    { name: 'b', code: async () => ({}), start: () => { throw new Error('a fault'); }, late: () => late.push('b') },
    { name: 'c', after: 'b', code: async () => assert.fail('asked for'), start: () => 'C' },
    { name: 'd', after: 'e', code: async () => ({}), start: (m, a) => `D after ${a.e}` },
    { name: 'e', code: async () => ({}), start: async () => 'E', there: a => a.emit('e:there') },
  ], areas = createAreas(app, null, list);
  let heard = 0; app.on('e:there', () => heard++); areas.all(); assert.equal(app.a, undefined, 'nothing before the hold lets it');
  assert.deepEqual(await go(), [true, false, false, true, true]);
  assert.deepEqual([app.a, app.b, app.c, app.d, app.e, late, heard, app.draws], ['A', undefined, undefined, 'D after E', 'E', ['b'], 1, 3]);
});

test('a part that is asked for sooner starts once', async () => {
  const { app, go } = page(); let made = 0; const areas = createAreas(app, null, [{ name: 'a', code: async () => ({}), start: () => ++made }]);
  const soon = areas.begin('a'); areas.all(); await go(); assert.equal(await soon, true); assert.equal(made, 1);
});

test('each part of the page has a name of its own and comes after one that is in the list', () => {
  const names = AREAS.map(a => a.name); assert.equal(new Set(names).size, names.length); for (const { after } of AREAS) if (after) assert.ok(names.includes(after), after);
});
