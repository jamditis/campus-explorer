// What nobody sees from where the walk starts (SPAWN in app.js) moves out of the start square's tiles into files of
// their own, so a slow phone can stand there sooner: the inside of the parking deck behind the theater was a third of
// the square's download. The files are models/main/rest_t_x_y.glb, and n_rest_ and sw_rest_ for the other sources: later
// steps go by a file's prefix. A tile with nothing to see there stays as it is. A mesh moves when nothing of it shows all
// round, at eye level, from the start and from six points round it, or almost nothing of a big one: the tiles that make
// up the square are drawn there into a depth buffer, and leaves and glass hide nothing. start.json names these files and
// the circle the walk can stand in without them; the manifest marks each with it (`clear`, manifest.py), and the viewer
// takes them right after the first tiles.
//   node start_cut.mjs DIR APP.js [--files]   (--files: only says where the walk starts and which files it reads; DIR: models/main, rewritten in place; APP.js: the viewer's app.js, for SPAWN)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { linearPart } from './pack.mjs';
import { pixels, surfaces } from './seen.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const EYE = 1.65, ROUND = 10;         // metres: eye height, and how far round the start the walk can stand without the rest
const SMALL = { start: 1500, round: 3500 }; // a big mesh moves at up to this many pixels of the 6 million (UNVERIFIED, by eye)
const BIG = 3000;                     // triangles: a smaller mesh moves only when nothing of it shows (a lamp's globe, a sign)
const TILE = 160;
const CARDS = /ShrubLeafCard/; // the shrubs' leaf cards hide nothing and get files of their own (leaves.mjs)

/** The meshes of a node in world space, one item per primitive and instance. */
function itemsOf(node, owner) {
  const mesh = node.getMesh(), w = node.getWorldMatrix(), inst = node.getExtension('EXT_mesh_gpu_instancing'), out = [];
  const get = (name, i, otherwise) => inst.getAttribute(name)?.getElement(i, []) ?? otherwise;
  const places = !inst ? [null] : Array.from({ length: inst.listAttributes()[0].getCount() }, (_, i) =>
    ({ t: get('TRANSLATION', i, [0, 0, 0]), l: linearPart(get('ROTATION', i, [0, 0, 0, 1]), get('SCALE', i, [1, 1, 1])) }));
  for (const prim of mesh.listPrimitives()) {
    const p = prim.getAttribute('POSITION'), mat = prim.getMaterial(), e = [0, 0, 0];
    if (prim.getMode() !== 4 || !p) continue;
    const ix = prim.getIndices()?.getArray() ?? Uint32Array.from({ length: p.getCount() }, (_, i) => i);
    const clear = (mat && mat.getAlphaMode() !== 'OPAQUE') || /glass/i.test(`${mat?.getName()} ${mesh.getName()}`);
    for (const at of places) {
      const pos = new Float32Array(p.getCount() * 3);
      for (let i = 0; i < p.getCount(); i++) {
        let [x, y, z] = p.getElement(i, e);
        if (at) [x, y, z] = [0, 1, 2].map(k => at.l[k] * x + at.l[3 + k] * y + at.l[6 + k] * z + at.t[k]);
        for (let k = 0; k < 3; k++) pos[i * 3 + k] = w[k] * x + w[4 + k] * y + w[8 + k] * z + w[12 + k];
      }
      out.push({ owner, pos, ix, clear });
    }
  }
  return out;
}

/** Where the walk starts, and the tiles of that square: all that the cut depends on. */
function startOf(dir, app) {
  const spawn = /^const SPAWN = \{ x: (-?[\d.]+), z: (-?[\d.]+)/m.exec(readFileSync(app, 'utf8'));
  if (!spawn) throw new Error(`${app}: no SPAWN`);
  const x = +spawn[1], z = +spawn[2], square = `t_${Math.floor(x / TILE)}_${Math.floor(-z / TILE)}.glb`;
  return { x, z, files: readdirSync(dir).filter(f => f === square || f.endsWith(`_${square}`)).sort() };
}

async function main(dir, app) {
  const { x, z, files } = startOf(dir, app);
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const tiles = [], items = [], size = new Map();
  const seen = new Set();
  for (const f of files) {
    const tile = { f, doc: await io.read(`${dir}/${f}`) }; tiles.push(tile);
    tile.doc.getRoot().listNodes().forEach((node, i) => {
      if (CARDS.test(node.getMesh()?.getName() ?? '')) seen.add(`${f} ${i}`);
      else if (node.getMesh()) size.set(`${f} ${i}`, node.getMesh().listPrimitives().reduce((n, p) => n + (p.getIndices() ?? p.getAttribute('POSITION')).getCount() / 3, 0));
      if (node.getMesh() && !seen.has(`${f} ${i}`)) for (const it of itemsOf(node, `${f} ${i}`)) items.push(it);
    });
  }
  const top = surfaces(items, x, z)[0];
  if (top === undefined) throw new Error(`no ground at the start (${x}, ${z})`);
  for (let k = -1; k < 6; k++) { // the start, then the points round it
    const a = k * Math.PI / 3, at = k < 0 ? [x, z] : [x + ROUND * Math.cos(a), z + ROUND * Math.sin(a)];
    const y = k < 0 ? top : surfaces(items, ...at).find(h => h < top + 1.5) ?? top; // not a roof or a crown
    const sum = new Map();
    pixels(items, [at[0], y + EYE, at[1]]).forEach((n, i) => sum.set(items[i].owner, (sum.get(items[i].owner) ?? 0) + n));
    for (const [owner, n] of sum) if (n > (size.get(owner) < BIG ? 0 : k < 0 ? SMALL.start : SMALL.round)) seen.add(owner);
  }
  const write = async (doc, from, to) => {
    await doc.transform(prune());
    doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    const glb = keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), from, to));
    writeFileSync(to, glb); return glb.length;
  };
  // without the meshes `out` says: each goes with its instance transforms, or the file keeps carrying their bytes
  const without = (doc, out) => doc.getRoot().listNodes().forEach((node, i) => {
    if (!node.getMesh() || !out(i)) return;
    const e = node.getExtension('EXT_mesh_gpu_instancing');
    node.setExtension('EXT_mesh_gpu_instancing', null); node.setMesh(null);
    for (const a of e?.listAttributes() ?? []) a.dispose(); e?.dispose();
  });
  const late = [];
  for (const { f, doc } of tiles) {
    const nodes = doc.getRoot().listNodes(), hidden = i => !seen.has(`${f} ${i}`);
    const n = nodes.filter((node, i) => node.getMesh() && hidden(i)).length;
    if (!n || !/^(n_|sw_)?t_/.test(f)) continue; // base tiles only: a small scripted area is not worth a second file
    if (n === nodes.filter(node => node.getMesh()).length) { late.push(f); console.log(`start cut ${f}: nothing seen from the start`); continue; }
    const path = `${dir}/${f}`, name = f.replace('t_', 'rest_t_'), rest = await io.read(path);
    without(rest, i => !hidden(i)); without(doc, hidden);
    for (const s of rest.getRoot().listScenes()) s.setExtras({}); // the tile's scene extras stay with the tile
    const moved = await write(rest, path, `${dir}/${name}`), left = await write(doc, path, path);
    late.push(name);
    console.log(`start cut ${f}: ${n} meshes not seen from the start, ${(moved / 1e6).toFixed(2)} MB in ${name}, ${(left / 1e6).toFixed(2)} MB left`);
  }
  writeFileSync(`${dir}/start.json`, JSON.stringify({ clear: [x, z, ROUND], files: late }));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [, , dir, app, only] = process.argv;
  if (!dir || !app || (only && only !== '--files')) { console.error('usage: node start_cut.mjs DIR APP.js [--files]'); process.exit(2); }
  if (only) { const { x, z, files } = startOf(dir, app); console.log([x, z, ...files].join(' ')); } else await main(dir, app);
}
