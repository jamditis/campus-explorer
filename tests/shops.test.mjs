import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { KIND, TRADES, roomLightsOf } from '../viewer/window-math.js';

// The real squares of Bloomfield: behind which glass a shop is drawn. Shops whose glass the model does not have near their sign: none is drawn there.
const root = new URL('../', import.meta.url), skip = !existsSync(new URL('tools/web-export/node_modules/@gltf-transform/core', root)) && 'the export\'s node tools are not installed';
const WITHOUT = ['-72,7416'];

test('a shop is drawn behind the glass of every shop that we know, and behind no house', { skip }, async () => {
  const io = await (await import(new URL('tools/web-export/level_file.mjs', root))).reader(), dir = new URL('models/bloomfield/', root), at = [];
  for (const f of readdirSync(dir).filter(f => f.endsWith('.glb'))) {
    const panes = [];
    for (const n of (await io.read(new URL(f, dir).pathname)).getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) {
      if (p.getMaterial()?.getName() !== 'window' || n.getExtension('EXT_mesh_gpu_instancing')) continue;
      const a = p.getAttribute('POSITION'), m = n.getWorldMatrix(), xyz = new Float32Array(3 * a.getCount()), v = [];
      for (let i = 0; i < a.getCount(); i++) { a.getElement(i, v); for (let k = 0; k < 3; k++) xyz[3 * i + k] = m[k] * v[0] + m[4 + k] * v[1] + m[8 + k] * v[2] + m[12 + k]; }
      panes.push({ xyz, index: p.getIndices()?.getArray() ?? null });
    }
    roomLightsOf(panes).forEach((room, m) => { for (let v = 0; v < room.length / 4; v++) if (room[4 * v + 1] >> 6 === KIND.shop) at.push([panes[m].xyz[3 * v], panes[m].xyz[3 * v + 2]]); });
  }
  const bare = Object.values(TRADES).flat().filter(([x, z]) => !at.some(([a, b]) => Math.hypot(a - x, b - z) < 7)).map(String); assert.deepEqual(bare, WITHOUT);
  // the map's houses (tools/town/bloomfield/plan.json; its y runs north from z 7040): no shop's glass on their walls
  const houses = JSON.parse(readFileSync(new URL('tools/town/bloomfield/plan.json', root), 'utf8')).buildings.filter(b => b.use === 'house' || b.use === 'garage').flatMap(b => b.body.map(([ring]) => ring.map(([x, y]) => [x, 7040 - y])));
  const near = (ring, x, z) => ring.some(([a, b], i) => { const [c, d] = ring[(i + 1) % ring.length], ex = c - a, ez = d - b, t = Math.max(0, Math.min(1, ((x - a) * ex + (z - b) * ez) / (ex * ex + ez * ez || 1))); return Math.hypot(a + t * ex - x, b + t * ez - z) < 0.5; });
  assert.ok(houses.length > 700); assert.ok(at.length > 1000); for (const [x, z] of new Set(at)) assert.ok(!houses.some(ring => near(ring, x, z)), `a shop in a house at ${x.toFixed()}, ${z.toFixed()}`);
});
