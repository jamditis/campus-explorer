// What the caps of the memory (viewer/near-math.js) come to on a built site, counted from the files' own headers, no browser: what the tiles within
// the ring hold, at how many places some find no place under a cap and how far off such a square is drawn then, and what the film's shots still wait
// for as they start. Run it when the campus has grown, before the caps or the figures in docs/VIEWER.md ("Tiles near the visitor") change:
//   node tools/viewer-test/nearcount.mjs SITE [cap in MB, more of them] (default: the two caps of a computer). It takes a few seconds.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { chooseTiles, pointsOf, bytesOf, SMALL, LARGE, DESK, ROOMY, LATER } from '../../viewer/near-math.js';
import { joinSquares, reachOf, squareAway, pixelsOf } from '../../viewer/square-math.js';
import { pixelAngle } from '../../viewer/level-math.js';
import { hasCentre, squareDistance } from '../../viewer/schedule.js';

const LENS = { walk: 68, orbit: 50 };                    // degrees: viewer/player.js, viewer/shot-math.js BASE_FOV
const SCREENS = [1080, 1350, 1800, 2160];                // pixels of height
const GRID = { x0: -900, x1: 900, z0: -1500, z1: 700, step: 40 }; // metres: places over the campus
const START = { x: -168, z: 78 };                        // the walk's start

/** Width and height of a webp, png or jpeg, from its header. */
export function pictureSize(b) {
  if (b.toString('latin1', 0, 4) === 'RIFF') {
    const kind = b.toString('latin1', 12, 16);
    if (kind === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
    if (kind === 'VP8L') { const n = b.readUInt32LE(21); return [1 + (n & 0x3fff), 1 + ((n >> 14) & 0x3fff)]; }
    return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  }
  if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b.readUInt16BE(0) === 0xffd8) for (let i = 2; i + 9 < b.length; i += 2 + b.readUInt16BE(i + 2)) if (b[i + 1] >= 0xc0 && b[i + 1] <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
  throw Error('neither webp, png nor jpeg');
}

/**
 * What a GLB holds once it is unpacked: { geometry: bytes of its arrays and of the places of its instances, pictures: [{ uri, or null for one inside, size: [w, h] }] }.
 * `read(uri)`: the bytes of a file beside it.
 */
export function unpacked(b, read) {
  const n = b.readUInt32LE(12), j = JSON.parse(b.toString('utf8', 20, 20 + n)), bin = b.subarray(28 + n), used = new Set(); let geometry = 0;
  for (const p of (j.meshes ?? []).flatMap(m => m.primitives)) for (const i of [...Object.values(p.attributes), p.indices]) {
    const v = j.accessors[i]?.bufferView; if (v === undefined || used.has(v)) continue; used.add(v);
    const view = j.bufferViews[v], packed = view.extensions?.EXT_meshopt_compression; geometry += packed ? packed.count * packed.byteStride : view.byteLength;
  }
  for (const o of j.nodes ?? []) { const many = o.extensions?.EXT_mesh_gpu_instancing; if (many && o.mesh !== undefined) geometry += 64 * j.accessors[Object.values(many.attributes)[0]].count * j.meshes[o.mesh].primitives.length; }
  const pictures = (j.images ?? []).map(({ uri = null, bufferView }) => ({ uri, size: pictureSize(uri ? read(uri) : bin.subarray(j.bufferViews[bufferView].byteOffset ?? 0)) }));
  return { geometry, pictures };
}

const mb = n => Math.round(n / 1e6), at = (sorted, k) => sorted[Math.min(sorted.length - 1, Math.floor(k * sorted.length))];

async function main(site, caps) {
  const base = join(site, 'models/main'), manifest = JSON.parse(readFileSync(join(base, 'manifest.json'))), tiles = manifest.tiles.map(t => ({ ...t })), squares = joinSquares(tiles, manifest.levels), error = squares[0].errors[1];
  const parts = new Map(tiles.filter(hasCentre).map(t => { // as near-math.js contentsOf counts: the arrays twice, a picture once with its smaller copies, by its name
    const { geometry, pictures } = unpacked(readFileSync(join(base, t.file)), uri => readFileSync(join(base, dirname(t.file), uri)));
    return [t, [[t.file, 2 * geometry], ...pictures.map(({ uri, size: [w, h] }, i) => [uri ? join(dirname(t.file), uri) : `${t.file} ${i}`, w * h * 16 / 3])]];
  })), centred = [...parts.keys()], holds = list => bytesOf(list, t => parts.get(t)), download = list => list.reduce((n, t) => n + t.bytes, 0);
  console.log(`the campus: ${centred.length} files, ${mb(download(centred))} MB, in memory ${mb(holds(centred))} MB`);

  const places = []; for (let x = GRID.x0; x <= GRID.x1; x += GRID.step) for (let z = GRID.z0; z <= GRID.z1; z += GRID.step) if (centred.some(t => squareDistance(t, x, z) === 0)) places.push({ x, z });
  const choose = (p, ring, cap) => chooseTiles(centred, pointsOf({ mode: 'walk', focus: p, eye: p, lead: p, byEye: true }), { ring, cap }, { has: () => false, parts: t => parts.get(t) });
  for (const height of SCREENS) {
    const angle = pixelAngle(LENS.walk, height), ring = reachOf(error, angle) + DESK.margin, all = places.map(p => ({ p, n: holds([...choose(p, ring, Infinity).want]) })).sort((a, b) => a.n - b.n), most = all.at(-1);
    const start = [...choose(START, ring, Infinity).want];
    console.log(`\non foot, ${height} pixels, ring ${Math.round(ring)} m: ${mb(at(all, 0.5).n)} MB at half of ${places.length} places, ${mb(at(all, 0.9).n)} at nine of ten, ${mb(most.n)} at the worst (x ${most.p.x}, z ${most.p.z}); at the start ${start.length} files, ${mb(download(start))} MB, in memory ${mb(holds(start))} MB`);
    for (const cap of caps) {
      const off = places.flatMap(p => { const cut = choose(p, ring, cap).cut.filter(t => t.square); return cut.length ? [pixelsOf(error, Math.max(1, Math.min(...cut.map(t => squareAway(t.square, p)))), angle)] : []; });
      console.log(`  cap ${mb(cap)} MB: some find no place at ${(100 * off.length / places.length).toFixed(1)} % of them${off.length ? `, such a square is ${Math.max(...off).toFixed(2)} pixels off at the most` : ''}`);
    }
  }
  for (const how of [...caps.map(cap => ({ ring: DESK.margin, cap })), SMALL, LARGE]) await film(site, tiles, parts, error, how);
}

/**
 * Three films of each programme, one after the other: how much of what a shot sees is still to come when it starts, though it had all the time of the
 * one before it (what the cap leaves out until then), and how much the films load. `near`: a phone's ring and cap (near-math.js), or a computer's cap.
 */
async function film(site, tiles, parts, error, near) {
  const phone = near.jobs !== undefined, [height, aspect] = phone ? [1200, 2.1] : [1350, 1.6];
  globalThis.self ??= globalThis; const THREE = await import('../../vendor/three.module.js');
  const { PROGRAMMES } = await import('../../viewer/film-shots.js'), { planPlay } = await import('../../viewer/film-plan.js'), { viewsOf } = await import('../../viewer/cinema-math.js'), { parseRooms } = await import('../../viewer/rooms-math.js'), { parsePaths } = await import('../../viewer/route-math.js');
  const read = f => JSON.parse(readFileSync(join(site, 'viewer', f))), { places } = read('places.json'), { rooms, volumes } = parseRooms(read('rooms.json')), graph = parsePaths(read('paths.json')), box = new THREE.Box3();
  const reach = fov => reachOf(error, pixelAngle(fov, height)), ringAt = fov => (phone ? near.ring : reach(fov) + near.ring), ring = ringAt(LENS.orbit), { cap } = near;
  const pointsAt = ({ position, target, fov, later }) => { // as world.js foresee
    const cam = new THREE.PerspectiveCamera(fov, aspect, 0.5, 33000); cam.position.set(...position); cam.lookAt(...target); cam.updateMatrixWorld();
    const f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)), [x, y, z] = position;
    const p = { x, y, z, ring: ringAt(fov), only: true, later, sees: b => (box.min.fromArray(b), box.max.fromArray(b, 3), f.intersectsBox(box)) };
    return phone ? [p, { ...p, x: target[0], y: undefined, z: target[2], eye: { x, y, z }, reach: reach(LENS.orbit) }] : [p];
  };
  let seed = 0.31, seen = []; const rng = () => (seed = (seed * 9301 + 0.49297) % 1);
  console.log(`\nthe film on a ${phone ? 'phone' : 'computer'}, ring ${Math.round(ring)} m, cap ${mb(cap)} MB:`);
  for (const id of Object.keys(PROGRAMMES)) {
    const late = [], loaded = new Set(); let shots = 0, most = 0, here = new Set();
    for (let n = 0; n < 3; n++) {
      const rows = planPlay({ id, places, volumes, rooms, graph, rng, seen, lite: phone, focus: [START.x, START.z], rail: { at: 60000, light: ['set', -14.2], caption: '' } }); seen.push(...rows.flatMap(r => r.shot.id ?? [])); shots += rows.length;
      for (const [i, { shot }] of rows.entries()) {
        const how = { aspect, floor: 130 }, next = rows[i + 1]?.shot, points = [...viewsOf(shot, how), ...(next ? viewsOf(next, { ...how, later: 1 }) : [])].flatMap(pointsAt);
        const { want, rank } = chooseTiles(tiles, points, { ring, cap }, { has: t => here.has(t), parts: t => parts.get(t) ?? [] }), come = [...want].filter(t => rank.get(t) < LATER && !here.has(t));
        if (i && come.length) late.push(come.reduce((m, t) => m + t.bytes, 0) / 1e6);
        here = want; most = Math.max(most, bytesOf([...want], t => parts.get(t) ?? [])); for (const t of want) loaded.add(t);
      }
    }
    console.log(`  ${id}: ${shots} shots of three films load ${mb([...loaded].reduce((m, t) => m + t.bytes, 0))} MB, ${mb(most)} MB in memory at the most; ${late.length} shots still wait for something as they start, ${Math.max(0, ...late).toFixed(1)} MB at the most`);
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const [site, ...caps] = process.argv.slice(2); if (!site) { console.error('node tools/viewer-test/nearcount.mjs SITE [cap in MB, ...]'); process.exit(2); }
  await main(site, caps.length ? caps.map(c => +c * 1e6) : [DESK.cap, ROOMY.cap]);
}
