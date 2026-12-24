// Fails when the built site has a tile that a phone never loads (viewer/schedule.js unreachableOnLite), or one that it
// would hold everywhere because its list of squares is wrong (reachesTooFar). The lite profile keeps only the nearest
// tiles, so ground past the campus's own tiles can drop out while computers still show it (#640), and one tile that counts
// as near all over campus keeps the building beside the visitor coarse.
//   node tools/ci/phone_tiles.mjs [site folder, default _site]
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { reachesTooFar, unreachableOnLite } from '../../viewer/schedule.js';

const { tiles } = JSON.parse(readFileSync(join(process.argv[2] ?? '_site', 'models/main/manifest.json'), 'utf8'));
const lost = unreachableOnLite(tiles), wide = reachesTooFar(tiles);
if (wide.length) {
  console.error(`phone tiles: these list squares far from their own, so a phone holds them everywhere:\n  ${wide.join('\n  ')}`);
  process.exit(1);
}
if (lost.length) {
  console.error(`phone tiles: a phone never loads these, although a visitor can stand on them:\n  ${lost.join('\n  ')}`);
  process.exit(1);
}
console.log(`phone tiles: all ${tiles.length} tiles load on phones`);
