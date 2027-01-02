// Words as flat letters: in the site build (site.sh), each raised letter of a sign in the campus tiles and in Bloomfield becomes two triangles that
// show its shape from one sheet, a picture of distances to the letters' edges (glyphs.mjs). The distance stands in the alpha of the picture, and a cut at a
// half shows the letter, so a page that knows nothing of it draws the words too. A letter lies just before its board. Colours
// are on the points, so the words of a tile are one mesh, and one more for those that shine at night (viewer/lamp-math.js). Letters
// that stand free or far before their board, and those that a building's own module marks (raised.mjs), stay raised. The levels for the distance are made before, from the raised letters.
//   node flat_words.mjs sheet SITE SCRIPTED   (blender/scripted, for the marks) writes the sheet of both places to SITE/models/main/words.webp, and words.json for the two calls below
//   node flat_words.mjs town|campus SITE SCRIPTED
//   node flat_words.mjs done SITE        after share_tex.mjs: both places find the sheet, and the two files of `sheet` go
import { Logger } from '@gltf-transform/core';
import { compactPrimitive, prune } from '@gltf-transform/functions';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import sharp from 'sharp';
import { litSurface } from '../../viewer/lamp-math.js';
import { fit, look } from './boards.mjs';
import { CAP, distances, finder, front, isBar, packed, shapesOf, shows, SPREAD } from './glyphs.mjs';
import { contentName, parseGlb, buildGlb, rewriteGlb } from './tex.mjs';
import { raisedWords } from './raised.mjs';
import { hasWords, io, save, triangles } from './tile_words.mjs';

const [what, site, scripted] = process.argv.slice(2); if (!['sheet', 'town', 'campus', 'done'].includes(what) || !site || (what !== 'done' && !scripted)) { console.error('usage: node flat_words.mjs sheet|town|campus SITE SCRIPTED, or done SITE'); process.exit(2); }
const MAIN = join(site, 'models/main'), TOWN = join(site, 'models/bloomfield'), SHEET = join(MAIN, 'words.webp'), TABLE = join(MAIN, 'words.json');
const SOLID = 16; // pixels: the side of the full cell that plain bars show
const BEFORE = 0.012; // metres: how far before its board a letter lies
const STANDS = 0.1; // metres: a letter that stands further before its board keeps its shape, flat it would be seen in another place
const keep = scripted ? raisedWords(pathToFileURL(`${scripted}/`)) : null;
const files = dir => readdirSync(dir).filter(f => (dir === TOWN ? /^bloomfield_(near_)?-?\d+_-?\d+\.glb$/ : /(^|_)t_-?\d+_-?\d+\.glb$/).test(f) && !f.startsWith('leaves_')).sort().map(f => join(dir, f));

/** The letters of a file that lie on a board, as their fronts: [{ mat, n, tris, depth, s0, s1, z0, z1, front }, ...]. Each lies before what is right behind it, which can be a panel on the board. */
function lettersOf(tris) {
  const out = [];
  for (const r of fit(tris, () => false).all) if (r.on > 0.5 && !keep.has(r.mat)) for (const { tris: own } of r.word) {
    const l = front(own, r.n); if (!l) continue;
    const behind = l.front.map(t => look(r.view, (t[0][0] + t[1][0] + t[2][0]) / 3, (t[0][1] + t[1][1] + t[2][1]) / 3, l.d).d).filter(d => d !== null), near = Math.max(...behind, r.near);
    if (l.d - near < STANDS) out.push({ mat: r.mat, n: r.n, tris: own, ...l, depth: Math.min(l.d, near + BEFORE) });
  }
  return out;
}
async function read(path) { const doc = await io.read(path); if (!hasWords(doc)) return null; const { tris } = triangles(doc); return { doc, tris, letters: lettersOf(tris) }; }

if (what === 'sheet') {
  const all = []; for (const path of [...files(MAIN), ...files(TOWN)]) all.push(...(await read(path))?.letters ?? []);
  const words = all.filter(l => !isBar(l)), drawn = shapesOf(words).map(s => { const w = Math.max(2, Math.round(CAP * (s.s1 - s.s0) / (s.z1 - s.z0))); return { s, w, d: distances(s, w, CAP) }; }), good = drawn.filter(o => shows(o.s, o.d, o.w, CAP));
  const { wide, high, cells } = packed([[SOLID, SOLID], ...good.map(o => [o.w + 2 * SPREAD, CAP + 2 * SPREAD])]), pixels = Buffer.alloc(wide * high * 4, 255);
  for (let i = 3; i < pixels.length; i += 4) pixels[i] = 0;
  cells.forEach(([x, y, w, h], i) => { for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) pixels[4 * ((y + b) * wide + x + a) + 3] = i ? good[i - 1].d[b * w + a] : 255; });
  await sharp(pixels, { raw: { width: wide, height: high, channels: 4 } }).webp({ lossless: true, exact: true, effort: 6 }).toFile(SHEET);
  const near = v => +v.toFixed(5);
  writeFileSync(TABLE, JSON.stringify({ wide, high, cells, shapes: good.map(({ s }) => ({ s0: 0, s1: near(s.s1 - s.s0), z0: 0, z1: near(s.z1 - s.z0), front: s.front.map(t => t.map(p => [near(p[0] - s.s0), near(p[1] - s.z0)])) })) }));
  console.log(`flat words: ${all.length} letters of ${good.length} shapes on a sheet of ${wide} x ${high} pixels, ${(readFileSync(SHEET).length / 1e3).toFixed(0)} kB; ${drawn.length - good.length} shapes too fine for it`);
} else if (what === 'done') {
  const file = join(MAIN, 'tex', contentName(readFileSync(SHEET), 'image/webp')); if (!existsSync(file)) { console.error(`flat words: ${file} is not there`); process.exit(1); }
  rmSync(SHEET); rmSync(TABLE);
} else {
  const { wide, high, cells, shapes } = JSON.parse(readFileSync(TABLE, 'utf8')), picture = readFileSync(SHEET), find = finder(shapes); const changed = new Set(); let letters = 0, was = 0, left = 0, draws = 0;
  for (const path of files(what === 'town' ? TOWN : MAIN)) {
    const got = await read(path); if (!got) continue;
    const { doc, tris } = got; doc.setLogger(new Logger(Logger.Verbosity.WARN));
    const of = new Map(tris.map(o => [o.t, o])), groups = new Map(), gone = new Map();
    for (const l of got.letters) {
      const bar = isBar(l), i = bar ? 0 : find(l) + 1; if (!bar && !i) { left++; continue; }
      const lit = litSurface(l.mat) > 0, key = lit ? `${l.mat}_sign_words` : 'sign_words', g = groups.get(key) ?? { P: [], N: [], C: [], T: [], I: [], base: lit ? of.get(l.tris[0]).prim.getMaterial().getBaseColorFactor() : [1, 1, 1, 1] }; groups.set(key, g); // what shines at night shines in its material's colour
      const [x, y, w, h] = bar ? [cells[0][0] + SOLID / 2, cells[0][1] + SOLID / 2, 0, 0] : cells[i], a = bar ? 0 : (l.s1 - l.s0) / (w - 2 * SPREAD) * SPREAD, b = bar ? 0 : (l.z1 - l.z0) / CAP * SPREAD, at = g.P.length / 3, o = of.get(l.tris[0]), color = colorOf(o, g.base);
      for (const [s, z, u, v] of [[l.s0 - a, l.z0 - b, x, y + h], [l.s1 + a, l.z0 - b, x + w, y + h], [l.s1 + a, l.z1 + b, x + w, y], [l.s0 - a, l.z1 + b, x, y]]) {
        g.P.push(s * l.n[2] + l.depth * l.n[0], z, l.depth * l.n[2] - s * l.n[0]); g.N.push(...l.n.map(k => Math.round(k * 127)), 0); g.C.push(...color); g.T.push(Math.round(u / wide * 65535), Math.round(v / high * 65535));
      }
      g.I.push(at, at + 1, at + 2, at, at + 2, at + 3); letters++; was += l.tris.length;
      for (const t of l.tris) { const { prim, i: k } = of.get(t); if (!gone.has(prim)) gone.set(prim, new Set()); gone.get(prim).add(k); }
    }
    if (!groups.size) continue;
    for (const [prim, out] of gone) {
      const ix = prim.getIndices().getArray().filter((_, k) => !out.has(k - k % 3));
      if (ix.length) { prim.setIndices(prim.getIndices().clone().setArray(ix)); compactPrimitive(prim); } else { const mesh = prim.listParents().find(p => p.propertyType === 'Mesh'); prim.dispose(); draws--; if (!mesh.listPrimitives().length) { for (const n of mesh.listParents()) if (n.propertyType === 'Node') n.dispose(); mesh.dispose(); } }
    }
    const buffer = doc.getRoot().listBuffers()[0], vec = (type, array, normalized = false) => doc.createAccessor().setType(type).setArray(array).setNormalized(normalized).setBuffer(buffer);
    const sheet = doc.createTexture('sign_words').setImage(picture).setMimeType('image/webp'); doc.createExtension((await import('@gltf-transform/extensions')).EXTTextureWebP).setRequired(true);
    for (const [name, g] of groups) {
      const material = doc.createMaterial(name).setBaseColorTexture(sheet).setBaseColorFactor(g.base).setAlphaMode('MASK').setAlphaCutoff(0.5).setRoughnessFactor(0.8).setMetallicFactor(0).setExtras({ cat: '', cutout: true });
      material.getBaseColorTextureInfo().setWrapS(33071).setWrapT(33071).setMinFilter(9987).setMagFilter(9729);
      const prim = doc.createPrimitive().setMaterial(material).setAttribute('POSITION', vec('VEC3', new Float32Array(g.P))).setAttribute('COLOR_0', vec('VEC4', new Uint16Array(g.C), true)).setAttribute('TEXCOORD_0', vec('VEC2', new Uint16Array(g.T), true))
        .setAttribute('NORMAL', vec('VEC3', new Int8Array(g.N.filter((_, k) => k % 4 < 3)), true)).setIndices(vec('SCALAR', new Uint16Array(g.I)));
      doc.getRoot().listScenes()[0].addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim))); draws++;
    }
    await doc.transform(prune({ keepAttributes: true, keepExtras: true, keepLeaves: true, keepSolidTextures: true }));
    await save(doc, path);
    if (what === 'town') { const { json, bin } = parseGlb(readFileSync(path)), r = rewriteGlb(json, bin, new Map([[json.images.length - 1, { uri: `../main/tex/${contentName(picture, 'image/webp')}` }]])); writeFileSync(path, buildGlb(r.json, r.bin)); changed.add(basename(path)); }
  }
  if (changed.size) { // the town's list names each file's size and hash
    const list = join(site, 'viewer/bloomfield.json'), town = JSON.parse(readFileSync(list, 'utf8'));
    for (const f of [town.far, ...town.squares.flatMap(s => [s, s.near])]) if (changed.has(f?.file)) { const u8 = readFileSync(join(TOWN, f.file)); Object.assign(f, { bytes: u8.length, sha256: createHash('sha256').update(u8).digest('hex') }); }
    writeFileSync(list, JSON.stringify(town));
  }
  console.log(`flat words: ${what}: ${letters} letters, ${was} -> ${2 * letters} triangles, ${draws >= 0 ? '+' : ''}${draws} meshes${left ? `, ${left} letters not on the sheet` : ''}`);
}

/** The linear colour of a triangle: its material's, times that on its first point, in shares of `base`. Four numbers up to 65535. */
function colorOf({ prim, i }, base) {
  const c = prim.getMaterial().getBaseColorFactor(), own = prim.getAttribute('COLOR_0')?.getElement(prim.getIndices().getArray()[i], [1, 1, 1, 1]) ?? [1, 1, 1];
  return [0, 1, 2].map(k => Math.round(Math.min(1, c[k] * own[k] / (base[k] || 1)) * 65535)).concat(65535);
}
