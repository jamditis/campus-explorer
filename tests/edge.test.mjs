// The site at Cloudflare: tools/edge/worker.js (what the Worker beside the files says), publish.sh (which files a release holds) and the page at the old address.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import worker from '../tools/edge/worker.js';

const hash = text => createHash('sha256').update(text).digest('hex').slice(0, 12);
const get = (path, answer, init) => worker.fetch(new Request(`https://redhawk.world${path}`, init), { ASSETS: { fetch: async () => answer } });
const file = () => new Response('new', { headers: { 'Cache-Control': 'public, max-age=60', 'Content-Encoding': 'gzip', ETag: '"1"' } });

test('a model is kept for a year only under the hash of what is in it', async () => {
  const res = await get(`/models/kit/kit.glb?v=${hash('new')}`, file());
  assert.match(res.headers.get('cache-control'), /immutable/); assert.equal(res.headers.get('content-encoding'), 'gzip'); assert.equal(res.headers.get('etag'), '"1"'); assert.equal(await res.text(), 'new');
  const old = await get(`/models/kit/kit.glb?v=${hash('newer')}`, file());
  assert.equal(old.headers.get('cache-control'), 'no-store'); assert.equal(await old.text(), 'new');
  assert.equal((await get('/models/kit/kit.glb', file())).headers.get('cache-control'), 'public, max-age=60');
});

test('a missing file is a 404 that nobody keeps; a copy that the visitor has stays a 304', async () => {
  const none = await get('/none', new Response(null, { status: 404 })); assert.equal(none.status, 404); assert.equal(none.headers.get('cache-control'), 'no-store');
  assert.equal((await get(`/models/kit/kit.glb?v=${hash('new')}`, new Response(null, { status: 304 }))).status, 304);
});

test('a release keeps the files of the pages that are open, and has its own there before its page', t => {
  const dir = mkdtempSync(join(tmpdir(), 'edge-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  const edge = join(dir, 'tools/edge'), log = join(dir, 'log'), wrangler = join(dir, 'wrangler');
  cpSync(new URL('../tools/edge', import.meta.url), edge, { recursive: true, filter: f => !f.includes('node_modules') });
  // stands for Cloudflare: writes down what each deploy holds
  writeFileSync(wrangler, `#!/bin/bash\ncd '${dir}/.release' && find . -type f ! -name _headers | sort | while read -r f; do printf '%s=%s ' "$f" "$(cat "$f")"; done >> '${log}'; test -s _headers; echo >> '${log}'\n`); chmodSync(wrangler, 0o755);
  const release = files => {
    const site = join(dir, 'site'); rmSync(site, { recursive: true, force: true });
    for (const [name, text] of Object.entries(files)) { mkdirSync(dirname(join(site, name)), { recursive: true }); writeFileSync(join(site, name), text); }
    if (existsSync(log)) rmSync(log);
    execFileSync(join(edge, 'publish.sh'), [site], { env: { ...process.env, WRANGLER: wrangler }, stdio: 'pipe' });
    return readFileSync(log, 'utf8').trim().split('\n').map(l => l.trim());
  };
  assert.deepEqual(release({ 'index.html': '1', 'tex/a': 'a' }), ['./index.html=1 ./tex/a=a']);
  assert.deepEqual(release({ 'index.html': '2', 'tex/b': 'b' }), ['./index.html=1 ./tex/a=a ./tex/b=b', './index.html=2 ./tex/a=a ./tex/b=b']);
  assert.deepEqual(release({ 'index.html': '3', 'tex/b': 'b' }), ['./index.html=2 ./tex/a=a ./tex/b=b', './index.html=3 ./tex/a=a ./tex/b=b']);
  for (let i = 4; i <= 10; i++) release({ 'index.html': String(i) });
  assert.equal(release({ 'index.html': '11' }).at(-1), './index.html=11 ./tex/a=a ./tex/b=b');
  const later = hours => { for (const d of readdirSync(join(dir, '.past'))) { const t = Date.now() / 1000 - hours * 3600; utimesSync(join(dir, '.past', d), t, t); } };
  assert.equal(release({ 'index.html': '12' }).at(-1), './index.html=12 ./tex/a=a ./tex/b=b', 'more than ten releases in a day: a page that is open keeps its files');
  later(25); release({ 'index.html': '13' });
  assert.equal(release({ 'index.html': '14' }).at(-1), './index.html=14', 'older than a day and more than ten releases ago');
  release({ 'index.html': '15', 'tex/c': 'c' }); release({ 'index.html': '16' }); later(25);
  for (let i = 17; i <= 24; i++) release({ 'index.html': String(i) });
  assert.equal(release({ 'index.html': '25' }).at(-1), './index.html=25 ./tex/c=c', 'older than a day, but of the last ten releases');
  assert.equal(release({ 'index.html': '26' }).at(-1), './index.html=26');
});

test('the old address forwards to the same path, query and place in the map', () => {
  const script = readFileSync(new URL('../tools/edge/old-address/index.html', import.meta.url), 'utf8').split('<script>')[1].split('</script>')[0];
  const to = from => { const url = new URL(from); let out; new Function('location', script)({ pathname: url.pathname, search: url.search, hash: url.hash, replace: u => { out = u; } }); return out; };
  assert.equal(to('https://jamditis.github.io/campus-explorer/?sw=0#v=1&m=walk'), 'https://redhawk.world/?sw=0#v=1&m=walk');
  assert.equal(to('https://jamditis.github.io/campus-explorer/docs/a.html'), 'https://redhawk.world/docs/a.html');
  assert.equal(to('https://jamditis.github.io/campus-explorer'), 'https://redhawk.world');
});
