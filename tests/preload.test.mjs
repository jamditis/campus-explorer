// The scripts in the page's head (tools/web-export/preload.mjs): all that the start needs, and nothing that comes later.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { importsOf, startModules, withPreloads } from '../tools/web-export/preload.mjs';

const root = fileURLToPath(new URL('..', import.meta.url)), html = readFileSync(root + 'index.html', 'utf8');

test('static imports and re-exports count, import() and comments do not', () => {
  const code = `import './a.js';\nimport x, { y as z } from "./b.js";\nimport * as T from 'three';\nimport {\n  one,\n  two,\n} from './c.js';\nexport { q } from './d.js';\nexport * from './e.js';\n/* import './no.js'; */\n// import './no2.js';\nconst l = () => import('./later.js');\nexport const from = 'x';\n`;
  assert.deepEqual(importsOf(code), ['./a.js', './b.js', 'three', './c.js', './d.js', './e.js']);
});

test('the page asks for every script of its start at once, each one once, and for none that it loads later', () => {
  const files = startModules(root), text = f => readFileSync(root + f, 'utf8');
  assert.deepEqual(files.slice(0, 2), ['viewer/ride-start.js', 'app.js'], 'the train of the start first'); assert.equal(new Set(files).size, files.length);
  for (const f of ['vendor/three.module.js', 'vendor/three-mesh-bvh.module.js', 'look.js', 'viewer/world.js', 'viewer/ui.js']) assert.ok(files.includes(f), f);
  for (const f of files) for (const n of importsOf(text(f)).filter(n => n.startsWith('.'))) assert.ok(files.includes(new URL(n, 'x:/' + f).pathname.slice(1)), `${f}: ${n}`);
  const later = new Set(files.flatMap(f => [...text(f).matchAll(/\bimport\('(\.[^']+)'\)/g)].map(m => new URL(m[1], 'x:/' + f).pathname.slice(1))));
  assert.ok(later.has('viewer/trains.js')); assert.ok(!files.includes('viewer/trains.js')); assert.ok(!files.includes('viewer/finds.js'));
});

test('the list stands behind the import map, which no browser takes after the first module', () => {
  const page = withPreloads(html, ['app.js', 'vendor/three.module.js']), map = page.indexOf('type="importmap"'), first = page.indexOf('rel="modulepreload"');
  assert.equal(page.match(/fetchpriority="low"/g).length, 2, 'the still and the style sheet go ahead of the scripts');
  assert.ok(map > 0 && first > map); assert.equal(page.match(/rel="modulepreload" href="\.\/[a-z./]+"/g).length, 2); assert.equal(page.replace(/<link rel="modulepreload"[^>]*>\n/g, ''), html);
  assert.throws(() => withPreloads('<p>', []), /import map/);
});
