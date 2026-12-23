// The whole of supersede.mjs on a small tile: an area's own volumes also take what its outline has cut in the same run.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const tool = new URL('../tools/web-export/', import.meta.url);
const installed = existsSync(new URL('node_modules/@gltf-transform/core', tool));

test('a volume takes ground that the area\'s own outline cut in the same run', { skip: !installed && 'the export\'s node tools are not installed' }, async () => {
  const need = createRequire(new URL('package.json', tool));
  const { Document, NodeIO } = need('@gltf-transform/core');
  const { ALL_EXTENSIONS } = need('@gltf-transform/extensions');
  const { MeshoptDecoder } = need('meshoptimizer');
  const dir = mkdtempSync(join(tmpdir(), 'supersede-'));
  try {
    // a lawn 10 m square, x and y 0 to 10, in 1 m squares (viewer z is minus model y)
    const doc = new Document(), buf = doc.createBuffer(), P = [], I = [];
    for (let y = 0; y <= 10; y++) for (let x = 0; x <= 10; x++) P.push(x, 5, -y);
    for (let y = 0; y < 10; y++) for (let x = 0; x < 10; x++) { const a = y * 11 + x; I.push(a, a + 1, a + 12, a, a + 12, a + 11); }
    const prim = doc.createPrimitive().setMaterial(doc.createMaterial('lawn'))
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)).setBuffer(buf))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(I)).setBuffer(buf));
    doc.createScene().addChild(doc.createNode('Terrain').setMesh(doc.createMesh('Terrain').addPrimitive(prim)));
    await new NodeIO().write(join(dir, 'context.glb'), doc);
    const square = (x0, x1) => [[x0, -1], [x1, -1], [x1, 11], [x0, 11]];
    const rules = { areas: [{ name: 'here', skip: false, footprint: square(-1, 3.5), clip: ['^Terrain'], drop: [], tuck: 0.5, volumes: [{ name: 'under the house', ring: square(6.5, 11), drop: 'all' }] }] };
    writeFileSync(join(dir, 'rules.json'), JSON.stringify(rules));
    const run = () => execFileSync(process.execPath, ['supersede.mjs', join(dir, 'rules.json'), dir], { cwd: tool, encoding: 'utf8' });
    const area = async () => {
      await MeshoptDecoder.ready;
      const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
      let sum = 0;
      for (const node of (await io.read(join(dir, 'context.glb'))).getRoot().listNodes()) for (const p of node.getMesh()?.listPrimitives() ?? []) {
        const pos = p.getAttribute('POSITION'), ix = p.getIndices().getArray(), w = node.getWorldMatrix();
        const q = i => { const v = pos.getElement(ix[i], []); return [w[0] * v[0] + w[4] * v[1] + w[8] * v[2] + w[12], w[2] * v[0] + w[6] * v[1] + w[10] * v[2] + w[14]]; };
        for (let i = 0; i < ix.length; i += 3) { const [a, b, c] = [q(i), q(i + 1), q(i + 2)]; sum += Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2; }
      }
      return sum;
    };
    run();
    assert.ok(Math.abs(await area() - 30) < 0.5, `x 3.5 to 6.5 stays, 30 m2: ${await area()}`);
    run(); // done once: a second run changes nothing
    assert.ok(Math.abs(await area() - 30) < 0.5, `after a second run: ${await area()}`);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
