// The mouse in walk and flight (viewer/input.js createInput) on a page of stand-ins: a click takes it, a refusal counts once, a drag turns the view.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createInput } from '../viewer/input.js';

function page({ lock = true } = {}) {
  const target = () => { const on = new Map(); return { style: {}, classList: { add() {}, remove() {}, toggle() {} }, dataset: {}, append() {}, appendChild() {}, setAttribute() {}, remove() {}, setPointerCapture() {}, getBoundingClientRect: () => ({ left: 0, width: 800, top: 0, height: 600 }),
    addEventListener(t, f) { (on.get(t) ?? on.set(t, []).get(t)).push(f); }, removeEventListener() {},
    send(type, e = {}) { let over = false; const event = { type, pointerType: 'mouse', pointerId: 1, button: 0, buttons: 0, clientX: 0, clientY: 0, preventDefault() {}, stopPropagation() {}, stopImmediatePropagation() { over = true; }, ...e }; for (const f of on.get(type) ?? []) { if (over) break; f(event); } } }; };
  const win = target(), doc = target(), canvas = target(), user = { isActive: false }, answers = [];
  Object.assign(win, { navigator: { userActivation: user, getGamepads: () => [] }, matchMedia: () => ({ matches: false }) });
  Object.assign(doc, { defaultView: win, createElement: target, pointerLockElement: null, activeElement: null, exitPointerLock() { doc.pointerLockElement = null; doc.send('pointerlockchange'); } });
  canvas.ownerDocument = doc;
  // the browser answers when the test says so
  if (lock) canvas.requestPointerLock = () => new Promise((yes, no) => answers.push({
    grant() { doc.pointerLockElement = canvas; doc.send('pointerlockchange'); yes(); }, refuse() { doc.send('pointerlockerror'); no(Object.assign(new Error(), { name: 'SecurityError' })); } }));
  const shown = [], overlay = target(); overlay.appendChild = el => shown.push(el); const input = createInput(canvas, overlay); input.setMode('walk'); input.setEnabled(true);
  const settle = () => new Promise(r => setTimeout(r)), move = (x, buttons = 0) => canvas.send('pointermove', { clientX: x, buttons });
  const press = x => { win.send('pointerdown', { clientX: x }); canvas.send('pointerdown', { clientX: x, buttons: 1 }); }, release = x => { user.isActive = true; canvas.send('pointerup', { clientX: x }); canvas.send('click', { clientX: x }); };
  return { shown, input, win, doc, canvas, user, answers, settle, move, press, release, click: x => { press(x); release(x); } };
}

test('a click after a refused one asks again and takes the mouse', async () => {
  const p = page(); p.click(10); p.answers[0].refuse(); await p.settle(); assert.equal(p.input.locked, false);
  p.click(10); assert.equal(p.answers.length, 2); p.answers[1].grant(); await p.settle(); assert.equal(p.input.locked, true);
});

test('a refused click still takes the mouse when it moves, one request at a time, as long as the browser lets the click count', async () => {
  const p = page(); p.click(10); p.move(11); assert.equal(p.answers.length, 1, 'the first is not answered yet'); p.answers[0].refuse(); await p.settle();
  p.move(12); p.move(13); assert.equal(p.answers.length, 2); p.answers[1].refuse(); await p.settle(); p.move(14); p.answers[2].grant(); await p.settle(); assert.equal(p.input.locked, true);
  p.doc.exitPointerLock(); p.move(20); assert.equal(p.answers.length, 3, 'freed on purpose, it is not asked for again');
  p.click(10); p.answers[3].refuse(); await p.settle(); p.user.isActive = false; p.move(15); p.user.isActive = true; p.move(16); assert.equal(p.answers.length, 4, 'the click is too long ago');
});

test('a press or a key for something else, and a mode without the mouse, take the click back', async () => {
  for (const other of [p => p.win.send('pointerdown'), p => p.win.send('keydown', { code: 'Slash' }), p => p.win.send('blur'), p => { p.input.setEnabled(false); p.input.setEnabled(true); }]) {
    const p = page(); p.click(10); p.answers[0].refuse(); await p.settle(); other(p); p.move(12); assert.equal(p.answers.length, 1);
  }
});

test('a drag turns the view whenever the mouse is free, and its end neither takes the mouse nor picks anything', async () => {
  for (const lock of [true, false]) {
    const p = page({ lock }); let picked = 0; p.canvas.addEventListener('click', () => picked++);
    p.press(100); p.move(160, 1); assert.ok(p.input.update(0.016).lookX !== 0, 'the view turns'); p.release(160);
    assert.deepEqual([p.answers.length, picked], [0, 0]); p.click(160); assert.deepEqual([p.answers.length, picked], [lock ? 1 : 0, 1], 'the next click is a click');
  }
  const p = page(); p.press(100); p.move(102, 1); p.release(102); assert.equal(p.answers.length, 1, 'a hand that shakes still clicks');
});

test('touch never asks for the mouse', () => { const p = page(); p.canvas.send('click', { pointerType: 'touch' }); assert.equal(p.answers.length, 0); });

test('the touch buttons show while touch is the last way of steering', () => {
  const p = page(), [stick, buttons] = p.shown, touch = { pointerType: 'touch', pointerId: 7, clientX: 90 }, see = (on, what) => assert.equal(!buttons.hidden, on, what);
  const tap = () => { p.canvas.send('pointerdown', touch); p.canvas.send('pointerup', touch); };
  see(false, 'nobody has touched'); tap(); see(true, 'a touch');
  p.doc.send('mousemove'); p.canvas.send('pointermove'); see(true, 'a mouse that only passes, and what a browser sends after a touch');
  p.win.send('keydown', { code: 'KeyW', target: p.canvas }); see(false, 'a key'); tap(); see(true, 'and a touch again');
  p.canvas.send('pointerdown', { buttons: 1 }); see(false, 'a press of the mouse'); tap();
  p.canvas.send('pointerdown', { ...touch, clientX: 1 }); assert.equal(stick.hidden, false); p.win.send('keydown', { code: 'KeyW', target: p.canvas }); assert.equal(stick.hidden, true, 'the stick goes with them'); p.canvas.send('pointermove', { ...touch, clientX: 9 }); see(true, 'the same finger moves on'); assert.equal(stick.hidden, false); p.canvas.send('pointerup', touch);
  tap(); p.doc.pointerLockElement = p.canvas; p.doc.send('pointerlockchange'); see(false, 'the mouse is taken'); tap(); p.doc.send('mousemove', { movementX: 0, movementY: 0 }); see(true); p.doc.send('mousemove', { movementX: 3, movementY: 0 }); see(false, 'and looks round');
  p.input.setEnabled(false); tap(); see(false, 'not in the view from above'); p.input.setEnabled(true); see(true, 'whose touch counts for the walk');
});

test('a finger takes the view with it: to the left shows what is on the right, down shows what is above', () => {
  const p = page(), touch = { pointerType: 'touch', pointerId: 7, clientX: 900, clientY: 50 }, look = (x, y) => { p.canvas.send('pointerdown', touch); p.canvas.send('pointermove', { ...touch, clientX: 900 + x, clientY: 50 + y }); const { lookX, lookY } = p.input.update(0.016); p.canvas.send('pointerup', touch); return [Math.sign(lookX) + 0, Math.sign(lookY) + 0]; };
  assert.deepEqual(look(-30, 0), [1, 0]); assert.deepEqual(look(0, 30), [0, 1]);
});
