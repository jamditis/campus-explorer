import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStartupRenderer } from '../viewer/startup-error.js';

test('successful creation does not touch the page or change the renderer', () => {
  const renderer = {};
  const unused = new Proxy({}, { get() { throw Error('unexpected access'); } });
  assert.equal(createStartupRenderer(() => renderer, unused, unused), renderer);
});

test('failed creation exposes the existing error card, focuses retry and preserves the cause', () => {
  const ids = ['load', 'error', 'toast', 'canvas', 'load-text', 'error-text', 'retry'];
  const nodes = new Map(ids.map(id => [id, { id, hidden: true, inert: false }]));
  const classes = new Set();
  const get = id => nodes.get(id);
  let focused = false;
  let retries = 0;
  get('load').classList = { add(v) { classes.add(v); } };
  get('retry').focus = () => { focused = true; };
  const doc = { body: { children: [...nodes.values()].slice(0, 4) }, getElementById: get };
  const cause = Error('Error creating WebGL context.');

  assert.throws(() => createStartupRenderer(() => { throw cause; }, doc, () => { retries++; }),
    error => error === cause);
  assert.equal(get('error').hidden, false);
  assert.equal(get('error').inert, false);
  assert.equal(get('canvas').inert, true);
  assert(classes.has('failed'));
  assert(focused);
  assert.match(get('error-text').textContent, /couldn’t start WebGL/);
  assert.equal(retries, 0);
  get('retry').onclick();
  assert.equal(retries, 1);
});
