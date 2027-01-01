// The end of a long trip (viewer/ride-story.js): which lines and which pictures, without a browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { createStory, linesFor, picturesFor } from '../viewer/ride-story.js';

const root = new URL('../', import.meta.url);
const { facts } = JSON.parse(readFileSync(new URL('viewer/facts.json', root), 'utf8'));

test('a trip tells its own lines and those of any trip, and no keyboard hint to a touch screen', () => {
  const some = [{ text: 'a', direction: 'any' }, { text: 'b', direction: 'to-bloomfield' }, { text: 'c', direction: 'to-montclair' }, { text: 'd', direction: 'any', needs: 'keyboard' }];
  assert.deepEqual(linesFor(some, 'bloomfield', false).sort(), ['a', 'b', 'd']);
  assert.deepEqual(linesFor(some, 'montclair', true).sort(), ['a', 'c']);
  assert.ok(linesFor(facts, 'bloomfield', true).length > 20 && linesFor(facts, 'montclair', true).length > 20);
});

test('six pictures in all, the three of the destination first, each a file of the site', () => {
  const there = picturesFor('bloomfield'), home = picturesFor('montclair');
  assert.equal(new Set(there).size, 6); assert.deepEqual([...there].sort(), [...home].sort());
  assert.ok(there.slice(0, 3).every(p => p.includes('bloomfield')) && home.slice(0, 3).every(p => p.includes('montclair')));
  for (const p of there) assert.ok(existsSync(new URL(p, root)), p);
});

/** Enough of a page for the story: elements that keep their listeners, and a facts file that comes when `send` is called. */
function stage(t) {
  const made = [], element = tag => {
    const on = {}, e = {
      tag, children: [], textContent: '', offsetWidth: 0, complete: false, naturalWidth: 0, classList: { add() {}, remove() {} },
      addEventListener: (type, f) => { (on[type] ??= []).push(f); }, fire: type => on[type]?.splice(0).forEach(f => f()),
      append: c => e.children.push(c), replaceChildren: () => { e.children = []; }, remove() {},
    };
    made.push(e); return e;
  };
  const was = { document: globalThis.document, fetch: globalThis.fetch, matchMedia: globalThis.matchMedia };
  let send; const file = new Promise(r => { send = () => r({ json: async () => ({ facts }) }); });
  Object.assign(globalThis, { document: { createElement: element }, fetch: () => file, matchMedia: () => ({ matches: false }) });
  t.after(() => Object.assign(globalThis, was));
  const load = img => { Object.assign(img, { complete: true, naturalWidth: 1 }); img.fire('load'); };
  return { story: createStory(), pictures: () => made.filter(e => e.tag === 'img'), send: () => { send(); return new Promise(r => setImmediate(r)); }, load, made };
}

test('lines that arrive after the view is still are shown at once', async t => {
  const { story, made, send } = stage(t);
  story.ahead('Bloomfield'); story.run();
  const line = made.find(e => e.tag === 'p');
  assert.equal(line.textContent, '');
  await send();
  assert.notEqual(line.textContent, '');
});

test('a picture that loads after its trip ended stays out of the next one', t => {
  const { story, pictures, load } = stage(t);
  story.ahead('Bloomfield'); story.run(); story.end(); story.clear();
  load(pictures()[0]);
  assert.deepEqual(story.box.children, []);
  story.ahead('Montclair'); story.run(); load(pictures().at(-1));
  assert.match(story.box.children.find(c => c.tag === 'img').src, /ending-montclair-1/);
});
