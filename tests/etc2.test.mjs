// The ground paint for a phone's graphics chip: the encoder (tools/web-export/etc2.mjs), the file that the site build writes (paint_etc.mjs) and what the viewer makes of it (viewer/blocks.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { gunzipSync, gzipSync } from 'node:zlib';
import { Texture, RGBAFormat, RGB_ETC2_Format } from '../vendor/three.module.js';
import { decode, encode } from '../tools/web-export/etc2.mjs';
import { glb, campus } from './world-rig.mjs';
const { createPictures } = await import('../viewer/pictures.js'), { Blocks, readsBlocks } = await import('../viewer/blocks.js');

const TOOLS = new URL('../tools/web-export/', import.meta.url), skip = !existsSync(new URL('node_modules/sharp', TOOLS)) && 'npm ci in tools/web-export first';
const build = () => import(new URL('paint_etc.mjs', TOOLS));
const GREY = [121, 121, 119], WHITE = [238, 238, 232], YELLOW = [212, 175, 55], GREEN = [37, 95, 50];
/** A sheet with a bent line across it, its edge soft over a pixel. */
const sheet = (ground, line, w = 64, h = 64) => { const a = new Uint8Array(w * h * 4).fill(255); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const k = Math.max(0, Math.min(1, 2.5 - Math.abs(x - y * 0.6 - 12 - 9 * Math.sin(y / 23)))); for (let c = 0; c < 3; c++) a[(y * w + x) * 4 + c] = Math.round(ground[c] + (line[c] - ground[c]) * k); } return a; };
const off = (a, b) => { let sum = 0, most = 0; for (let i = 0; i < a.length; i++) { const d = Math.abs(a[i] - b[i]); sum += d * d; most = Math.max(most, d); } return { rms: Math.sqrt(sum / (a.length * 0.75)), most }; };

test('flat ground keeps its colour: grey within 2 of 255, any other within 4', () => {
  for (const c of [GREY, WHITE, YELLOW, GREEN, [0, 0, 0], [255, 255, 255], [161, 78, 64]]) { const a = sheet(c, c, 8, 8); assert.ok(off(a, decode(encode(a, 8, 8), 8, 8)).most <= 4, `${c}`); }
  const a = sheet(GREY, GREY, 8, 8); assert.ok(off(a, decode(encode(a, 8, 8), 8, 8)).most <= 2);
});

test('a painted line keeps its place and colour, and a file with fewer new words only a little less', () => {
  for (const [ground, line] of [[GREY, WHITE], [GREY, YELLOW], [GREEN, WHITE]]) {
    const a = sheet(ground, line, 256, 256), fine = encode(a, 256, 256), lean = encode(a, 256, 256, { cheap: 1200 }), best = off(a, decode(fine, 256, 256)), less = off(a, decode(lean, 256, 256)), size = b => gzipSync(b, { level: 9 }).length;
    assert.ok(best.rms < 3, `${line} on ${ground}: ${best.rms}`); assert.ok(less.rms < 4, `${line} on ${ground}: ${less.rms}`); assert.ok(size(lean) < size(fine), `${size(lean)} of ${size(fine)} bytes`);
  }
});

test('a faint line stays the colour it is: no block of it goes to another one', () => {
  const a = sheet([120, 112, 100], [92, 112, 134], 256, 256), b = decode(encode(a, 256, 256, { cheap: 1000 }), 256, 256);
  for (let y = 0; y < 256; y += 4) for (let x = 0; x < 256; x += 4) for (let c = 0; c < 3; c++) { let sum = 0; for (let i = 0; i < 16; i++) { const o = ((y + (i >> 2)) * 256 + x + (i & 3)) * 4 + c; sum += b[o] - a[o]; } assert.ok(Math.abs(sum) / 16 < 10, `${x} ${y} ${c}: ${sum / 16}`); }
});

test('the noise of webp beside a line goes, and a half-size copy has the mean of the light', { skip }, async () => {
  const { clean, smaller } = await build();
  const grey = 0xff777979, px = new Uint32Array(4096).fill(grey); px[5] = 0xff757b7a; px[9] = 0xffe8eeee; const out = clean(px); assert.equal(out[5], grey); assert.equal(out[9], 0xffe8eeee);
  const { data, w, h } = smaller({ data: Uint8Array.of(0, 0, 0, 255, 255, 255, 255, 255, 255, 255, 255, 255), w: 3, h: 1 }); assert.deepEqual([w, h], [1, 1]); assert.equal(data[0], 213);
});

test('the file of a sheet holds all its sizes, at most 1024 pixels long', { skip }, async () => {
  const { etcFile } = await build(), sharp = createRequire(TOOLS)('sharp'), webp = await sharp(sheet(GREY, WHITE, 1500, 90), { raw: { width: 1500, height: 90, channels: 4 } }).webp({ lossless: true }).toBuffer();
  const at = gunzipSync(await etcFile(webp, 1200)), b = new Blocks(at.buffer.slice(at.byteOffset, at.byteOffset + at.length)); assert.deepEqual([b.width, b.height], [1024, 61]); assert.equal(at.length, b.bytes + 8);
  assert.deepEqual(b.levels.slice(0, 2).map(l => [l.width, l.height, l.data.length]), [[1024, 61, 32768], [512, 30, 8192]]); assert.deepEqual([b.levels.length, b.levels.at(-1).data.length], [11, 8]);
});

/** A file of a grey sheet, w x h. */
globalThis.createImageBitmap ??= async () => ({ width: 64, height: 32, close() {} }); // as in a browser: the loader of three.js takes <img> without it
const blocks = (w, h) => { const out = [new Uint8Array(Uint32Array.of(w, h).buffer)]; for (let a = w, b = h; ; a = Math.max(1, a >> 1), b = Math.max(1, b >> 1)) { out.push(new Uint8Array(Math.ceil(a / 4) * Math.ceil(b / 4) * 8)); if (a === 1 && b === 1) break; } return gzipSync(Buffer.concat(out)); };

test('a sheet of blocks goes from the page once the chip has it, and comes back as blocks after a lost context', async () => {
  const asked = [], was = globalThis.fetch; globalThis.fetch = async url => { asked.push(url); return new Response(blocks(64, 32)); }; globalThis.ImageData ??= class { constructor(data, width, height) { Object.assign(this, { data, width, height }); } };
  try {
    const p = createPictures(), url = './models/main/tex/a.webp', l = p.loader({ isImageBitmapLoader: true, load() { assert.fail('the webp is not asked for'); } }, { owner: 'a', max: 1024 }); p.packs(new Map([['./models/main/tex/a.webp', './models/main/tex/a.etc']]));
    const im = await new Promise((ok, no) => l.load('./models/main/levels/../tex/a.webp', ok, null, no)), t = new Texture(im); t.needsUpdate = true; await p.lend(new Map([[t, { url }]]), 1024);
    assert.deepEqual([t.isCompressedTexture, t.format, t.mipmaps.length, t.generateMipmaps], [true, RGB_ETC2_Format, 7, false]); assert.equal(im.bytes, (16 * 8 + 8 * 4 + 4 * 2 + 2 + 1 + 1 + 1) * 8);
    t.onUpdate(t); assert.equal(im.levels.length, 0); assert.deepEqual([t.isCompressedTexture, t.format, t.mipmaps.length, t.image.width], [false, RGBAFormat, 0, 1], 'what a lost context shows is one grey pixel'); assert.equal(p.stats.sent, 1);
    await p.restore(); assert.deepEqual([t.isCompressedTexture, t.image.width, t.mipmaps.length], [true, 64, 7]); assert.deepEqual(asked, ['./models/main/tex/a.etc', './models/main/tex/a.etc']);
  } finally { globalThis.fetch = was; }
});

test('a tile whose sheet does not arrive has failed, and is asked for again as any other', async () => {
  const tile = glb({ parts: [{ name: 'Lot', at: [0, 0, 0], size: [160, 1, 160] }], materials: [{ name: 'SW_asphalt_painted_a', pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }], images: ['tex/a.webp'] });
  await assert.rejects(campus({ files: { 't_0_0.glb': tile }, tiles: [{ file: 't_0_0.glb', center: [0, 0], tex: ['tex/a.webp'] }], profile: 'lite', etc: { 'tex/a.webp': ['tex/b.etc', 100] }, blocks: true }), /a picture did not arrive/);
});

test('a phone that reads blocks asks for those and never for the webp; one that does not, and a computer, for the webp and never for the blocks', async () => {
  const files = { 't_0_0.glb': glb({ parts: [{ name: 'Lot', at: [0, 0, 0], size: [160, 1, 160] }], materials: [{ name: 'SW_asphalt_painted_a', pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }], images: ['tex/a.webp'] }), 'tex/b.etc': blocks(64, 32), 'tex/a.webp': new Uint8Array(8) };
  for (const [profile, reads, want] of [['lite', true, 'tex/b.etc'], ['lite', false, 'tex/a.webp'], ['full', true, 'tex/a.webp']]) {
    const c = await campus({ files, tiles: [{ file: 't_0_0.glb', center: [0, 0], tex: ['tex/a.webp'] }], profile, etc: { 'tex/a.webp': ['tex/b.etc', 100] }, blocks: reads });
    try { assert.deepEqual(c.asked.filter(f => f.includes('tex/')), [want], `${profile}, ${reads}`); } finally { c.close(); }
  }
  assert.equal(readsBlocks({ extensions: { has: () => false } }), false);
});
