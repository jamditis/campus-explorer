// The card in the hand (viewer/card-held.js) and the hands that hold it, with their real files.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { register } from 'node:module';
import { NOTCH_AT, SHAPE, STUB_AT } from '../viewer/card-art.js';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis;
const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js'), { cardShape } = await import('../viewer/card-held.js');

test('the card is a ticket 1 high with its picture on the whole of each side', () => {
  const g = cardShape(); g.computeBoundingBox(); const { min, max } = g.boundingBox;
  assert.ok(Math.abs(max.y - min.y - 1) < 1e-6 && Math.abs(max.x - min.x - SHAPE) < 1e-6 && max.z > 0.005 && max.z < 0.02);
  const p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) assert.ok(Math.abs(uv.getX(i) - p.getX(i) / SHAPE - 0.5) < 1e-5 && Math.abs(uv.getY(i) - p.getY(i) - 0.5) < 1e-5);
  let notch = 1; for (let i = 0; i < p.count; i++) if (Math.abs(p.getY(i) - STUB_AT + 0.5) < 1e-4) notch = Math.min(notch, Math.abs(p.getX(i))); assert.ok(Math.abs(notch - SHAPE / 2 + NOTCH_AT) < 1e-3);
});

test('each character has a hand that leaves the name, the picture and the ends of the stub free', async () => {
  for (const id of ['hawk', 'hoodie', 'tee', 'screech']) {
    const url = new URL(`../models/walkers/hand-${id}.glb`, import.meta.url), b = readFileSync(url); assert.ok(statSync(url).size < 80e3);
    const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), './'), meshes = []; scene.updateMatrixWorld(true); scene.traverse(o => { if (o.isMesh) meshes.push(o); });
    assert.equal(meshes.length, 1); const [{ geometry: g, matrixWorld }] = meshes, v = new THREE.Vector3(); assert.ok(g.index.count / 3 < 12500 && g.attributes.color);
    let thumb = 0;
    for (let i = 0; i < g.attributes.position.count; i++) {
      v.fromBufferAttribute(g.attributes.position, i).applyMatrix4(matrixWorld); if (v.z < 0.005 || Math.abs(v.x) > SHAPE / 2 || v.y < -0.5) continue; // behind the card, or beside it
      thumb++; assert.ok(v.y < STUB_AT - 0.5, `${id}: over the line of holes at ${v.y}`); assert.ok(v.x > -0.06, `${id}: near the sign at ${v.x}`);
    }
    assert.ok(thumb > 20, `${id}: no thumb on the card`);
  }
});

test('a hand whose file does not come leaves the card alone, and not in the hand of another', () => {
  const code = readFileSync(new URL('../viewer/card-held.js', import.meta.url), 'utf8'), take = code.slice(code.indexOf('async function take'), code.indexOf("app.on('walker'"));
  assert.ok(take.indexOf('palm.visible = false') < take.indexOf('await fetch'));
});
