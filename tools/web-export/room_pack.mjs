// The raw rooms of tools/town/rooms.py as the files the viewer loads near their doors: points shared, meshopt, 16-bit places.
//   node tools/web-export/room_pack.mjs RAW_DIR models/rooms viewer/smallrooms.json
// The json has for each room its door, its inside, its file and what else its scene's extras say (viewer/smallrooms-math.js).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

const [raw, out, about] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
const rooms = [], hash = bytes => createHash('sha256').update(bytes).digest('hex');
const art = join(dirname(out), 'kit', 'art'), pictureOf = file => ({ file, sha256: hash(readFileSync(join(art, file))) }); // what hangs on a room's wall, and the smaller file of it for a phone
const hung = ({ name, ...at }) => ({ ...at, ...pictureOf(`${name}.webp`), ...(existsSync(join(art, `${name}-small.webp`)) && { small: pictureOf(`${name}-small.webp`) }) });
for (const file of readdirSync(raw).filter(f => f.endsWith('.glb')).sort()) {
  const doc = await io.read(join(raw, file)), scene = doc.getRoot().listScenes()[0], { room } = scene.getExtras();
  if (!room) throw new Error(`${file}: no room in the extras of its scene`);
  scene.setExtras({});
  await doc.transform(dedup({ keepUniqueNames: true }), weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizationVolume: 'scene', quantizeNormal: 8 }));
  await io.write(join(out, file), doc);
  const bytes = readFileSync(join(out, file));
  rooms.push({ ...room, ...(room.pictures && { pictures: room.pictures.map(hung) }), file, bytes: bytes.length, sha256: hash(bytes) });
  console.log(`${file}: ${bytes.length} bytes, ${doc.getRoot().listMeshes().length} meshes`);
}
writeFileSync(about, `${JSON.stringify({ about: 'The rooms behind the doors of buildings (tools/town/rooms.py), written by tools/web-export/room_pack.mjs: places in the viewer\'s metres', rooms }, null, 1)}\n`);
