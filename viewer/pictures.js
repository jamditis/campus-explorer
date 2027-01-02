// The pictures of the tiles and of the surfaces (look.js, treecards.js) between their file and the GPU. GLTFLoader decodes an image again for each tile that names it,
// and three.js keeps every decoded picture for as long as the texture lives: width x height x 4 bytes in the page beside
// the same on the GPU, 2 GB for the whole campus. Here a file is decoded once for all the tiles that use it, and a picture goes
// once the GPU has it. A lost WebGL context needs them again: restore() reads the files again, from the browser's cache.
// Only ImageBitmaps: a browser whose loader makes <img> elements keeps them, as it did.
import { resolveUri } from './texshare.js';
import { fitImage } from './fit.js';
import { due, fetchBytes, retryWait, SETTLE_FAILS } from './fetching.js';
import { blocksIn, wear } from './blocks.js';

const PARALLEL = 4; // pictures that come back at once
const ALL_HERE = 8; // the same when their files are here (unstow): 32 MB at the most wait for the GPU
const blanks = new WeakSet();
/** What a texture shows whose picture has gone: what its origin says (`rgba`), else a grey, or a level relief for one that holds no colours. Seen only after a lost context, till the picture is back. */
function blank(t, rgba = t && t.colorSpace !== 'srgb' ? [128, 128, 255, 255] : [150, 150, 150, 255]) {
  const im = new ImageData(new Uint8ClampedArray(rgba), 1, 1);
  blanks.add(im); return im;
}
const gone = im => !!im && (im.width === 0 || blanks.has(im)); // a closed ImageBitmap has no width

/** The encoded picture of `origin`: { url } a file of its own (`flip`: it stands on its head there), { url, image } that image of a GLB. One that is drawn in code has { make } in place of a file: a function that draws it again. */
export const pictureAt = async ({ url, image }, get) => (await picturesAt(url, [image], get))[0];
/** The same for several `images` of the file `url`, which is read once. */
export async function picturesAt(url, images, get = globalThis.fetch) {
  const buf = await fetchBytes(url, { fetch: get }); if (images[0] === undefined) { const all = new Blob([buf], { type: `image/${url.split('.').pop().replace('jpg', 'jpeg')}` }); return images.map(() => all); }
  const n = new DataView(buf).getUint32(12, true), json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n)));
  return images.map(i => { const im = json.images[i], v = json.bufferViews[im.bufferView]; return new Blob([new Uint8Array(buf, 28 + n + (v.byteOffset ?? 0), v.byteLength)], { type: im.mimeType }); });
}
const decodeAt = async origin => (origin.make ? origin.make() : createImageBitmap(origin.blob ?? await pictureAt(origin), { ...(origin.flip && { imageOrientation: 'flipY' }), premultiplyAlpha: 'none', colorSpaceConversion: 'none' })); // as three.js ImageBitmapLoader does

/** `changed()`: a picture is back, so the view must be drawn again. `decode` and `wait` are for the tests. */
export function createPictures({ changed = () => {}, decode = decodeAt, wait = ms => new Promise(r => setTimeout(r, ms)) } = {}) {
  const held = new Map();    // file -> { image: a promise of its picture, users: the tiles that use it }
  const from = new Map();    // texture -> its origin and the size limit it came with
  const made = new WeakMap(); // picture -> { all: the textures made of it, left: those that the GPU has not got yet }
  const sent = new Set();    // the textures whose picture has gone
  const stowed = new Set();  // those that have left the GPU too, while another place is shown (stow)
  const flying = new Set();  // the work of unstow that is not done: a promise for each texture on its way back
  const kept = new WeakSet(); // textures and pictures that stay as they are
  const lacks = new Set();   // the tiles that came without one of their pictures
  let packed = new Map();    // file of a picture -> its file of blocks (blocks.js), which this device takes in its place
  const coming = new Map();  // texture source -> the promise that brings its picture, for all that wait for it

  /** The picture of `origin`, from the encoded one (`blob`) when that is here. */
  const read = async origin => (packed.has(origin.url) ? blocksIn(origin.blob ?? await pictureAt({ url: packed.get(origin.url) })) : decode(origin));

  function settle(im) {
    const e = made.get(im); if (!e || e.left.size || kept.has(im)) return;
    made.delete(im); im.close();
    for (const t of e.all) { wear(t, blank(t, from.get(t)?.rgba)); sent.add(t); }
  }
  function forget({ target: t }) {
    t.removeEventListener('dispose', forget); t.onUpdate = null; from.delete(t); sent.delete(t); stowed.delete(t);
    const im = t.image, e = made.get(im); if (e) { e.all.delete(t); e.left.delete(t); settle(im); }
  }
  /** three.js calls `onUpdate` when it has sent a texture's picture. */
  function watch(t) {
    const im = t.image; if (!made.has(im)) made.set(im, { all: new Set(), left: new Set() });
    const e = made.get(im); e.all.add(t); e.left.add(t);
    t.onUpdate = () => { t.onUpdate = null; e.left.delete(t); settle(im); };
  }
  /** Put the picture of `origin` into `t`. The storage on the GPU has the size of what was there, so it goes first. */
  async function bring(t, origin, still = () => true) {
    const im = await fitImage(await read(origin), origin.max);
    if (!still()) { im.close(); return false; }
    t.removeEventListener('dispose', forget); t.dispose(); wear(t, im); t.needsUpdate = true;
    return true;
  }
  /** The same for `t` from where it came, tried again when it fails. True when it is back. */
  async function back(t) {
    for (let fails = 1; from.has(t); fails++) {
      try {
        if (await bring(t, from.get(t), () => from.has(t))) { t.addEventListener('dispose', forget); watch(t); changed(); return true; }
        return false;
      } catch (e) {
        if (fails >= SETTLE_FAILS) { sent.add(t); console.warn('a picture did not come back', from.get(t)?.url, e); return false; }
        await wait(retryWait(fails));
      }
    }
  }
  /** The same for `list`, PARALLEL at a time. Gives those that did not come back. */
  async function round(list) {
    const lost = []; await Promise.all(Array.from({ length: PARALLEL }, async () => { for (let t; (t = list.shift());) if (!await back(t) && sent.has(t)) lost.push(t); })); return lost;
  }

  return {
    /** From now on the pictures of these files come as blocks: a map from the file of each to the other one. */
    packs(files) { packed = files; },
    /**
     * The image loader for the parser of one tile, in place of its own (`inner`): a shared file is decoded once, and at most `max` px long.
     * `owner` holds it until release(owner). A picture that the GPU has is not decoded again: the tile gets a blank, and the texture of an
     * earlier tile takes its place (world.js shareTextures), or lend() brings the picture.
     */
    loader(inner, { owner, max = Infinity }) {
      if (!inner.isImageBitmapLoader) return inner;
      const load = url => new Promise((resolve, reject) => inner.load(url, resolve, undefined, reject));
      const ask = url => {
        const file = resolveUri('', url), key = `${max} ${file}`; let e = held.get(key);
        if (!e) {
          held.set(key, e = { users: new Set(), image: read({ url: file }).then(im => fitImage(im, max)) });
          e.image.catch(() => { if (held.get(key) === e) held.delete(key); });
        }
        e.users.add(owner);
        return e.image.then(im => (gone(im) ? blank() : im));
      };
      return { isImageBitmapLoader: true, load(url, ok, _, fail) { (/^(blob|data):/.test(url) ? load(url) : ask(url)).then(ok, e => { lacks.add(owner); fail(e); }); } };
    },
    /** What `a` holds, `b` holds from now on. Throws when a picture of `a` did not arrive: the parser says nothing of it, and a tile without its picture is one to ask for again. */
    hand(a, b) { if (lacks.has(a)) throw new Error('a picture did not arrive'); for (const e of held.values()) if (e.users.delete(a)) e.users.add(b); },
    release(owner) { lacks.delete(owner); for (const [key, e] of held) if (e.users.delete(owner) && !e.users.size) held.delete(key); },
    clear() { held.clear(); },
    /**
     * These textures are ready to draw: from now on each lets its picture go when the GPU has it. `origins`: texture -> where its picture can
     * be had again (and `rgba`, what it shows without), or null when that is not known: then it stays. So do those of textures with one source (two placings of one image in a tile):
     * three.js sends that once, and the second would find nothing.
     */
    async lend(origins, max = Infinity) {
      for (const [t] of origins) if (t.image) wear(t, t.image);
      const fresh = [...origins].filter(([t]) => !from.has(t) && !kept.has(t)), sources = new Map();
      for (const [t] of fresh) sources.set(t.source, (sources.get(t.source) ?? 0) + 1);
      await Promise.all(fresh.filter(([t, o]) => o && gone(t.image)).map(([t, o]) => {
        if (!coming.has(t.source)) coming.set(t.source, bring(t, { ...o, max }).finally(() => coming.delete(t.source)));
        return coming.get(t.source);
      }));
      const stays = ([t, o]) => !o || sources.get(t.source) > 1 || !t.image?.close; // close: an ImageBitmap, or a picture drawn in code
      for (const e of fresh) if (stays(e)) { kept.add(e[0]); if (e[0].image) kept.add(e[0].image); }
      for (const [t, o] of fresh) if (!kept.has(t) && !kept.has(t.image) && !from.has(t)) { from.set(t, { ...o, max }); t.addEventListener('dispose', forget); watch(t); }
    },
    /** The WebGL context is back, and empty: every texture is sent again, so bring the pictures of those that have none, and count anew for the rest.
     * The page goes on with the stand-ins of those that do not come, and they are asked for again when that is due. `shown` runs after each round. */
    async restore(shown = () => {}) {
      const list = [...sent]; sent.clear();
      for (const t of from.keys()) if (!gone(t.image)) watch(t);
      let lost = await round(list); shown();
      (async () => { for (let fails = SETTLE_FAILS; lost.length; fails++) { await due(null, fails); lost = await round(lost.filter(t => sent.delete(t))); shown(); } })();
    },
    /**
     * Read the packed file of each of `textures`, one file after the other and each once, and keep it in the page (encoded, a picture is few bytes). Gives those that can now leave
     * the GPU (stow) and come back with no download. One whose file does not come, or whose picture the GPU has not got yet, is not among them.
     */
    async gather(textures, wanted = () => true) {
      const list = textures.filter(t => sent.has(t)), files = new Map(); for (const t of list) { const o = from.get(t); if (o.url && !o.blob) files.set(o.url, [...files.get(o.url) ?? [], o]); }
      for (const [url, origins] of files) { if (!wanted()) return []; try { (await picturesAt(packed.get(url) ?? url, origins.map(o => o.image))).forEach((b, i) => { origins[i].blob = b; }); } catch (e) { console.warn('a picture stays on the chip', url, e); } }
      return list.filter(t => { const o = from.get(t); return o && (o.blob || o.make); });
    },
    /** Take `t` off the GPU until unstow(): nothing that is drawn meanwhile may wear it, for it would show the stand-in of a lost picture. */
    stow(t) {
      if (!sent.delete(t)) return;
      t.removeEventListener('dispose', forget); t.dispose(); t.addEventListener('dispose', forget); stowed.add(t);
    },
    /** Bring all that was stowed, or as much as `wanted()` lets through: `send(texture)` takes it to the GPU, and the next ones are read when it is there. What an earlier call still brings is waited for too. Fails when one does not come: it is stowed still, for the next call. */
    async unstow(send, wanted = () => true) {
      const list = [...stowed], one = async t => { if (await back(t)) await send(t); else if (from.has(t)) { sent.delete(t); stowed.add(t); } };
      await Promise.all(Array.from({ length: ALL_HERE }, async () => { for (let t; wanted() && (t = list.shift());) if (stowed.delete(t)) { const job = one(t).finally(() => flying.delete(job)); flying.add(job); await job; } }));
      if (wanted()) await Promise.all(flying); if (!wanted()) return;
      if (stowed.size) throw new Error(`${stowed.size} pictures did not come back`);
      for (const o of from.values()) delete o.blob;
    },
    /** `files` in use, textures whose picture is still `here`, those whose picture was `sent` and let go, and those that are `stowed`. */
    get stats() { return { files: held.size, here: [...from.keys()].filter(t => !gone(t.image)).length, sent: sent.size, stowed: stowed.size }; },
  };
}
