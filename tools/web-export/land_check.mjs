// Stops the site build when the viewer would not find the far land (viewer/horizon.js) in a version of context.glb: without it the
// plain and New York hang in the air over Bloomfield. The light version is made in the build, so no test of the repository sees it.
// node land_check.mjs FILE.glb...
import { readFileSync } from 'node:fs';
import { landIn } from '../../viewer/horizon-math.js';

const files = process.argv.slice(2); if (!files.length) throw new Error('usage: node land_check.mjs FILE.glb...');
for (const f of files) {
  const b = readFileSync(f), names = landIn(JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))));
  if (!names.length) throw new Error(`${f}: the viewer finds no far land in it (LAND_NAME, viewer/horizon-math.js)`);
  console.log(`${f}: far land in ${names.length} meshes`);
}
