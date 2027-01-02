// The names with a hash (tools/web-export/release_names.mjs): a page asks for files of its own release alone.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { giveNames } from '../tools/web-export/release_names.mjs';
import { importsOf, startModules } from '../tools/web-export/preload.mjs';
import { ofRelease } from '../viewer/fetching.js';

const hash = t => createHash('sha256').update(t).digest('hex').slice(0, 12);
const PAGE = '<link rel="stylesheet" href="./style.css">\n<script type="importmap">{"imports":{"three":"./vendor/three.js","three/addons/":"./vendor/addons/"}}</script>\n<link rel="modulepreload" href="./app.js">\n<script type="module" src="./app.js"></script>';
const FILES = { 'index.html': PAGE, 'style.css': 'a{}', 'sw.js': '1', 'app.js': "import './viewer/ui.js';\nimport 'three/addons/x.js';", 'viewer/ui.js': "new Worker(import.meta.resolve('./job-worker.js'), { type: 'module' });", 'viewer/job-worker.js': "import { a } from './a.js';\nconst b = () => import('./b.js');",
  'viewer/a.js': "import * as T from '../vendor/three.js';", 'viewer/b.js': '2', 'viewer/facts.json': '{}', 'viewer/still.webp': 'w', 'vendor/three.js': '3', 'vendor/addons/x.js': '4' };
function site(t, more = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'names-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  for (const [f, text] of Object.entries({ ...FILES, ...more })) { mkdirSync(dirname(join(dir, f)), { recursive: true }); writeFileSync(join(dir, f), text); }
  const names = giveNames(dir), read = f => readFileSync(join(dir, f), 'utf8'), html = read('index.html');
  return { names, read, html, map: JSON.parse(/importmap">([^<]*)</.exec(html)[1]).imports };
}

test('each script, style sheet and data file has a name with its hash, and the page asks for those', t => {
  const { names, read, html, map } = site(t);
  for (const f of ['app.js', 'style.css', 'viewer/ui.js', 'viewer/facts.json', 'vendor/three.js']) { assert.equal(names[f], f.replace(/(\.\w+)$/, `.${hash(FILES[f])}$1`)); assert.equal(read(names[f]), FILES[f]); assert.equal(read(f), FILES[f], 'the plain name stays'); }
  assert.ok(!names['sw.js'] && !names['viewer/still.webp']); assert.equal(html.match(/(?:href|src)="[^"]+"/g).join(' '), `href="./${names['style.css']}" href="./${names['app.js']}" src="./${names['app.js']}"`);
  assert.equal(map.three, `./${names['vendor/three.js']}`); assert.equal(map['three/addons/x.js'], `./${names['vendor/addons/x.js']}`); assert.equal(map['./vendor/addons/x.js'], map['three/addons/x.js']); assert.equal(map['./viewer/facts.json'], `./${names['viewer/facts.json']}`);
});
test('a worker, which has no import map, gets scripts with the hashed names inside', t => {
  const { names, read } = site(t), worker = read(names['viewer/job-worker.js']), a = /from '\.\/(a\.[0-9a-f]{12}\.js)'/.exec(worker)[1], b = /import\('\.\/(b\.[0-9a-f]{12}\.js)'\)/.exec(worker)[1];
  assert.equal(names['viewer/job-worker.js'], `viewer/job-worker.${hash(worker)}.js`); assert.equal(read(`viewer/${b}`), '2'); assert.match(read(`viewer/${a}`), new RegExp(`'\\.\\./${names['vendor/three.js']}'`));
  assert.notEqual(site(t, { 'viewer/b.js': '5' }).names['viewer/job-worker.js'], names['viewer/job-worker.js'], 'a change below it gives it another name');
});
test('a change in one file changes the name of that file alone', t => {
  const a = site(t).names, b = site(t, { 'viewer/facts.json': '{"a":1}' }).names; assert.deepEqual(Object.keys(a).filter(f => a[f] !== b[f]), ['viewer/facts.json']);
});
test('the workers of the viewer, and all that they load, can have such names', t => {
  const root = fileURLToPath(new URL('..', import.meta.url)), dir = mkdtempSync(join(tmpdir(), 'names-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  const files = execFileSync('git', ['ls-files', '*.js', 'viewer/*.json', 'index.html'], { cwd: root, encoding: 'utf8' }).split('\n').filter(f => /^(viewer|vendor)\/|^[^/]+$/.test(f) && f);
  for (const f of files) { mkdirSync(dirname(join(dir, f)), { recursive: true }); writeFileSync(join(dir, f), readFileSync(join(root, f))); }
  writeFileSync(join(dir, 'style.css'), ''); const before = startModules(dir), names = giveNames(dir);
  const seen = new Set(), walk = f => { if (seen.has(f)) return; seen.add(f); assert.match(f, /\.[0-9a-f]{12}\.js$/, f); for (const n of importsOf(readFileSync(join(dir, f), 'utf8'))) { assert.ok(n.startsWith('.'), `${f} imports ${n}`); walk(join(dirname(f), n)); } };
  for (const w of ['viewer/aside-worker.js', 'viewer/ride-worker.js']) walk(names[w]); assert.ok(seen.size > 15);
  for (const f of before) assert.ok(names[f], f);
});
test('only the data files of the page get another address', () => { for (const u of ['./models/main/manifest.json', './viewer/facts.json', './textures/a.webp']) assert.equal(ofRelease(u), u, 'without a page'); });
test('no script asks for a part of the page by a plain address that the import map does not see', () => {
  const root = fileURLToPath(new URL('..', import.meta.url)), files = execFileSync('git', ['ls-files', 'app.js', 'viewer/*.js'], { cwd: root, encoding: 'utf8' }).split('\n').filter(Boolean);
  const plain = /\bfetch\(\s*['"`]\.\/viewer\/[^'"`]+\.json|\bimport\(\s*`\.|new Worker\((?!import\.meta\.resolve\()/;
  assert.deepEqual(files.flatMap(f => readFileSync(join(root, f), 'utf8').split('\n').filter(l => plain.test(l)).map(l => `${f}: ${l.trim().slice(0, 120)}`)), [], 'take ofRelease (viewer/fetching.js) or import.meta.resolve');
});
