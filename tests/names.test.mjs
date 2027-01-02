import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const PAGE = new Set(['document', 'history', 'location', 'screen', 'window', 'self', 'matchMedia', 'Image']); // the browser's, though some script has a variable of that name

test('no script of the page uses a name that only another one defines, and none imports a name for nothing', () => {
  const root = fileURLToPath(new URL('..', import.meta.url)), files = ['app.js', 'look.js', 'trees.js', ...readdirSync(`${root}viewer`).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)];
  const found = JSON.parse(execFileSync(process.execPath, ['--expose-internals', '--no-warnings', 'tools/ci/names.cjs', ...files], { cwd: root, encoding: 'utf8' })), all = new Set(files.flatMap(f => found[f].has));
  for (const f of files) assert.deepEqual({ unknown: found[f].unknown.filter(n => all.has(n) && !(n in globalThis) && !PAGE.has(n)), unused: found[f].unused }, { unknown: [], unused: [] }, f);
});
