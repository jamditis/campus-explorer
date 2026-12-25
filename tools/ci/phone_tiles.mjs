// Fails when the built site has a tile that a phone never loads (viewer/near-math.js unreachableOnLite): what stands on its
// square comes to more than a small phone may hold, so computers still show it and a phone does not (#640). Or one that a phone
// would hold everywhere because its list of squares is wrong (viewer/schedule.js reachesTooFar): a tile that counts as near
// all over campus keeps the building beside the visitor coarse.
//   node tools/ci/phone_tiles.mjs [site folder, default _site]
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { reachesTooFar } from '../../viewer/schedule.js';
import { unreachableOnLite } from '../../viewer/near-math.js';

const { tiles, tex } = JSON.parse(readFileSync(join(process.argv[2] ?? '_site', 'models/main/manifest.json'), 'utf8'));
const lost = unreachableOnLite(tiles, tex), wide = reachesTooFar(tiles);
if (wide.length) {
  console.error(`phone tiles: these list squares far from their own, so a phone holds them everywhere:\n  ${wide.join('\n  ')}`);
  process.exit(1);
}
if (lost.length) {
  console.error(`phone tiles: a phone never loads these, although a visitor can stand on them:\n  ${lost.join('\n  ')}`);
  process.exit(1);
}
console.log(`phone tiles: all ${tiles.length} tiles load on phones`);
