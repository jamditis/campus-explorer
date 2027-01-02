import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createViewOwner } from '../viewer/view-owner.js';

// a view with the four owners of the viewer, recording every stop and change
function setup() {
  const log = [], changes = [];
  let cancels = 0;
  const v = createViewOwner({ cancel: () => { cancels++; }, changed: d => changes.push(d) });
  const stopper = name => (reason, next) => { log.push(`${name} stopped (${reason}, to ${next})`); v.release(name); };
  v.define('tour', { stop: stopper('tour'), mode: 'orbit' });
  v.define('film', { stop: stopper('film'), mode: 'orbit' });
  v.define('measure', { stop: stopper('measure'), mode: 'orbit', userDriven: true });
  v.define('follow', { stop: stopper('follow'), mode: 'walk', userDriven: true });
  return { v, log, changes, cancels: () => cancels };
}

test('one owner at a time: taking the view stops the one before, cancels moves and landing, and says so', () => {
  const { v, log, changes, cancels } = setup();
  assert.equal(v.owner, null);
  assert.equal(v.take('tour'), true);
  assert.equal(v.take('film'), true, 'the film starts during the tour');
  assert.equal(v.owner, 'film');
  assert.deepEqual(log, ['tour stopped (take, to film)']);
  assert.equal(cancels(), 2);
  assert.deepEqual(changes.map(c => [c.previous, c.owner]), [[null, 'tour'], ['tour', 'film']]);
  assert.equal(v.take('film'), false, 'taking it again changes nothing');
  assert.equal(cancels(), 2);
});

test('release: only the owner hands the view back', () => {
  const { v, changes } = setup();
  v.take('measure');
  assert.equal(v.release('tour'), false);
  assert.equal(v.owner, 'measure');
  assert.equal(v.release('measure'), true);
  assert.equal(v.owner, null);
  assert.equal(v.release('measure'), false, 'twice is a no-op');
  assert.equal(changes.at(-1).reason, 'release');
});

test('what an old owner does while it stops (release, a mode switch, a move) does not take the view from the new one', () => {
  const log = [];
  const v = createViewOwner();
  v.define('a', { stop: () => { log.push('a'); v.release('a'); } });
  // b's stop puts back the mode it found and moves the camera back: c, which runs in orbit, keeps the view
  v.define('b', { stop: () => { log.push('b'); v.mode('walk'); v.moved('b'); }, mode: 'orbit' });
  v.define('c', { stop: () => log.push('c'), mode: 'orbit' });
  v.take('a'); v.take('b'); v.take('c');
  assert.equal(v.owner, 'c');
  assert.deepEqual(log, ['a', 'b']);
  assert.equal(v.mode('walk'), true, 'once the handover is done, a mode switch counts again');
  assert.deepEqual(log, ['a', 'b', 'c']);
});

test('a move the user asks for takes the view, except from measure; the owner\'s own moves do not', () => {
  const { v, log } = setup();
  v.take('tour');
  assert.equal(v.moved('tour'), false, 'the tour flying to its next stop');
  assert.equal(v.owner, 'tour');
  assert.equal(v.moved(null), true, 'a search result while the tour runs');
  assert.equal(v.owner, null);
  assert.deepEqual(log, ['tour stopped (move, to null)']);
  v.take('measure');
  assert.equal(v.moved(null), false, 'the user moves the camera while measuring');
  assert.equal(v.owner, 'measure');
  assert.equal(v.moved(null), false);
  v.release('measure');
  assert.equal(v.moved(null), false, 'no owner: nothing to stop');
});

test('input on the view: the user takes it, except from measure; a move under way always stops', () => {
  const { v, log, cancels } = setup();
  assert.equal(v.input(), false, 'nobody owns it: only the move or landing stops');
  assert.equal(cancels(), 1);
  v.take('film');
  assert.equal(v.input(), true);
  assert.equal(v.owner, null);
  assert.deepEqual(log, ['film stopped (input, to null)']);
  v.take('measure');
  const n = cancels();
  assert.equal(v.input(), false, 'clicking points while measuring');
  assert.equal(v.owner, 'measure');
  assert.equal(cancels(), n + 1);
  v.take('follow');
  assert.equal(v.input(), false, 'dragging to look while following');
  assert.equal(v.owner, 'follow');
});

test('a mode switch the owner cannot run in gives the view to the user', () => {
  const { v, log } = setup();
  v.take('follow');
  assert.equal(v.mode('walk'), false);
  assert.equal(v.mode('orbit'), true, 'follow me leaves with walk mode');
  assert.deepEqual(log, ['follow stopped (mode, to null)']);
  v.take('tour');
  assert.equal(v.mode('orbit'), false);
  assert.equal(v.mode('fly'), true);
  assert.equal(v.owner, null);
  assert.equal(v.modeOf('measure'), 'orbit');
  assert.equal(v.modeOf('nobody'), null);
});

test('follow me during the tour, the tour during the film, the film during follow me: never two at once', () => {
  const { v, log } = setup();
  const seen = new Set();
  for (const name of ['tour', 'follow', 'tour', 'film', 'follow', 'measure', 'film', null]) {
    v.take(name);
    seen.add(v.owner);
    assert.equal(v.owner, name);
  }
  assert.equal(log.length, 7, 'each takeover stopped exactly the one before');
  assert.throws(() => v.take('doors'), /no view owner/);
});
test('the view is the user\'s while nobody owns it, and while they work in it', () => {
  const v = createViewOwner(); v.define('tour', { stop() {} }); v.define('measure', { stop() {}, userDriven: true });
  const seen = [v.byUser]; for (const name of ['tour', 'measure', null]) { v.take(name); seen.push(v.byUser); }
  assert.deepEqual(seen, [true, false, true, true]);
});
