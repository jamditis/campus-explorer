// The lite profile's campus ground: context.glb with its 1 m LiDAR terrain thinned where the thinning cannot be seen.
//   node terrain_lite.mjs IN.glb OUT.glb PATHS.json
// Of the terrain meshes (TERRAIN, by node name) only the triangle lists change: meshoptimizer collapses
// edges onto vertices the mesh already has, so every kept vertex stays exactly where the full profile draws it, and
// the walker, who stands on what is loaded, stands on the ground that is drawn. Each primitive (one per material) is
// simplified with its open edges locked (LockBorder), so its edges with the next material and with the tiles around
// it keep every vertex and no crack opens. The height error allowed grows with distance from the walking paths
// (PATHS, viewer/paths.json, and the context's own roads and footpaths): ZONES, near the paths first, each pass adding
// its step (passErr) to what the last left. A pass for a looser zone locks every vertex of the stricter zones (with a margin, so the triangles beside them keep theirs too).
// The pieces in the ground's slits (ground_seams.mjs) come along without the short strips under cracks (worthIt).
// Every other mesh, material and image is copied as it is; the file is meshopt compressed as the tile was.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { compactPrimitive } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { liteZones, passErr, worthIt, ZONES } from './terrain_zones.mjs';

const TERRAIN = /^Terrain_LiDAR_DTM_1m/, STRIPS = /^SW_ground_seam_strips_/, PAVING = /^(Footpaths_OSM|Roads_OSM)$/;
const [IN, OUT, PATHS] = process.argv.slice(2);
if (!IN || !OUT || !PATHS) { console.error('usage: node terrain_lite.mjs IN.glb OUT.glb PATHS.json'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(IN);
const nodes = doc.getRoot().listNodes();

// world positions of a primitive's vertices (accessors read as floats, quantized or not)
function world(node, prim) {
  const pos = prim.getAttribute('POSITION'), W = node.getWorldMatrix(), n = pos.getCount(), out = new Float32Array(n * 3), e = [];
  for (let i = 0; i < n; i++) {
    pos.getElement(i, e);
    for (let k = 0; k < 3; k++) out[i * 3 + k] = W[k] * e[0] + W[4 + k] * e[1] + W[8 + k] * e[2] + W[12 + k];
  }
  return out;
}

// the paths: walk graph edges and the context's own paving, as points every metre or so (x, z)
const pts = [];
const g = JSON.parse(readFileSync(PATHS, 'utf8')); // nodes x, z flat; edges [a, b, ...] (tools/places/build_paths.py)
const line = (a, b) => {
  const steps = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1])));
  for (let s = 0; s <= steps; s++) pts.push(a[0] + (b[0] - a[0]) * s / steps, a[1] + (b[1] - a[1]) * s / steps);
};
for (const [ia, ib] of g.edges) {
  const a = g.nodes.slice(ia * 2, ia * 2 + 2), b = g.nodes.slice(ib * 2, ib * 2 + 2);
  if (a.length === 2 && b.length === 2) line(a, b);
}
const fromGraph = pts.length / 2;
for (const node of nodes) {
  if (!PAVING.test(node.getName()) || !node.getMesh()) continue;
  // every triangle edge, a point a metre or so apart (a long straight edge has no vertex in its middle)
  for (const prim of node.getMesh().listPrimitives()) {
    const w = world(node, prim), J = prim.getIndices()?.getArray(); if (!J) continue;
    for (let t = 0; t < J.length; t += 3) for (let k = 0; k < 3; k++) {
      const a = J[t + k] * 3, b = J[t + (k + 1) % 3] * 3;
      line([w[a], w[a + 2]], [w[b], w[b + 2]]);
    }
  }
}
if (!fromGraph) { console.error(`terrain_lite: no path points read from ${PATHS}`); process.exit(1); }

let before = 0, after = 0, found = 0;
const byZone = ZONES.map(() => [0, 0]);
for (const node of nodes) {
  if (!TERRAIN.test(node.getName()) || !node.getMesh() || node.getExtension('EXT_mesh_gpu_instancing')) continue;
  found++;
  for (const prim of node.getMesh().listPrimitives()) {
    const idx = prim.getIndices(); if (!idx || prim.getMode() !== 4) continue;
    const P = world(node, prim), n = P.length / 3;
    const nor = prim.getAttribute('NORMAL'), N = new Float32Array(n * 3), e = [];
    if (nor) for (let i = 0; i < n; i++) { nor.getElement(i, e); N.set(e, i * 3); }
    const zone = liteZones(P, pts); // per vertex: index into ZONES (0 nearest the paths) and the lock for each pass
    let I = Uint32Array.from(idx.getArray());
    before += I.length / 3;
    for (let z = 0; z < ZONES.length; z++) {
      const lock = new Uint8Array(n); for (let i = 0; i < n; i++) lock[i] = zone.lockedIn(i, z) ? 1 : 0;
      [I] = MeshoptSimplifier.simplifyWithAttributes(I, P, 3, N, 3, [0.01, 0.01, 0.01], lock, 0, passErr(z), ['LockBorder', 'ErrorAbsolute']);
    }
    for (let t = 0; t < I.length; t += 3) { const z = Math.min(zone.of[I[t]], zone.of[I[t + 1]], zone.of[I[t + 2]]); byZone[z][1]++; }
    for (let t = 0, J = idx.getArray(); t < J.length; t += 3) { const z = Math.min(zone.of[J[t]], zone.of[J[t + 1]], zone.of[J[t + 2]]); byZone[z][0]++; }
    after += I.length / 3;
    const A = idx.getArray(), out = new A.constructor(I.length); out.set(I);
    idx.setArray(out);
    compactPrimitive(prim);
  }
}
let strips = 0;
for (const node of nodes) if (STRIPS.test(node.getName())) for (const prim of node.getMesh()?.listPrimitives() ?? []) {
  const idx = prim.getIndices(), A = idx.getArray(), kept = worthIt(world(node, prim), A);
  strips += (A.length - kept.length) / 3; idx.setArray(new A.constructor(kept)); compactPrimitive(prim);
}
if (!found) { console.error(`terrain_lite: no terrain node (${TERRAIN}) in ${IN}`); process.exit(1); }
mkdirSync(dirname(OUT), { recursive: true });
await io.write(OUT, doc);
console.log(`terrain_lite: ${before} -> ${after} terrain triangles (${ZONES.map((z, i) => `${z.err * 100} cm: ${byZone[i][0]} -> ${byZone[i][1]}`).join(', ')}), ${fromGraph} path points; ${strips} triangles of short strips left out`);
