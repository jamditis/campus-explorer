// The colour each material has in the published tiles, for export_web.py: a release copy of a .blend has lost its
// ortho images (the release strip feeds each such material a fixed stand-in colour), so its export would grey those
// materials; export_web.py sets each stand-in so the material exports the colour published from the original file.
//   node published_colours.mjs DIR PREFIX > published_colours.json
// DIR: models/main; PREFIX: '' (main: every tile not n_ or sw_), 'n_' or 'sw_'. Reads only untextured materials,
// by their exact names ('X' and 'X.001' can be different materials); a name that several tiles give different
// colours takes the most common one.
import { readdirSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const [dir, prefix = ''] = process.argv.slice(2);
const mine = f => f.endsWith('.glb') && (prefix ? f.startsWith(prefix) : !/^(n_|sw_|far_)/.test(f));
const votes = new Map();
for (const f of readdirSync(dir).filter(mine).sort()) {
  let doc;
  try { doc = await io.read(`${dir}/${f}`); } catch (e) { console.error(`published_colours: skip ${f}: ${e.message}`); continue; }
  for (const m of doc.getRoot().listMaterials()) {
    if (m.getBaseColorTexture()) continue;
    const k = m.getName(), c = m.getBaseColorFactor().map(v => +v.toFixed(4)).join(',');
    const v = votes.get(k) ?? new Map(); v.set(c, (v.get(c) ?? 0) + 1); votes.set(k, v);
  }
}
const out = {};
for (const [k, v] of [...votes].sort()) out[k] = [...v].sort((a, b) => b[1] - a[1])[0][0].split(',').map(Number);
process.stdout.write(JSON.stringify(out) + '\n');
console.error(`published_colours: ${Object.keys(out).length} materials`);
