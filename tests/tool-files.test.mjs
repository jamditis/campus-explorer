// The keys of the build caches (site.sh): tools/web-export/tool_files.mjs tells what a script is made of
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url)), tools = join(root, 'tools/web-export');
const skip = !existsSync(join(tools, 'node_modules/esbuild')) && 'the export\'s node tools are not installed';
const FILES = { 'step.mjs': "import { a } from './near.mjs';\nimport 'meshoptimizer';\nimport 'node:fs';\nconsole.log(a);\n", 'near.mjs': "export {\n  a } from './far.mjs';\n",
  'far.mjs': "// a list\nexport const a = new URL('list.json', import.meta.url);\nexport const spare = 1;\n", 'list.json': '[1]\n', 'other.mjs': '// no step imports it\n' };

/** A folder for the tool, as deep as its own. */
function place(t) {
  const top = mkdtempSync(join(tmpdir(), 'tool-files-')), dir = join(top, 'tools/web-export'); t.after(() => rmSync(top, { recursive: true }));
  mkdirSync(dir, { recursive: true }); symlinkSync(join(tools, 'node_modules'), join(dir, 'node_modules'));
  for (const f of ['tool_files.mjs', 'package-lock.json']) copyFileSync(join(tools, f), join(dir, f));
  return { top, dir };
}
const run = (dir, ...script) => spawnSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', join(dir, 'tool_files.mjs'), ...script], { encoding: 'utf8', maxBuffer: 1e8 });
/** What tool_files.mjs says of step.mjs in a folder of its own, with some files changed. */
function read(t, change = {}) {
  const { dir } = place(t);
  for (const [f, text] of Object.entries({ ...FILES, ...change })) writeFileSync(join(dir, f), text);
  return run(dir, 'step.mjs');
}

test('tool files: a change in the script, in an import of an import or in a file beside it shows, another script does not', { skip }, t => {
  const { status, stdout, stderr } = read(t); assert.equal(status, 0, stderr);
  assert.ok(stdout.endsWith(`${process.version}\n`));
  const changed = { 'step.mjs': FILES['step.mjs'].replace('log(a)', 'log(a, 1)'), 'near.mjs': `${FILES['near.mjs']}console.log(2);\n`, 'far.mjs': FILES['far.mjs'].replace('new URL', '[1] && new URL'), 'list.json': '[2]\n' };
  for (const [f, text] of Object.entries(changed)) assert.notEqual(read(t, { [f]: text }).stdout, stdout, f);
  assert.equal(read(t, { 'other.mjs': 'export const b = 2;\n' }).stdout, stdout);
});

test('tool files: a comment and a part that the script does not use leave the key as it is', { skip }, t => {
  const { stdout } = read(t), far = FILES['far.mjs'];
  for (const text of [far.replace('a list', 'the list'), far.replace('spare = 1', 'spare = 2'), `${far}export const more = { b: /x/ };\n`]) assert.equal(read(t, { 'far.mjs': text }).stdout, stdout, text);
  assert.notEqual(read(t, { 'far.mjs': `${far}globalThis.more = 1;\n` }).stdout, stdout, 'a statement that does something counts');
});

test('tool files: a file that cannot be followed stops the build', { skip }, t => {
  const bad = { 'a dynamic import': "const f = './far.mjs'; await import(f);", 'import.meta': "const at = import.meta.url; new URL('far.mjs', at);",
    require: "import { createRequire } from 'node:module';", 'another hook': "register('./far.mjs', import.meta.url);", 'a package that is not pinned': "import 'left-pad';",
    'a missing import': "import './gone.mjs';", 'a missing dynamic import': "await import('./gone.mjs');", 'a missing file beside it': "new URL('gone.json', import.meta.url);", 'broken code': 'import {' };
  for (const [what, text] of Object.entries(bad)) { const r = read(t, { 'near.mjs': text }); assert.equal(r.status, 1, what); assert.match(r.stderr, /^tool files: /, what); }
});

test('tool files: the detail levels are made again for a rule that they use, and for no other change of the viewer', { skip }, t => {
  const { top, dir } = place(t), copy = (from, want) => { mkdirSync(join(top, from), { recursive: true }); for (const f of readdirSync(join(root, from))) if (want.test(f)) copyFileSync(join(root, from, f), join(top, from, f)); };
  copy('tools/web-export', /\.(mjs|json)$/); copy('viewer', /\.js$/); copy('vendor', /\.module\.js$/); copy('tests', /^three-hook\.mjs$/);
  const LAMPS = '--apart=../../viewer/lamp-math.js:lampKind,litSurface', key = () => { const r = run(dir, LAMPS, 'levels.mjs'); assert.equal(r.status, 0, r.stderr); return r.stdout; }, whole = key();
  const change = (file, from, to) => {
    const at = join(top, file), text = readFileSync(at, 'utf8'), now = text.replace(from, to); assert.notEqual(now, text, `${file} has ${from}`);
    writeFileSync(at, now); const k = key(); writeFileSync(at, text); return k === whole;
  };
  assert.equal(change('viewer/surfaces.js', /rough: 0\.\d+/, 'rough: 0.5'), true, 'how rough a surface is shows in no level');
  assert.equal(change('viewer/tone.js', /concrete: \[1\.\d+/, 'concrete: [1.5'), false, 'the colour of concrete does');
  assert.equal(change('viewer/tone.js', 'roof|membrane', 'roof'), false, 'what counts as a roof does');
  assert.equal(change('viewer/window-math.js', /$/, '\nexport const unused = 1;\n'), true);
  assert.equal(change('tools/web-export/level_geom.mjs', /$/, '\n// a comment\n'), true);
  assert.equal(change('vendor/three.module.js', /$/, '\n'), false, 'a library counts whole');
  assert.equal(change('viewer/lamp-math.js', 'const LIT = [', 'const LIT = [[/a_new_sign/i, 1], '), true, 'the rules for lamps are in the key of each square, by what they say of it');
  assert.equal(run(dir, LAMPS.replace(',litSurface', ''), 'levels.mjs').status, 1, 'no other rule of that file may be used');
  assert.equal(key(), whole);
});
