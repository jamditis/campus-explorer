// viewer/phone.js: the Back and the keyboard of a phone, on a page of stand-ins.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createPhone, keyboardOver } from '../viewer/phone.js';

test('the keyboard counts from 80 pixels, and not while the page is zoomed', () => {
  assert.equal(keyboardOver(844, { height: 544, offsetTop: 0, scale: 1 }), 300);
  assert.equal(keyboardOver(844, { height: 500, offsetTop: 44, scale: 1 }), 300, 'the page was moved up for the field');
  assert.equal(keyboardOver(844, { height: 788, offsetTop: 0, scale: 1 }), 0, 'the bar of the browser');
  assert.equal(keyboardOver(844, { height: 422, offsetTop: 0, scale: 2 }), 0);
});

test('Back closes what is open, one thing at a time, and then it is the browser\u2019s again', () => {
  const classes = new Set(), els = { sky: { hidden: true }, info: { hidden: true } }, on = {}, heard = {}, alive = new Set(); let changed, steps = 0;
  class Watcher { constructor() { alive.add(this); } destroy() { alive.delete(this); } back() { alive.delete(this); this.onclose(); } }
  const saved = { ...globalThis }, body = { classList: { contains: c => classes.has(c) }, dispatchEvent(e) { assert.equal(e.key, 'Escape'); steps++; if (els.page) els.page = false; else classes.clear(); } };
  Object.assign(globalThis, { window: { CloseWatcher: Watcher }, CloseWatcher: Watcher, matchMedia: () => ({ matches: true }), document: { body, getElementById: id => els[id] }, addEventListener: (k, f) => { heard[k] = f; },
    MutationObserver: class { constructor(f) { changed = f; } observe() {} }, KeyboardEvent: class { constructor(type, o) { Object.assign(this, o); } } });
  try {
    const app = { view: { owner: null }, on: (k, f) => { on[k] = f; } }, back = () => [...alive][0].back(); createPhone(app); assert.equal(alive.size, 0, 'nothing is open: Back leaves the page');
    classes.add('menu-open'); els.page = true; changed(); changed(); assert.equal(alive.size, 1);
    back(); assert.deepEqual([steps, alive.size], [1, 1], 'from a page to the menu'); back(); assert.deepEqual([steps, alive.size], [2, 0], 'and the menu');
    app.view.owner = 'tour'; on.view(); assert.equal(alive.size, 1); app.view.owner = null; on.view(); assert.equal(alive.size, 0, 'the tour ended by itself');
    app.view.owner = 'follow'; on.view(); assert.equal(alive.size, 0); els.sky.hidden = false; changed(); assert.equal(alive.size, 1);
    heard.keydown({ isTrusted: true, key: 'Escape' }); els.sky.hidden = true; back(); assert.equal(steps, 2, 'a key that the page has heard is not sent again');
  } finally { for (const k of ['window', 'CloseWatcher', 'matchMedia', 'document', 'addEventListener', 'MutationObserver', 'KeyboardEvent']) if (k in saved) globalThis[k] = saved[k]; else delete globalThis[k]; }
});
