// The end of a long trip (viewer/ride-story.js): which lines and which pictures, without a browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { linesFor, picturesFor } from '../viewer/ride-story.js';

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
