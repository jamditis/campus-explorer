// The pictures on the walls of small rooms (viewer/smallrooms.json, models/kit/art/): each file is there and has its shape, and each hangs just before a wall of the published tiles.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import { register } from 'node:module';
import { campusTiles } from './campus-tiles.mjs';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis; globalThis.Image ??= class { set src(_) { this.height = 1; queueMicrotask(() => this.onload?.()); } }; // what the loader asks whether WebP works
const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js');
const at = f => new URL(`../${f}`, import.meta.url), { rooms } = JSON.parse(readFileSync(at('viewer/smallrooms.json')));
const hung = rooms.flatMap(room => (room.pictures ?? []).map(p => ({ room, p })));

/** Width and height of a lossy webp, and the names of its chunks. */
function webp(file) {
  const b = readFileSync(at(`models/kit/art/${file}`)), chunks = [];
  for (let i = 12; i + 8 <= b.length; i += 8 + b.readUInt32LE(i + 4) + (b.readUInt32LE(i + 4) & 1)) chunks.push(b.toString('latin1', i, i + 4));
  return { b, chunks, wide: b.readUInt16LE(26) & 0x3fff, high: b.readUInt16LE(28) & 0x3fff };
}

test('each picture has its files, in its own shape and without metadata, and a phone\'s is smaller', () => {
  assert.ok(hung.length);
  for (const { p } of hung) for (const q of [p, p.small].filter(Boolean)) {
    const { b, chunks, wide, high } = webp(q.file);
    assert.equal(createHash('sha256').update(b).digest('hex'), q.sha256, q.file);
    assert.deepEqual(chunks, ['VP8 '], `${q.file}: more than the picture`);
    assert.ok(Math.abs(wide / high / (p.size[0] / p.size[1]) - 1) < 0.005, `${q.file}: ${wide} x ${high} on ${p.size}`);
  }
  for (const { p } of hung) if (p.small) assert.ok(statSync(at(`models/kit/art/${p.small.file}`)).size < 0.5 * statSync(at(`models/kit/art/${p.file}`)).size);
});

test('each picture of the campus hangs upright, 1 to 10 mm before its board or wall', async () => {
  const blank = parser => { parser.loadTextureImage = async () => new THREE.Texture(); return { name: 'blank' }; }, loaded = new Map(); // only shapes count here
  const load = async file => { const b = readFileSync(at(`models/main/${file}`)), { scene } = await new GLTFLoader().register(blank).setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), './'); scene.updateMatrixWorld(true); return scene; };
  for (const { room, p } of hung.filter(h => h.room.place === 'montclair')) {
    const up = new THREE.Vector3(...p.up), across = new THREE.Vector3(...p.across), out = across.clone().cross(up), mid = new THREE.Vector3(...p.at), scenes = [];
    assert.ok(up.y > 0.99, `${p.file} leans`); assert.ok(Math.abs(up.dot(across)) < 1e-3);
    for (const t of campusTiles().filter(c => Math.hypot(c.center[0] - mid.x, c.center[1] - mid.z) < 200)) { if (!loaded.has(t.file)) loaded.set(t.file, await load(t.file)); scenes.push(loaded.get(t.file)); }
    const own = p.size[1] < 1 ? 0.01 : 0; // a label has a board of its own in the room's file
    for (const [s, h] of [[0, 0], [-0.45, -0.45], [0.45, -0.45], [-0.45, 0.45], [0.45, 0.45]]) {
      const from = mid.clone().addScaledVector(across, s * p.size[0]).addScaledVector(up, h * p.size[1]).addScaledVector(out, 0.2);
      const d = new THREE.Raycaster(from, out.clone().negate(), 0, 1).intersectObjects(scenes, true)[0]?.distance - 0.2;
      assert.ok(d > 0.001 && d < 0.01 + own, `${room.id}, ${p.file}: the wall is ${(d * 1000).toFixed(1)} mm behind it at ${s}, ${h}`);
    }
  }
});

test('a picture that is still on its way stops when its room goes', async () => {
  const { loadInto } = await import('../viewer/bitmap.js'), stop = new AbortController(), real = globalThis.fetch; let asked = null;
  globalThis.fetch = (_, { signal }) => { asked = signal; return new Promise((_, no) => signal.addEventListener('abort', () => no(signal.reason), { once: true })); };
  try { const load = loadInto(new THREE.Texture(), 'a.webp', { first: true, signal: stop.signal }); assert.equal(asked.aborted, false); stop.abort(); await assert.rejects(load); assert.ok(asked.aborted); } finally { globalThis.fetch = real; }
  const js = readFileSync(at('viewer/smallrooms.js'), 'utf8'); assert.match(js, /hang\(root, p, stop\.signal\)/); assert.match(js, /\{ first: true, signal \}/);
});
