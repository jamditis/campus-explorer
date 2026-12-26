// New paint on published tiles: a plan change that only moves markings (a crossing, a stall line) needs no Blender
// export. Draw the area's paint sheets twice with blender/scripted/paint.py, from the plans the tiles came from and
// from the changed plans, and this puts each sheet that differs into the tiles that carry it. Geometry is copied as
// bytes. It stops, before it writes anything, when a tile's image is not the old sheet, when the two sheets differ in
// size (the surface changed, not only its paint) or when a changed sheet is in no tile: then export the area.
//   python3 blender/scripted/paint.py OLD --areas A,B   (in a checkout of the plans as they were)
//   python3 blender/scripted/paint.py NEW --areas A,B
//   node repaint.mjs MODELS_DIR OLD/authored NEW/authored
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { buildGlb, imagesOf, parseGlb, rewriteGlb } from './tex.mjs';

const [dir, was, now] = process.argv.slice(2);
if (!now) { console.error('usage: node repaint.mjs MODELS_DIR OLD_SHEETS NEW_SHEETS'); process.exit(2); }
const stop = why => { console.error(`repaint: ${why}`); process.exit(1); };
const NEAR = 3; // mean difference per channel (of 255) that the web compression alone can make
const pixels = async image => (await sharp(image).removeAlpha().raw().toBuffer({ resolveWithObject: true }));

const sheets = new Map(), old = new Set(readdirSync(was));
for (const f of readdirSync(now).filter(f => f.endsWith('.png')).sort()) {
  if (!old.has(f)) stop(`${f} is a new sheet: its surface had no paint, so its mesh has no place for it`);
  const [a, b] = [was, now].map(d => readFileSync(join(d, f)));
  if (!a.equals(b)) sheets.set(f.replace(/\.png$/, ''), { a, b, tiles: 0 });
}
const out = [];
for (const file of readdirSync(dir).filter(f => f.endsWith('.glb')).sort()) {
  let { json, bin } = parseGlb(readFileSync(join(dir, file)));
  const actions = new Map();
  for (const im of imagesOf(json, bin)) {
    const name = json.images[im.index].name, s = sheets.get(name);
    if (!s) continue;
    if (!im.bytes) stop(`${file}: ${name} is not inside the tile`);
    const [t, a, b] = await Promise.all([pixels(im.bytes), pixels(s.a), pixels(s.b)]);
    for (const k of ['width', 'height']) if (t.info[k] !== a.info[k] || a.info[k] !== b.info[k]) stop(`${file}: ${name} has another size`);
    const off = t.data.reduce((sum, v, i) => sum + Math.abs(v - a.data[i]), 0) / t.data.length;
    if (off > NEAR) stop(`${file}: its ${name} is not the old sheet (${off.toFixed(1)} of 255 apart)`);
    actions.set(im.index, { bytes: await sharp(s.b).toFormat('webp').toBuffer() });
    s.tiles++;
    console.log(`repaint: ${file}: ${name} (the old sheet to within ${off.toFixed(2)} of 255)`);
  }
  if (!actions.size) continue;
  // out with the old image's bytes, then in with the new ones
  ({ json, bin } = rewriteGlb(json, bin, new Map([...actions].map(([i]) => [i, { uri: 'gone' }]))));
  ({ json, bin } = rewriteGlb(json, bin, actions));
  out.push([join(dir, file), buildGlb(json, bin)]);
}
for (const [name, s] of sheets) if (!s.tiles) stop(`${name} changed but no tile in ${dir} carries it`);
for (const [path, bytes] of out) writeFileSync(path, bytes);
console.log(`repaint: ${sheets.size} sheets, ${out.length} tiles`);
