// The live page with the changed files of a checkout over it (tools/viewer-test/lay.mjs)
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { changes, plain, serveLaid, sort } from '../tools/viewer-test/lay.mjs';

test('which changed files are laid over, and which need a build', () => {
  assert.deepEqual(sort(['viewer/ui.js', 'tests/a.mjs', 'README.md', 'package.json', 'models/main/a.glb', 'models/kit/cards/a.webp', 'viewer/paths.json', 'viewer/bloomfield.json', 'models/bloomfield/square_9_9.glb', 'styles/sky.css']), { laid: ['viewer/ui.js', 'models/kit/cards/a.webp', 'styles/sky.css'], built: ['models/main/a.glb', 'viewer/paths.json', 'viewer/bloomfield.json', 'models/bloomfield/square_9_9.glb'] });
  assert.deepEqual(['/', '/viewer/ui.d40cb4412023.js', '/vendor/three.module.js', '/viewer/sound/brook.webm'].map(plain), ['index.html', 'viewer/ui.js', 'vendor/three.module.js', 'viewer/sound/brook.webm']);
});

test('the changes of this branch alone count, and those that the live page has in the same file are named', t => {
  const dir = mkdtempSync(join(tmpdir(), 'lay-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-C', dir, '-c', 'user.name=t', '-c', 'user.email=t@example.com', ...a], { encoding: 'utf8' }).trim(), put = (f, text) => writeFileSync(join(dir, f), text);
  git('init', '-q', '-b', 'main'); for (const f of ['a', 'b', 'c']) put(f, '1'); git('add', '-A'); git('commit', '-qm', 'one'); git('checkout', '-qb', 'mine'); put('a', '2'); git('commit', '-qam', 'two');
  git('checkout', '-q', 'main'); put('a', '3'); put('b', '3'); git('commit', '-qam', 'live'); const live = git('rev-parse', 'HEAD'); git('checkout', '-q', 'mine'); put('c', '2'); put('d', 'new');
  assert.deepEqual(changes(live, dir), { mine: ['a', 'c', 'd'], both: ['a'] });
  git('checkout', '-qf', 'main'); mkdirSync(join(dir, 'styles')); put('styles/x.css', '1'); git('add', 'styles'); git('commit', '-qm', 'sheet'); const sheet = git('rev-parse', 'HEAD'); git('checkout', '-q', 'mine'); put('style.css', 'mine');
  assert.deepEqual(changes(sheet, dir).both, ['a', 'styles/x.css'], 'one own sheet brings all of them');
});

test('own files answer under their plain and their released names, all others come from the live page', async t => {
  const dir = mkdtempSync(join(tmpdir(), 'lay-')), far = createServer((q, s) => s.writeHead(q.url === '/gone' ? 404 : 200, { 'content-type': 'text/x' }).end(`live ${q.url}`)); await new Promise(f => far.listen(0, '127.0.0.1', f));
  mkdirSync(join(dir, 'viewer')); mkdirSync(join(dir, 'styles')); writeFileSync(join(dir, 'viewer/a.js'), 'mine'); writeFileSync(join(dir, 'style.css'), 'imports'); writeFileSync(join(dir, 'styles/b.css'), 'b'); writeFileSync(join(dir, 'styles/c.css'), 'c');
  const site = await serveLaid(['viewer/a.js', 'viewer/left.js', 'styles/b.css'], { root: dir, live: `http://127.0.0.1:${far.address().port}/` }); t.after(() => { site.close(); far.close(); far.closeAllConnections(); rmSync(dir, { recursive: true, force: true }); });
  const get = async p => { const r = await fetch(new URL(p, site.url)); return `${r.status} ${await r.text()}`; };
  assert.deepEqual(await Promise.all(['viewer/a.js', 'viewer/a.0123456789ab.js', 'viewer/left.js', 'style.0123456789ab.css', 'styles/c.css', 'viewer/z.js?q=1', '', 'gone', '%'].map(get)),
    ['200 mine', '200 mine', '404 deleted here', '200 imports', '200 c', '200 live /viewer/z.js?q=1', '200 live /', '404 live /gone', '502 URI malformed']);
});
