import test from 'node:test';
import assert from 'node:assert/strict';
import { createEvents } from '../viewer/events.js';

test('a listener that throws stops neither the ones after it nor the emitter, and is told once for each message', () => {
  const told = [], heard = [], { on, emit } = createEvents((text, e) => told.push([text, e.message]));
  let n = 0;
  on('frame', () => heard.push('a')); on('frame', () => { throw new Error(n++ < 3 ? 'lost' : 'other'); }); on('frame', d => heard.push(d));
  for (let i = 1; i <= 4; i++) emit('frame', i);
  assert.deepEqual(heard, ['a', 1, 'a', 2, 'a', 3, 'a', 4]);
  assert.deepEqual(told, [['a listener of "frame" failed', 'lost'], ['a listener of "frame" failed', 'other']]);
});

test('a listener comes off by what `on` returned, also while its event runs, and by `off`', () => {
  const heard = [], { on, off, emit } = createEvents(), b = () => heard.push('b'), once = on('x', () => { once(); heard.push('once'); }); on('x', b);
  emit('x'); emit('x'); off('x', b); emit('x'); emit('nobody hears it'); off('never', b);
  assert.deepEqual(heard, ['once', 'b', 'b']);
});
