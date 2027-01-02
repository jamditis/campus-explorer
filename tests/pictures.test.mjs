// The pictures of the tiles: decoded once while a tile uses the file, let go once the GPU has them, and back after a lost context.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { Texture, SRGBColorSpace } from '../vendor/three.module.js';
import { glb } from './world-rig.mjs';

let bitmaps = 0, open = 0;
globalThis.ImageBitmap = class { constructor(w, h) { this.width = w; this.height = h; bitmaps++; open++; } close() { if (this.width) open--; this.width = this.height = 0; } };
globalThis.HTMLImageElement ??= class {};
globalThis.ImageData ??= class { constructor(data, width, height) { Object.assign(this, { data, width, height }); } };
globalThis.createImageBitmap = async (im, o = {}) => new ImageBitmap(o.resizeWidth ?? im.width ?? 2048, o.resizeHeight ?? im.height ?? 1024);
const { createPictures, pictureAt } = await import('../viewer/pictures.js');

const inner = { isImageBitmapLoader: true, asked: [], load(url, ok, _, fail) { this.asked.push(url); setTimeout(() => (url.includes('gone') ? fail(new Error('404')) : ok(new ImageBitmap(2048, 1024)))); } };
/** How a file of its own is read: as `inner`, which the viewer asks for the pictures inside a tile alone. */
const decode = o => load(inner, o.url);
const load = (l, url) => new Promise((r, j) => l.load(url, r, undefined, j));
/** What three.js does when it draws with a texture for the first time, and after a change. */
const draw = t => { const p = drawn.get(t); if (t.version > 0 && p !== t.version) { assert.ok(t.image.width > 0, 'a closed picture cannot go to the GPU'); drawn.set(t, t.version); sizes.set(t, t.image.width); t.onUpdate?.(t); } };
let drawn = new WeakMap(); const sizes = new WeakMap();
const texture = (image, colorSpace = SRGBColorSpace) => Object.assign(new Texture(image), { colorSpace, needsUpdate: true });

test('one decode for all tiles that use a file, for as long as one of them does', async () => {
  const p = createPictures({ decode }), a = p.loader(inner, { owner: 'a', max: Infinity }), b = p.loader(inner, { owner: 'b', max: Infinity }), url = './models/main/tex/x.webp'; inner.asked = [];
  const [x, y] = await Promise.all([load(a, url), load(b, './models/main/levels/../tex/x.webp')]); assert.equal(x, y); assert.equal(inner.asked.length, 1);
  p.release('a'); assert.equal(await load(p.loader(inner, { owner: 'c', max: Infinity }), url), x, 'b holds it'); p.release('b'); p.hand('c', 'tile'); p.release('c'); assert.equal(p.stats.files, 1);
  p.release('tile'); assert.equal(p.stats.files, 0); assert.notEqual(await load(a, url), x); assert.equal(inner.asked.length, 2);
  await assert.rejects(load(a, 'tex/gone.webp')); await assert.rejects(load(a, 'tex/gone.webp')); assert.equal(inner.asked.length, 4, 'a file that failed is asked for again');
  await load(a, 'blob:1'); await load(a, 'blob:1'); assert.equal(inner.asked.length, 6, 'a picture inside a tile is its own');
  const old = {}; assert.equal(p.loader(old, { owner: 'a' }), old, 'a browser that makes no ImageBitmap from a file');
});

test('on a phone the held picture is the small one', async () => {
  const p = createPictures({ decode }), im = await load(p.loader(inner, { owner: 'a', max: 512 }), 'tex/y.webp'); assert.deepEqual([im.width, im.height], [512, 256]);
});

test('a picture goes once the GPU has every texture made of it, and none that nobody can bring back goes', async () => {
  const p = createPictures(), im = new ImageBitmap(64, 64), [t, u, v] = [texture(im), texture(im), texture(new ImageBitmap(8, 8))], at = open;
  await p.lend(new Map([[t, { url: 'tex/a.webp' }], [u, { url: 'tex/a.webp' }], [v, null]]), Infinity);
  draw(t); assert.equal(open, at, 'the other needs it still'); assert.equal(t.image, im); draw(u); assert.equal(open, at - 1); assert.equal(t.image.width, 1); assert.equal(u.image.width, 1);
  draw(v); assert.equal(v.image.width, 8); draw(t); assert.equal(sizes.get(t), 64, 'nothing is sent again'); assert.deepEqual(p.stats, { files: 0, here: 0, sent: 2, stowed: 0 });
  t.dispose(); u.dispose(); assert.deepEqual(p.stats, { files: 0, here: 0, sent: 0, stowed: 0 });
  const w = texture(new ImageBitmap(4, 4)); await p.lend(new Map([[w, { url: 'tex/w.webp' }]]), Infinity); w.dispose(); assert.equal(open, at - 1, 'a tile that left before it was drawn');
});

test('a tile that comes when the picture has gone to the GPU gets the texture, or the picture anew for one of its own', async () => {
  const decoded = [], p = createPictures({ decode: async o => { decoded.push(o.url); return new ImageBitmap(2048, 2048); } }), l = owner => p.loader(inner, { owner, max: Infinity });
  const t = texture(await load(l('a'), 'tex/z.webp')); await p.lend(new Map([[t, { url: 'tex/z.webp' }]]), Infinity); draw(t);
  const u = texture(await load(l('b'), 'tex/z.webp')); assert.equal(decoded.length, 1); assert.equal(u.image.width, 1); // world.js drops u for t when the two show it the same way
  await p.lend(new Map([[t, null], [u, { url: 'tex/z.webp' }]]), 1024); assert.deepEqual(decoded, ['tex/z.webp', 'tex/z.webp'], 'once for both tiles, and once for the texture that is its own'); draw(u); assert.equal(sizes.get(u), 1024); assert.equal(p.stats.sent, 2);
});

test('two placings of one image in a tile keep their picture: three.js sends a source once', async () => {
  const p = createPictures(), im = new ImageBitmap(64, 64), t = texture(im), u = t.clone(), v = texture(im), at = open; u.needsUpdate = true;
  await p.lend(new Map([[t, { url: 'tex/a.webp' }], [u, { url: 'tex/a.webp' }]])); draw(t); draw(u); assert.equal(t.image, im);
  await p.lend(new Map([[t, { url: 'tex/a.webp' }], [v, { url: 'tex/a.webp' }]])); draw(v); assert.equal(open, at, 'nor does another tile, with one of them or with the same picture, close it');
});

test('two tiles that wait for one texture bring its picture once', async () => {
  let n = 0; const p = createPictures({ decode: async () => { n++; return new ImageBitmap(32, 32); } }), held = await load(p.loader(inner, { owner: 'a', max: Infinity }), 'tex/q.webp');
  const t = texture(held); await p.lend(new Map([[t, { url: 'tex/q.webp' }]])); draw(t); t.dispose();
  const u = texture(await load(p.loader(inner, { owner: 'b', max: Infinity }), 'tex/q.webp')), at = open; await Promise.all([1, 2].map(() => p.lend(new Map([[u, { url: 'tex/q.webp' }]]))));
  assert.equal(n, 2, 'once at first, once for both that wait'); draw(u); assert.equal(sizes.get(u), 32); assert.equal(open, at, 'it came and it went'); u.dispose(); assert.deepEqual(p.stats, { files: 1, here: 0, sent: 0, stowed: 0 });
});

test('a context lost while one of two textures waits: both are sent again before the picture goes', async () => {
  const p = createPictures(), im = new ImageBitmap(64, 64), [t, u] = [texture(im), texture(im)]; await p.lend(new Map([[t, { url: 'a' }], [u, { url: 'a' }]])); draw(t);
  drawn = new WeakMap(); await p.restore(); draw(u); assert.equal(t.image, im); draw(t); assert.equal(sizes.get(t), 64); assert.equal(p.stats.sent, 2);
});

test('after a lost context every texture gets its picture back, and until then it is not black', async () => {
  let fails = 1; const waits = [], changed = [], p = createPictures({ decode: async o => { if (o.url === 'b' && fails-- > 0) throw new Error('offline'); return new ImageBitmap(256, 128); }, changed: () => changed.push(1), wait: async ms => { waits.push(ms); } });
  const [a, b, c] = [texture(new ImageBitmap(256, 128)), texture(new ImageBitmap(256, 128), ''), texture(new ImageBitmap(256, 128))]; let gl = 0; for (const t of [a, b, c]) t.addEventListener('dispose', () => { gl++; drawn.delete(t); });
  await p.lend(new Map([[a, { url: 'a' }], [b, { url: 'b' }], [c, { url: 'c' }]]), Infinity); draw(a); draw(b); assert.equal(p.stats.sent, 2);
  drawn = new WeakMap(); draw(a); draw(b); assert.equal(sizes.get(a), 1); assert.ok(Math.min(...a.image.data) > 100); assert.deepEqual([...b.image.data], [128, 128, 255, 255], 'a level relief');
  await p.restore(); assert.equal(gl, 2, 'the storage of the stand-ins is freed: it has their size'); assert.equal(waits.length, 1); assert.equal(changed.length, 2); assert.equal(p.stats.sent, 0);
  draw(a); draw(b); draw(c); assert.deepEqual([a, b, c].map(t => sizes.get(t)), [256, 256, 256]); assert.equal(p.stats.sent, 3, 'and let go again');
  c.dispose(); await p.restore(); assert.equal(p.stats.sent, 0); assert.equal(c.image.width, 1, 'one whose tile has left stays gone');
});

test('pictures that stay away after a lost context come later, four at a time, and the shadows are told of each round', async t => {
  const on = new EventTarget(), was = [globalThis.addEventListener, globalThis.removeEventListener]; t.after(() => { [globalThis.addEventListener, globalThis.removeEventListener] = was; });
  globalThis.addEventListener = (...a) => on.addEventListener(...a); globalThis.removeEventListener = (...a) => on.removeEventListener(...a);
  let offline = true, at = 0, most = 0, rounds = 0; const p = createPictures({ decode: async () => { if (offline) throw new Error('offline'); most = Math.max(most, ++at); await new Promise(go => setTimeout(go)); at--; return new ImageBitmap(256, 128); }, changed() {}, wait: async () => {} });
  const all = Array.from({ length: 12 }, () => texture(new ImageBitmap(256, 128))); await p.lend(new Map(all.map((o, i) => [o, { url: `${i}` }])), Infinity); all.forEach(draw); drawn = new WeakMap();
  await p.restore(() => rounds++); assert.equal(rounds, 1); assert.equal(all[0].image.width, 1); offline = false; all[11].dispose();
  on.dispatchEvent(new Event('online')); for (let i = 0; i < 200 && rounds < 2; i++) await new Promise(go => setTimeout(go, 5));
  assert.equal(rounds, 2); assert.equal(most, 4); assert.deepEqual(all.map(o => o.image.width), [...Array(11).fill(256), 1]);
});

test('a surface shows what its origin says while its picture is gone, one that stands on its head comes back so, and one drawn in code is drawn again', async () => {
  const asked = [], was = [globalThis.fetch, globalThis.createImageBitmap]; globalThis.fetch = async url => new Response(new Uint8Array([url.length])); globalThis.createImageBitmap = async (_, how) => { asked.push(how.imageOrientation); return new ImageBitmap(64, 64); };
  try {
    const p = createPictures(), [lawn, sheet] = [texture(new ImageBitmap(64, 64)), texture(new ImageBitmap(64, 64))]; let times = 0;
    const make = async () => { times++; return { data: new Uint8Array(16), width: 2, height: 2, close() { this.data = null; this.width = this.height = 0; } }; }, bond = texture(await make());
    await p.lend(new Map([[lawn, { url: 'lawn.webp', flip: true, rgba: [160, 160, 160, 128] }], [sheet, { url: 'sheet.webp', rgba: [0, 0, 0, 0] }], [bond, { make }]]));
    for (const t of [lawn, sheet, bond]) draw(t); assert.deepEqual([...lawn.image.data], [160, 160, 160, 128]); assert.deepEqual([...sheet.image.data], [0, 0, 0, 0]); assert.equal(bond.image.width, 1); assert.equal(p.stats.sent, 3);
    drawn = new WeakMap(); await p.restore(); assert.deepEqual(asked, ['flipY', undefined]); assert.equal(times, 2); assert.equal(bond.image.data.length, 16); for (const t of [lawn, sheet, bond]) draw(t); assert.equal(p.stats.sent, 3, 'and let go again');
  } finally { [globalThis.fetch, globalThis.createImageBitmap] = was; }
});

test('a picture inside a tile is read from the tile again', async () => {
  const file = glb({ parts: [{ name: 'Wall', at: [0, 0, 0], size: [1, 1, 1] }], inside: [new Uint8Array([1, 2, 3, 4, 5]), new Uint8Array([9, 8, 7])] });
  const get = async url => new Response(url === 't.glb' ? file : new Uint8Array([7, 7]), { status: url === 'none' ? 404 : 200 }), bytes = async o => [...new Uint8Array(await (await pictureAt(o, get)).arrayBuffer())];
  assert.deepEqual(await bytes({ url: 't.glb', image: 1 }), [9, 8, 7]); assert.deepEqual(await bytes({ url: 't.glb', image: 0 }), [1, 2, 3, 4, 5]); assert.equal((await pictureAt({ url: 't.glb', image: 0 }, get)).type, 'image/webp');
  assert.deepEqual(await bytes({ url: 'tex/a.webp' }), [7, 7]); await assert.rejects(bytes({ url: 'none' }));
});

test('no part of the viewer copies the texture of a tile: a copy would keep the picture, which only the first one lets go', () => {
  const files = ['look.js', ...readdirSync(new URL('../viewer/', import.meta.url)).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)];
  for (const f of files) assert.doesNotMatch(readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), /[mM]ap\.clone\(/, f);
});

test('tree card pictures that arrived are let go when one of them fails, also one that arrives after that, and the next call gets them all', async () => {
  const { loadCards } = await import('../viewer/treecards.js'), p = createPictures(), at = open, real = globalThis.fetch; let broken = true, late; const held = new Promise(r => { late = r; });
  globalThis.fetch = async url => {
    if (broken && /-n\.webp$/.test(url)) return new Response('', { status: 503 });
    if (broken && /-tone\.webp$/.test(url)) await held;
    return new Response(/json$/.test(url) ? '{}' : new Uint8Array(4));
  };
  try {
    await assert.rejects(loadCards(p)); late(); await new Promise(setImmediate); await new Promise(setImmediate);
    assert.deepEqual([p.stats.here, open - at], [0, 0]);
    broken = false; await loadCards(p); assert.deepEqual([p.stats.here, open - at], [3, 3]);
  } finally { globalThis.fetch = real; }
});

/** Three pictures on the chip, two of one tile and one drawn in code, then off it. `reads`: what was decoded, and whether its file was at hand. */
async function away({ gate = async () => {} } = {}) {
  const reads = [], p = createPictures({ decode: async o => { await gate(); reads.push([o.url ?? 'made', !!o.blob]); return new ImageBitmap(64, 32); }, wait: async () => {} }), from = [{ url: 't.glb', image: 0 }, { url: 't.glb', image: 1 }, { make: () => {} }], list = from.map(() => texture(new ImageBitmap(64, 32)));
  await p.lend(new Map(list.map((t, i) => [t, from[i]]))); list.forEach(draw); const at = open, gl = new Set(list); for (const t of list) t.addEventListener('dispose', () => { gl.delete(t); drawn.delete(t); });
  const send = async t => { gl.add(t); draw(t); }; return { p, list, reads, gl, send, at };
}
const tileFile = () => glb({ parts: [{ name: 'Wall', at: [0, 0, 0], size: [1, 1, 1] }], inside: [new Uint8Array([1]), new Uint8Array([2])] });
test('what only the campus shows leaves the chip and comes back from the page, with no download', async () => {
  const was = globalThis.fetch, asked = []; globalThis.fetch = async u => { asked.push(u); return new Response(tileFile()); };
  try {
    const { p, list, reads, gl, send, at } = await away(), here = texture(new ImageBitmap(8, 8)); await p.lend(new Map([[here, { url: 'h' }]])); const off = await p.gather([...list, here]);
    assert.deepEqual(off, list, 'a picture that the chip has not got yet stays'); assert.deepEqual(asked, ['t.glb'], 'one read for both of its pictures'); assert.equal(gl.size, 3);
    off.forEach(p.stow); assert.equal(gl.size, 0); assert.deepEqual([p.stats.stowed, p.stats.sent], [3, 0]); await p.restore(); assert.equal(reads.length, 0, 'a lost context does not bring what is stowed');
    await p.unstow(send); assert.equal(gl.size, 3); assert.deepEqual(reads.sort(), [['made', false], ['t.glb', true], ['t.glb', true]]); assert.deepEqual([p.stats.stowed, p.stats.sent, open], [0, 3, at + 1]); assert.equal(asked.length, 1);
  } finally { globalThis.fetch = was; }
});
test('a picture whose file does not come stays on the chip', async () => {
  const was = globalThis.fetch; globalThis.fetch = async () => new Response('', { status: 404 }); try { const { p, list } = await away(); assert.deepEqual(await p.gather(list), [list[2]]); } finally { globalThis.fetch = was; }
});
test('a way home that is given up brings no more; the next one brings the rest and waits for what was on its way', async () => {
  let open2; const held = new Promise(r => { open2 = r; }); let hold = true; const { p, list, gl, send } = await away({ gate: () => hold && held }); let wanted = true; list.forEach(p.stow);
  const first = p.unstow(send, () => wanted); wanted = false; await new Promise(setImmediate); hold = false; let done = false; const next = p.unstow(send).then(() => { done = true; }); await new Promise(setImmediate); await new Promise(setImmediate); assert.equal(done, false);
  open2(); await Promise.all([first, next]); assert.equal(gl.size, 3); assert.equal(p.stats.stowed, 0);
  list.forEach(p.stow); list[0].dispose(); await p.unstow(send); assert.equal(gl.has(list[0]), false, 'a tile that left meanwhile'); assert.deepEqual(p.stats, { files: 0, here: 0, sent: 2, stowed: 0 });
});
test('a picture that does not come back stops the way home, and the next one brings it', async () => {
  let broken = true; const { p, list, gl, send } = await away({ gate: async () => { if (broken) throw new Error('no memory'); } }); list.forEach(p.stow); const warn = console.warn; console.warn = () => {};
  try { await assert.rejects(p.unstow(send), /3 pictures did not come back/); } finally { console.warn = warn; } assert.deepEqual([gl.size, p.stats.stowed, p.stats.sent], [0, 3, 0]); broken = false; await p.unstow(send); assert.deepEqual([gl.size, p.stats.stowed], [3, 0]);
});
test('a way home that waits for the work of the one before it fails with that work', async () => {
  let fail; const held = new Promise((_, no) => { fail = no; }); held.catch(() => {}); let hold = true; const { p, list, send } = await away({ gate: () => hold && held }); let wanted = true; list.forEach(p.stow); const warn = console.warn; console.warn = () => {};
  try { const first = p.unstow(send, () => wanted); wanted = false; const next = p.unstow(send); fail(new Error('no memory')); await first; await assert.rejects(next, /3 pictures did not come back/); } finally { console.warn = warn; }
  hold = false; await p.unstow(send); assert.equal(p.stats.stowed, 0);
});
