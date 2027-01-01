// The ground paint in the format that a phone's graphics chip reads as it is (etc2.mjs): an eighth of the memory, no picture to decode. Every picture that a *_painted_* material
// wears, in the tiles and in the detail levels, becomes a file of its own, tex/<hash>.webp, and a second one, tex/<hash>.etc, each named by what is in it. etc.json says which
// belong together: webp -> [etc, its bytes] (manifest.py reads it into the manifest). The viewer takes one of the two (viewer/blocks.js), so a device downloads each sheet once.
//   node paint_etc.mjs DIR CACHE      (DIR: models/main of the site build, after share_tex.mjs; CACHE keeps each .etc under a hash of its picture and of the tools)
// A .etc file is gzip over: width and height (two little-endian uint32), then the blocks of each size, the largest first, each half of the one before, down to 1 x 1.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { dirname, join } from 'node:path';
import { Worker, isMainThread, parentPort } from 'node:worker_threads';
import { gzipSync } from 'node:zlib';
import sharp from 'sharp';
import { LITE_TEX } from '../../viewer/fit.js';
import { encode } from './etc2.mjs';
import { buildGlb, contentName, imagesOf, parseGlb, rewriteGlb, texUri } from './tex.mjs';

const NEAR = 6; // lossy webp leaves noise round the lines: a pixel within NEAR of one of the colours that fill the sheet takes that colour, so that flat ground is one block again and again
const CHEAP = { tile: 1000, level: 5000 }; // etc2.mjs encode: a level is seen from afar

/** `px` (RGBA, a Uint32Array) with that noise gone. */
export function clean(px) {
  const counts = new Map(); for (const v of px) counts.set(v, (counts.get(v) ?? 0) + 1);
  const gap = (a, b) => Math.max(Math.abs((a & 255) - (b & 255)), Math.abs((a >> 8 & 255) - (b >> 8 & 255)), Math.abs((a >> 16 & 255) - (b >> 16 & 255))), mains = [], to = new Map();
  for (const [v, n] of [...counts].sort((a, b) => b[1] - a[1])) { if (n < Math.max(Math.min(60, px.length / 50), px.length * 2e-5)) break; if (mains.every(m => gap(m, v) > NEAR * 2)) mains.push(v); }
  for (const v of counts.keys()) to.set(v, mains.find(m => gap(m, v) <= NEAR) ?? v);
  return px.map(v => to.get(v));
}
const LINEAR = Float32Array.from({ length: 256 }, (_, i) => (i <= 10 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4)), coded = v => Math.round((v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055) * 255);
/** Half of a picture, as the chip makes it: the mean of the light. */
export function smaller({ data, w, h }) {
  const W = Math.max(1, w >> 1), H = Math.max(1, h >> 1), out = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const x0 = Math.floor(x * w / W), x1 = Math.ceil((x + 1) * w / W), y0 = Math.floor(y * h / H), y1 = Math.ceil((y + 1) * h / H), sum = [0, 0, 0]; let n = 0;
    for (let v = y0; v < y1; v++) for (let u = x0; u < x1; u++) { const o = (v * w + u) * 4; n++; for (let c = 0; c < 3; c++) sum[c] += LINEAR[data[o + c]]; }
    for (let c = 0; c < 3; c++) out[(y * W + x) * 4 + c] = coded(sum[c] / n); out[(y * W + x) * 4 + 3] = 255;
  }
  return { data: out, w: W, h: H };
}
/** The same picture with its sides filled up to multiples of 4. */
function padded({ data, w, h }) {
  const W = w + 3 & ~3, H = h + 3 & ~3; if (W === w && H === h) return { data, w, h };
  const src = new Uint32Array(data.buffer, data.byteOffset, w * h), out = new Uint32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) out[y * W + x] = src[Math.min(y, h - 1) * w + Math.min(x, w - 1)];
  return { data: new Uint8Array(out.buffer), w: W, h: H };
}
/** The .etc file of a picture `bytes`, at most LITE_TEX on its longest side. */
export async function etcFile(bytes, cheap) {
  const raw = async im => { const { data, info } = await im.ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(clean(new Uint32Array(data.buffer.slice(data.byteOffset, data.byteOffset + data.length))).buffer), w: info.width, h: info.height }; };
  let p = await raw(sharp(bytes).removeAlpha()); const k = LITE_TEX / Math.max(p.w, p.h);
  if (k < 1) p = await raw(sharp(p.data, { raw: { width: p.w, height: p.h, channels: 4 } }).resize(Math.round(p.w * k), Math.round(p.h * k), { fit: 'fill' }));
  const out = [new Uint8Array(Uint32Array.of(p.w, p.h).buffer)];
  for (;;) { const q = padded(p); out.push(encode(q.data, q.w, q.h, { cheap })); if (p.w === 1 && p.h === 1) break; p = smaller(p); }
  return gzipSync(Buffer.concat(out), { level: 9 });
}

async function main([dir, cache]) {
  if (!cache) { console.error('usage: node paint_etc.mjs DIR CACHE'); process.exit(64); }
  const t0 = performance.now(), tex = join(dir, 'tex'), here = import.meta.dirname, put = (path, bytes) => { writeFileSync(`${path}.part`, bytes); renameSync(`${path}.part`, path); };
  const tools = createHash('sha256'); for (const f of ['paint_etc.mjs', 'etc2.mjs', 'package-lock.json', '../../viewer/fit.js']) tools.update(readFileSync(join(here, f))); const mark = tools.digest('hex').slice(0, 12);
  mkdirSync(tex, { recursive: true }); mkdirSync(cache, { recursive: true });
  const sheets = new Map(); let moved = 0; // name of the picture -> { bytes, kind }
  for (const file of readdirSync(dir, { recursive: true }).filter(f => f.endsWith('.glb')).sort()) {
    const { json, bin } = parseGlb(readFileSync(join(dir, file))), images = imagesOf(json, bin), worn = new Set(), actions = new Map();
    for (const m of json.materials ?? []) { const t = /_painted_/.test(m.name ?? '') && m.pbrMetallicRoughness?.baseColorTexture; if (t) { const { source, extensions } = json.textures[t.index]; worn.add(extensions?.EXT_texture_webp?.source ?? source); } }
    for (const i of worn) {
      const { bytes: inside, uri, mimeType } = images[i], bytes = inside ?? readFileSync(join(dir, dirname(file), uri)), name = contentName(bytes, mimeType), kind = file.startsWith('levels/') ? 'level' : 'tile';
      if (sheets.get(name)?.kind !== 'tile') sheets.set(name, { bytes: Buffer.from(bytes), kind });
      if (inside) { actions.set(i, { uri: texUri(file, name) }); if (!existsSync(join(tex, name))) put(join(tex, name), bytes); }
    }
    if (actions.size) { const r = rewriteGlb(json, bin, actions); put(join(dir, file), buildGlb(r.json, r.bin)); moved += actions.size; }
  }
  const jobs = [...sheets].map(([name, { bytes, kind }]) => ({ name, bytes, cheap: CHEAP[kind], at: join(cache, `etc-${mark}-${kind}-${name.split('.')[0]}`) })), todo = jobs.filter(j => !existsSync(j.at));
  const queue = [...todo]; await Promise.all(Array.from({ length: Math.min(queue.length, availableParallelism()) }, () => new Promise((done, fail) => {
    const w = new Worker(new URL(import.meta.url)); let job; const next = () => { job = queue.shift(); if (job) w.postMessage({ bytes: job.bytes, cheap: job.cheap }); else w.terminate().then(done); };
    w.on('message', out => { put(job.at, out); next(); }); w.on('error', fail); next();
  })));
  const keep = new Set(jobs.map(j => j.at)); for (const f of readdirSync(cache)) if (f.startsWith('etc-') && !keep.has(join(cache, f))) rmSync(join(cache, f));
  const list = {}; let webp = 0, etc = 0; for (const { name, bytes, at } of jobs.sort((a, b) => (a.name < b.name ? -1 : 1))) { const out = readFileSync(at), file = `${createHash('sha256').update(out).digest('hex').slice(0, 20)}.etc`; put(join(tex, file), out); list[`tex/${name}`] = [`tex/${file}`, out.length]; webp += bytes.length; etc += out.length; }
  writeFileSync(join(dir, 'etc.json'), JSON.stringify(list));
  console.log(`paint etc: ${jobs.length} sheets (${todo.length} new, ${moved} moved out of their files), webp ${(webp / 1e6).toFixed(2)} MB, etc ${(etc / 1e6).toFixed(2)} MB, ${((performance.now() - t0) / 1000).toFixed(0)} s`);
}
if (!isMainThread) { sharp.concurrency(1); parentPort.on('message', async ({ bytes, cheap }) => parentPort.postMessage(await etcFile(Buffer.from(bytes), cheap))); } else if (process.argv[1] === import.meta.filename) await main(process.argv.slice(2));
