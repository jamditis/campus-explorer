import { test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { startTips } from '../viewer/tips.js';

// a page with one icon button and the listeners startTips adds
function page({ svg = true, text = '' } = {}) {
  const on = {}, tip = { style: {}, hidden: true, offsetWidth: 40, offsetHeight: 20, setAttribute() {} };
  const button = {
    getAttribute: k => (k === 'aria-label' ? 'Map' : null), querySelector: () => (svg ? {} : null), textContent: text,
    getBoundingClientRect: () => ({ left: 0, top: 0, right: 40, bottom: 40, width: 40, height: 40 }),
  };
  button.closest = () => button;
  const doc = {
    createElement: () => tip, body: { append() {} }, documentElement: { clientWidth: 400, clientHeight: 800 },
    addEventListener: (type, f) => { on[type] = f; },
  };
  startTips(doc);
  const send = (type, pointerId, x = 20, y = 20, pointerType = 'touch') => on[type]({ type, pointerId, pointerType, clientX: x, clientY: y, target: button });
  const click = (pointerId, target = button) => { let stopped = false; on.click({ pointerId, target, preventDefault() {}, stopPropagation() { stopped = true; } }); return stopped; };
  return { tip, send, click };
}

test('a second finger during a hold leaves the hold alone', () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  try {
    const { tip, send } = page();
    send('pointerdown', 1);
    send('pointerdown', 2, 300, 600); // another finger lands, moves and lifts
    send('pointermove', 2, 350, 650);
    send('pointerup', 2, 350, 650);
    mock.timers.tick(450);
    assert.equal(tip.hidden, false, 'the first finger still held long enough to show the name');
    send('pointercancel', 2);
    assert.equal(tip.hidden, false, 'the other finger cancelling does not hide it');
    send('pointerup', 1);
    assert.equal(tip.hidden, true, 'lifting the holding finger hides it');
  } finally { mock.timers.reset(); }
});

test('a button with one or two symbols for text gets a bubble; a word does not', () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  try {
    for (const [text, shows] of [['×', true], ['⋯', true], ['Go', false]]) {
      const { tip, send } = page({ svg: false, text });
      send('pointerdown', 1);
      mock.timers.tick(450);
      assert.equal(tip.hidden, !shows, text);
    }
  } finally { mock.timers.reset(); }
});

test('a mouse click on the held button during a hold still goes through', () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  try {
    const { tip, send, click } = page();
    send('pointerdown', 1);
    mock.timers.tick(450);
    send('pointerdown', 7, 20, 20, 'mouse');
    assert.equal(tip.hidden, true, 'the mouse ends the hold');
    assert.equal(click(), false, "the mouse's click is not swallowed");
  } finally { mock.timers.reset(); }
});

test("another finger's click during a hold does not use up the held button's swallow", () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  try {
    const { tip, send, click } = page();
    send('pointerdown', 1);
    mock.timers.tick(450);
    send('pointerdown', 2, 300, 600);
    send('pointerup', 2, 300, 600);
    assert.equal(click(2, { closest() { return this; } }), false, 'the other button is pressed');
    assert.equal(click(2), false, "another finger's tap on the held button presses it");
    send('pointerup', 1);
    assert.equal(tip.hidden, true);
    assert.equal(click(1), true, "the holding finger's click is still swallowed");
  } finally { mock.timers.reset(); }
});
