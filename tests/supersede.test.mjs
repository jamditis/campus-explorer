// The whole of supersede.mjs on a small tile: an area's own volumes also take what its outline has cut in the same run,
// and an outline that grew cuts a tile again.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { hashOf } from '../tools/web-export/claim.mjs';

const tool = new URL('../tools/web-export/', import.meta.url);
const installed = existsSync(new URL('node_modules/@gltf-transform/core', tool));

/** A folder with a lawn 10 m square (x and y 0 to 10, in 1 m squares) as `tile`: `cut(rules)` runs the tool on it, `area()` measures what is left. */
async function lawn(body, tile = 'context.glb') {
  const need = createRequire(new URL('package.json', tool));
  const { Document, NodeIO } = need('@gltf-transform/core');
  const { ALL_EXTENSIONS } = need('@gltf-transform/extensions');
  const { MeshoptDecoder } = need('meshoptimizer');
  const dir = mkdtempSync(join(tmpdir(), 'supersede-'));
  try {
    // viewer z is minus model y
    const doc = new Document(), buf = doc.createBuffer(), P = [], I = [];
    for (let y = 0; y <= 10; y++) for (let x = 0; x <= 10; x++) P.push(x, 5, -y);
    for (let y = 0; y < 10; y++) for (let x = 0; x < 10; x++) { const a = y * 11 + x; I.push(a, a + 1, a + 12, a, a + 12, a + 11); }
    const prim = doc.createPrimitive().setMaterial(doc.createMaterial('lawn'))
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)).setBuffer(buf))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(I)).setBuffer(buf));
    doc.createScene().addChild(doc.createNode('Terrain').setMesh(doc.createMesh('Terrain').addPrimitive(prim)));
    await new NodeIO().write(join(dir, tile), doc);
    const cut = areas => {
      writeFileSync(join(dir, 'rules.json'), JSON.stringify({ areas }));
      return execFileSync(process.execPath, ['supersede.mjs', join(dir, 'rules.json'), dir], { cwd: tool, encoding: 'utf8', stdio: 'pipe' });
    };
    const area = async () => {
      await MeshoptDecoder.ready;
      const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
      let sum = 0;
      for (const node of (await io.read(join(dir, tile))).getRoot().listNodes()) for (const p of node.getMesh()?.listPrimitives() ?? []) {
        const pos = p.getAttribute('POSITION'), ix = p.getIndices().getArray(), w = node.getWorldMatrix();
        const q = i => { const v = pos.getElement(ix[i], []); return [w[0] * v[0] + w[4] * v[1] + w[8] * v[2] + w[12], w[2] * v[0] + w[6] * v[1] + w[10] * v[2] + w[14]]; };
        for (let i = 0; i < ix.length; i += 3) { const [a, b, c] = [q(i), q(i + 1), q(i + 2)]; sum += Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2; }
      }
      return sum;
    };
    const meshes = async () => {
      const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
      return (await io.read(join(dir, tile))).getRoot().listMeshes().map(m => m.getName());
    };
    await body(cut, area, meshes);
  } finally { rmSync(dir, { recursive: true, force: true }); }
}
const square = (x0, x1) => [[x0, -1], [x1, -1], [x1, 11], [x0, 11]];
const skip = !installed && 'the export\'s node tools are not installed';
const here = (x1, more = {}) => ({ name: 'here', skip: false, footprint: square(-1, x1), clip: ['^Terrain'], drop: [], tuck: 0.5, ...more });

test('a volume takes ground that the area\'s own outline cut in the same run', { skip }, () => lawn(async (cut, area) => {
  const rules = [here(3.5, { volumes: [{ name: 'under the house', ring: square(6.5, 11), drop: 'all' }] })];
  cut(rules);
  assert.ok(Math.abs(await area() - 30) < 0.5, `x 3.5 to 6.5 stays, 30 m2: ${await area()}`);
  cut(rules); // done once: a second run changes nothing
  assert.ok(Math.abs(await area() - 30) < 0.5, `after a second run: ${await area()}`);
}));

test('a building that a volume takes out whole leaves nothing in the file', { skip }, () => lawn(async (cut, area, meshes) => {
  assert.deepEqual(await meshes(), ['Terrain']);
  cut([{ name: 'hall', skip: false, volumes: [{ name: 'old hall', meshes: ['Terrain'], drop: 'all' }] }]);
  assert.equal(await area(), 0);
  assert.deepEqual(await meshes(), []); // a phone would load it and never draw it
}));

test('a grown outline cuts a tile again only when the area names its earlier rules', { skip }, () => lawn(async (cut, area) => {
  cut([here(3.5)]);
  assert.throws(() => cut([here(6.5)]), /done with other rules/);
  assert.ok(Math.abs(await area() - 65) < 0.5, `nothing changed: ${await area()}`);
  const grown = here(6.5, { earlier: [hashOf(here(3.5))] });
  assert.equal(hashOf(grown), hashOf(here(6.5))); // the list says nothing about what is cut
  cut([grown]);
  assert.ok(Math.abs(await area() - 35) < 0.5, `x 6.5 to 10 stays, 35 m2: ${await area()}`);
  cut([grown]);
  assert.ok(Math.abs(await area() - 35) < 0.5, `after a second run: ${await area()}`);
}));

test('a scripted volume cuts a shared scripted tile where no area claims ground', { skip }, () => lawn(async (cut, area) => {
  const hall = { name: 'hall', skip: false, volumes: [{ name: 'old rooms', ring: square(6.5, 11), drop: 'all', scripted: true }] };
  cut([hall]);
  assert.ok(Math.abs(await area() - 65) < 0.5, `x 0 to 6.5 stays, 65 m2: ${await area()}`);
}, 'sw_t_0_0.glb'));

test('a volume that would empty another area\'s own tile stops the run, and the tile stays', { skip }, () => lawn(async (cut, area) => {
  const quad = { name: 'quad', skip: false, volumes: [{ name: 'old walls', ring: square(-1, 11), drop: 'all', scripted: true }] };
  assert.throws(() => cut([quad, { name: 'gates', skip: false }]), e => /sw_gatespapa_t_0_0\.glb by quad \(old walls\)/.test(e.stderr));
  assert.ok(Math.abs(await area() - 100) < 0.5, `the tile is whole: ${await area()}`);
}, 'sw_gatespapa_t_0_0.glb'));
