// The camera of every picture of the model shots, for finish.py: node cams.mjs PLAN OUT (world metres; a quarter of a picture before and after too, for the shutter)
import { readFileSync, writeFileSync } from 'node:fs';
import { cameraOf, pictures, platesOf } from './state.mjs';
const [plan, out] = process.argv.slice(2), o = {};
for (const s of JSON.parse(readFileSync(plan, 'utf8')).shots.filter(s => s.kind === 'model')) {
  const c = d => pictures(s).map(p => { const { pos, look, fov } = cameraOf(s, Math.max(0, (p + d) * 4 / 3 - s.first)); return { p, pos, look, fov }; });
  o[s.name] = s.plates ? { shutter: [-.25, -.08, .08, .25].map(c), plates: platesOf(s) } : { shutter: [c(0)] };
}
writeFileSync(out, JSON.stringify(o));
