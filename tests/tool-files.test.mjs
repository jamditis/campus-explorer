// The key of the ground cache (site.sh): tools/web-export/tool_files.mjs reads a script with all that it is made of
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const tools = fileURLToPath(new URL('../tools/web-export/', import.meta.url));
const FILES = { 'step.mjs': "import { a } from './near.mjs';\nimport 'meshoptimizer';\nimport 'node:fs';\n", 'near.mjs': "export {\n  a } from './far.mjs';\n",
  'far.mjs': "export const a = new URL('list.json', import.meta.url);\n", 'list.json': '[1]\n', 'other.mjs': '// no step imports it\n' };

/** What tool_files.mjs says of step.mjs in a folder of its own, with some files changed (null: gone). */
function read(t, change = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'tool-files-')); t.after(() => rmSync(dir, { recursive: true }));
  for (const f of ['tool_files.mjs', 'package-lock.json']) copyFileSync(join(tools, f), join(dir, f));
  for (const [f, text] of Object.entries({ ...FILES, ...change })) if (text !== null) writeFileSync(join(dir, f), text);
  const { status, stdout, stderr } = spawnSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', join(dir, 'tool_files.mjs'), 'step.mjs'], { encoding: 'utf8' });
  return { status, stdout, stderr };
}

test('tool files: a change in the script, in an import of an import or in a file beside it shows, another script does not', t => {
  const { status, stdout } = read(t); assert.equal(status, 0);
  assert.ok(stdout.endsWith(`${process.version}\n`));
  for (const f of ['step.mjs', 'near.mjs', 'far.mjs', 'list.json']) assert.notEqual(read(t, { [f]: `${FILES[f]} ` }).stdout, stdout, f);
  assert.equal(read(t, { 'other.mjs': 'export const b = 2;\n' }).stdout, stdout);
});

test('tool files: a file that cannot be followed stops the build', t => {
  const bad = { 'a dynamic import': "const f = './far.mjs'; await import(f);", 'import.meta': "const at = import.meta.url; new URL('far.mjs', at);",
    require: "import { createRequire } from 'node:module';", 'a package that is not pinned': "import 'left-pad';", 'a missing import': "import './gone.mjs';",
    'a missing file beside it': "new URL('gone.json', import.meta.url);", 'broken code': 'import {' };
  for (const [what, text] of Object.entries(bad)) { const r = read(t, { 'near.mjs': text }); assert.equal(r.status, 1, what); assert.match(r.stderr, /^tool files: /, what); }
});
