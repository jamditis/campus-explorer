// tools/edge/worker.js: what it keeps, and what it must not keep. GitHub Pages and the cache are fakes.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import worker from '../tools/edge/worker.js';

const text = async res => { const b = Buffer.from(await res.arrayBuffer()); return (res.headers.get('content-encoding') === 'gzip' ? gunzipSync(b) : b).toString(); };
const v = text => createHash('sha256').update(text).digest('hex').slice(0, 12);
function site(answer) {
  const kept = new Map(), asked = [];
  globalThis.caches = { default: { match: async r => kept.get(r.url)?.clone(), put: async (r, res) => void kept.set(r.url, res) } };
  globalThis.fetch = async url => { asked.push(url); return answer(url); };
  const wait = [], get = async (url, init) => { const res = await worker.fetch(new Request(url, init), {}, { waitUntil: p => wait.push(p) }); await Promise.all(wait); return res; };
  return { asked, get };
}

test('a versioned file is kept for a year, and GitHub is asked once', async () => {
  const s = site(() => new Response('new', { headers: { 'Content-Type': 'model/gltf-binary', 'X-GitHub-Request-Id': 'x' } })), url = `https://redhawk.world/models/bloomfield/a.glb?v=${v('new')}`;
  const res = await s.get(url); assert.equal(await text(res), 'new'); assert.match(res.headers.get('cache-control'), /immutable/); assert.equal(res.headers.get('x-github-request-id'), null);
  assert.equal(await text(await s.get(url)), 'new');
  assert.deepEqual(s.asked, [`https://jamditis.github.io/campus-explorer/models/bloomfield/a.glb?v=${v('new')}`]);
});

test('a model comes packed, from the cache too', async () => {
  const s = site(() => new Response('new'.repeat(500))), url = `https://redhawk.world/models/main/geo/a.bin`;
  for (let i = 0; i < 2; i++) {
    const res = await s.get(url), body = Buffer.from(await res.arrayBuffer());
    assert.equal(res.headers.get('content-encoding'), 'gzip'); assert.equal(gunzipSync(body).toString(), 'new'.repeat(500));
  }
  assert.equal(s.asked.length, 1);
});

test('a copy that the visitor has costs a 304', async () => {
  const s = site(() => new Response('new', { headers: { ETag: '"6b-1"' } })), url = `https://redhawk.world/models/kit/kit.glb?v=${v('new')}`;
  assert.equal((await s.get(url)).status, 200);
  assert.equal((await s.get(url, { headers: { 'If-None-Match': 'W/"6b-1"' } })).status, 304);
  assert.equal((await s.get(url, { headers: { 'If-None-Match': '"5a-1"' } })).status, 200);
});

test('an old file under a new version is given, never kept', async () => {
  let now = 'old'; const s = site(() => new Response(now)), url = `https://redhawk.world/models/kit/kit.glb?v=${v('new')}`;
  assert.equal((await s.get(url)).headers.get('cache-control'), 'no-store');
  now = 'new'; assert.equal(await text(await s.get(url)), 'new');
});

test('pages are kept for a minute, a missing file not at all', async () => {
  const s = site(url => new Response('x', { status: url.endsWith('/none') ? 404 : 200 }));
  assert.equal((await s.get('https://redhawk.world/')).headers.get('cache-control'), 'public, max-age=60');
  const none = await s.get('https://redhawk.world/none'); assert.equal(none.status, 404); assert.equal(none.headers.get('cache-control'), 'no-store');
  const page = site(() => new Response('<p>', { headers: { 'Content-Type': 'text/html; charset=utf-8' } }));
  assert.match((await page.get('https://redhawk.world/')).headers.get('cache-control'), /no-transform/); // or Cloudflare adds its script
});

test('one address: www and http go to it, a folder keeps it, nothing is written', async () => {
  const s = site(() => new Response(null, { status: 301, headers: { Location: 'https://jamditis.github.io/campus-explorer/docs/' } }));
  for (const from of ['https://www.redhawk.world/a?b=1', 'http://redhawk.world/a?b=1']) assert.equal((await s.get(from)).headers.get('location'), 'https://redhawk.world/a?b=1');
  assert.equal((await s.get('https://redhawk.world/docs')).headers.get('location'), 'https://redhawk.world/docs/');
  assert.equal((await s.get('https://redhawk.world/', { method: 'POST' })).status, 405);
});
