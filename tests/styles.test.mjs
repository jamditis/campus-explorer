import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { joinedStyles } from '../tools/web-export/join_styles.mjs';

const root = fileURLToPath(new URL('..', import.meta.url)), css = joinedStyles(root);

test('each area\'s style sheet is in the page once, and the site build leaves none out', () => {
  const named = [...readFileSync(`${root}style.css`, 'utf8').matchAll(/styles\/([a-z-]+\.css)"/g)].map(m => m[1]);
  assert.deepEqual([...named].sort(), readdirSync(`${root}styles`).sort()); assert.doesNotMatch(css, /@import/);
  for (const [, url] of css.matchAll(/url\((?!"?data:)"?([^)"]+)/g)) assert.ok(readFileSync(root + url).length, url);
});

test('each block of an area\'s sheet closes in that sheet', () => {
  for (const f of readdirSync(`${root}styles`)) { const s = readFileSync(`${root}styles/${f}`, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/"[^"]*"/g, ''); assert.equal(s.split('{').length, s.split('}').length, f); }
});
