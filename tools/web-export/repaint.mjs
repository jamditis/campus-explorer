// New paint on published tiles: a plan change that only moves markings (a crossing, a stall line) needs no Blender
// export. Draw the area's paint sheets twice with blender/scripted/paint.py, from the plans the tiles came from and
// from the changed plans, and this puts each sheet that differs into the tiles that carry it. Geometry is copied as
// bytes. It stops, before it writes anything, when a tile's image is not the old sheet, when the two sheets differ in
// size (the surface changed, not only its paint), when a surface got its first paint or lost its last, or when a
// changed sheet is in no tile: then export the area.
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
const pixels = async image => (await sharp(image).removeAlpha().raw().toBuffer({ resolveWithObject: true }));
const webp = image => sharp(image).toFormat('webp').toBuffer();
// Two images are one sheet when no BLOCK (pixels, square) of them differs by more than NEAR in the mean of its channels
// (of 255). Over the whole sheet one thin line would go under in the bare asphalt. Measured on 32 sheets of the
// committed tiles against their own sheet, compressed anew: 8.8 at most; one thin stall line more or less: 18
const BLOCK = 16, NEAR = 12;
function apart(a, b) {
  const { width, height, channels } = a.info, row = width * channels;
  let most = 0;
  for (let y = 0; y < height; y += BLOCK) for (let x = 0; x < width; x += BLOCK) {
    let sum = 0;
    for (let j = y; j < Math.min(y + BLOCK, height); j++) for (let i = j * row + x * channels; i < j * row + Math.min(x + BLOCK, width) * channels; i++) sum += Math.abs(a.data[i] - b.data[i]);
    most = Math.max(most, sum / (BLOCK * BLOCK * channels));
  }
  return most;
}

const sheets = new Map(), [old, fresh] = [was, now].map(d => new Set(readdirSync(d).filter(f => f.endsWith('.png')).sort()));
for (const f of old) if (!fresh.has(f)) stop(`${f} is no longer drawn: its surface lost its paint, or ${now} lacks its area`);
for (const f of fresh) {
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
    const [t, a, b] = await Promise.all([pixels(im.bytes), pixels(await webp(s.a)), pixels(s.b)]);
    for (const k of ['width', 'height']) if (t.info[k] !== a.info[k] || a.info[k] !== b.info[k]) stop(`${file}: ${name} has another size`);
    const off = apart(t, a);
    if (off > NEAR) stop(`${file}: its ${name} is not the old sheet (a part of it is ${off.toFixed(1)} of 255 apart)`);
    actions.set(im.index, { bytes: await webp(s.b) });
    s.tiles++;
    console.log(`repaint: ${file}: ${name} (the old sheet to within ${off.toFixed(1)} of 255)`);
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
