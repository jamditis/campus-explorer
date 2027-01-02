// Holes that a visitor on foot sees into (holes_geom.mjs), in both towns, on the built site (site.sh). One that
// holes.json does not have is named with its tile, a picture from the spot that saw it best and a link there, and the
// exit code is 1. The release's checks run it (after.yml); run it before a pull request that changes tiles.
//   node tools/web-export/holes.mjs SITE [--pictures DIR] [--list] [--place montclair|bloomfield]
// --list: print each place's holes as rows of holes.json.
import { fork } from 'node:child_process';
import { register } from 'node:module';
import { mkdirSync, readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import { toModel } from './glbcut.mjs';
import { kind } from './pave.mjs';

register('../../tests/three-hook.mjs', import.meta.url);

const PLACES = {
  montclair: { tiles: 'models/main', graph: 'viewer/paths.json', not: /^(far_houses|plain|skyline)/ },
  bloomfield: { tiles: 'models/bloomfield', graph: 'viewer/paths-bloomfield.json', not: /^$/ },
};
const HERE = new URL('./holes.json', import.meta.url);
const SQUARE = 160; // metres: the side of a campus tile

/** All triangles of a place's tiles in the model frame, which of them are ground, and the file of each. Trees and
 * shrubs (instanced) close nothing and are left out. */
async function read(dir, not) {
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  const parts = [], p = [0, 0, 0];
  let total = 0;
  for (const file of readdirSync(dir).filter(f => f.endsWith('.glb') && !not.test(f)).sort()) {
    const doc = await io.read(`${dir}/${file}`);
    for (const node of doc.getRoot().listNodes()) {
      const mesh = node.getMesh();
      if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
      const w = node.getWorldMatrix();
      for (const prim of mesh.listPrimitives()) {
        const pos = prim.getAttribute('POSITION'), index = prim.getIndices();
        if (prim.getMode() !== 4 || !pos) continue;
        const at = Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), n = index ? index.getCount() : pos.getCount();
        const t = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) t.set(at[index ? index.getScalar(i) : i], i * 3);
        const m = prim.getMaterial();
        parts.push({ t, file, ground: Boolean(kind(mesh.getName(), m?.getName() ?? '', m?.getExtras()?.cat ?? '')) });
        total += t.length;
      }
    }
  }
  const positions = new Float32Array(total), ground = new Uint8Array(total / 9), starts = [];
  let at = 0;
  for (const part of parts) {
    positions.set(part.t, at);
    if (part.ground) ground.fill(1, at / 9, (at + part.t.length) / 9);
    starts.push([at / 9, part.file]);
    at += part.t.length;
  }
  const fileOf = face => { let lo = 0, hi = starts.length - 1; while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (starts[mid][0] <= face) lo = mid; else hi = mid - 1; } return starts[lo][1]; };
  return { positions, ground, fileOf };
}

/** What the spot saw, drawn by rays: what is there in grey (ground greener), nothing in magenta, a ring at the hole. */
async function picture(THREE, bvh, ground, hole, path) {
  const W = 390, H = 600, TAN = Math.tan(38 * Math.PI / 180), eye = new THREE.Vector3(...hole.eye);
  const ahead = new THREE.Vector3(hole.x, hole.y, hole.z).sub(eye).normalize(), up = new THREE.Vector3(0, 0, 1);
  const right = new THREE.Vector3().crossVectors(ahead, up).normalize(), top = new THREE.Vector3().crossVectors(right, ahead);
  const ray = new THREE.Ray(eye), pixels = Buffer.alloc(W * H * 3);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    ray.direction.copy(ahead).addScaledVector(right, ((i + 0.5) / W * 2 - 1) * TAN * W / H).addScaledVector(top, (1 - (j + 0.5) / H * 2) * TAN).normalize();
    const hit = bvh.raycastFirst(ray, THREE.DoubleSide), ring = Math.abs(Math.hypot(i - W / 2, j - H / 2) - 40) < 2;
    let rgb = [255, 0, 200];
    if (ring) rgb = [255, 220, 0];
    else if (hit) {
      const v = Math.round(60 + 170 * Math.abs(hit.face.normal.dot(ray.direction)) / (1 + hit.distance / 120));
      rgb = ground[hit.faceIndex] ? [v * 0.8, v, v * 0.75] : [v, v, v];
    }
    pixels.set(rgb, (j * W + i) * 3);
  }
  await sharp(pixels, { raw: { width: W, height: H, channels: 3 } }).png().toFile(path);
}

/** The page at the spot, looking at the hole (viewer/permalink.js). */
function link(place, hole) {
  const view = p => [p[0], p[2], -p[1]].map(v => v.toFixed(1)).join(',');
  return `https://redhawk.world/#v=1${place === 'bloomfield' ? '&p=bloomfield' : ''}&m=walk&c=${view(hole.eye)}&t=${view([hole.x, hole.y, hole.z])}`;
}

async function check(place, site, { pictures, list }) {
  const THREE = await import('../../vendor/three.module.js'), geom = await import('./holes_geom.mjs');
  const { tiles, graph, not } = PLACES[place], { positions, ground, fileOf } = await read(`${site}/${tiles}`, not);
  const bvh = geom.world(positions), found = geom.holes(bvh, ground, geom.spots(JSON.parse(readFileSync(`${site}/${graph}`, 'utf8'))));
  if (list) { console.log(`  "${place}": ${JSON.stringify(found.filter(h => h.rays >= geom.KNOWN).map(h => [Math.round(h.x), Math.round(h.y)]))}`); return 0; }
  const known = JSON.parse(readFileSync(HERE, 'utf8'))[place];
  const { fresh, gone } = geom.judge(found, known);
  console.log(`holes: ${place}: ${found.filter(h => h.rays >= geom.SEEN).length} places that a visitor sees into, ${known.length} known, ${fresh.length} new`);
  for (const k of gone) console.log(`holes: ${place} [${k}] is closed: take its row out of tools/web-export/holes.json`);
  for (const [n, h] of fresh.entries()) {
    const name = `${place}_${Math.round(h.x)}_${Math.round(-h.y)}.png`;
    // (a town's tile is its square; the campus's tiles are not all squares)
    const where = `tile ${fileOf(h.face)}${place === 'montclair' ? `, square ${Math.floor(h.x / SQUARE)},${Math.floor(h.y / SQUARE)}` : ''}`;
    if (pictures && n < 12) { mkdirSync(pictures, { recursive: true }); await picture(THREE, bvh, ground, h, `${pictures}/${name}`); }
    console.log(`::error::new hole in ${place} at x ${h.x.toFixed(1)}, z ${(-h.y).toFixed(1)} (${where}): `
      + `${h.rays} rays from ${h.spots} spot(s) end on nothing.${pictures && n < 12 ? ` Picture: ${name} (magenta is nothing).` : ''} The spot: ${link(place, h)}`);
  }
  return fresh.length;
}

const [site, ...rest] = process.argv.slice(2);
if (!site) { console.error('usage: node holes.mjs SITE [--pictures DIR] [--list] [--place NAME]'); process.exit(2); }
const value = flag => (rest.includes(flag) ? rest[rest.indexOf(flag) + 1] : undefined);
const one = value('--place');
if (one) {
  process.exitCode = (await check(one, site, { pictures: value('--pictures'), list: rest.includes('--list') })) ? 1 : 0;
} else {
  // a process for each place: each holds the triangles of one town, and the two run side by side
  const runs = Object.keys(PLACES).map(place => new Promise(done => {
    fork(fileURLToPath(import.meta.url), [site, ...rest, '--place', place], { execArgv: ['--max-old-space-size=6000'] }).on('exit', code => done(code ?? 2));
  }));
  process.exitCode = Math.max(...await Promise.all(runs));
}
