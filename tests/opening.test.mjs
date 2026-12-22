// How a visit opens: the page's own first script (index.html), before any module has loaded.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { sunPosition } from '../viewer/sun.js';
import { CAMPUS } from '../viewer/geo.js';
import { still } from '../tools/viewer-test/lib.mjs';

const script = /<script>\n([\s\S]*?)<\/script>/.exec(readFileSync(new URL('../index.html', import.meta.url), 'utf8'))[1];
/** Run the script at `now` on a page: does it show the still of the afternoon? */
function poster(now, { hash = '', search = '', still = true, home = false } = {}) {
  const seen = [], page = { documentElement: { hasAttribute: () => still, classList: { add: c => seen.push(c) } } }, D = class extends Date { static now() { return now; } };
  new Function('document', 'location', 'matchMedia', 'navigator', 'Date', script)(page, { hash, search }, () => ({ matches: home }), {}, D);
  return seen.includes('poster');
}
const height = t => sunPosition(new Date(t), CAMPUS.lat, CAMPUS.lon).elevation;

test('the still of the afternoon shows by day only, and the page\'s short sum of the sun is right to half a degree', () => {
  let shown = 0, turns = 0;
  for (let day = 0; day < 1100; day += 3) for (let min = 0; min < 1440; min += 7) {
    const t = Date.UTC(2026, 0, 1 + day, 0, min), el = height(t), on = poster(t); shown += on; turns += Math.abs(el - 12) < 0.6;
    if (Math.abs(el - 12) >= 0.6) assert.equal(on, el > 12, `${new Date(t).toISOString()}: the sun is ${el.toFixed(1)} degrees up`);
  }
  assert.ok(shown > 1e4 && turns > 100, `${shown} ${turns}`);
});
test('no still over a shared view, on the home screen or without one; the checks\' fixed afternoon always has it', () => {
  const noon = Date.UTC(2026, 11, 22, 17), night = Date.UTC(2026, 11, 23, 2);
  assert.equal(poster(noon), true); assert.equal(poster(night), false); assert.equal(poster(night, { search: '?lite=0&live=0' }), true);
  assert.equal(poster(noon, { hash: '#v=1' }), false); assert.equal(poster(noon, { still: false }), false); assert.equal(poster(noon, { home: true }), false);
});
test('every page a tool opens holds the campus still in time, so no check depends on the hour or asks for the weather', () => {
  const tools = new URL('../tools/', import.meta.url), files = readdirSync(tools, { recursive: true }).filter(f => f.endsWith('.mjs') && !f.includes('node_modules'));
  const opens = files.flatMap(f => [...readFileSync(new URL(f, tools), 'utf8').matchAll(/\bpage\.goto\(.*/g)].map(m => [f, m[0]]));
  assert.ok(opens.length >= 7, `${opens.length} found`); for (const [f, line] of opens) assert.match(line, /\bstill\(/, `${f}: ${line}`);
  assert.equal(still('http://x/?a=1#v=1'), 'http://x/?a=1&live=0#v=1'); assert.equal(still('http://x/?live=1'), 'http://x/?live=1');
});
