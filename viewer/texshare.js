// Pure. What several tiles share. Images (models/main/tex/, written by tools/web-export/share_tex.mjs): resolving
// their URIs, one THREE.Texture per image across tiles, and their bytes in the download progress. Materials: one for all
// the tiles whose own are equal.
// No three import: textures and materials here are anything with dispose().

/** Folder part of a manifest path, with its slash: `levels/1_0_0.glb` -> `levels/`. */
export function dirOf(path) {
  const i = path.lastIndexOf('/');
  return i < 0 ? '' : path.slice(0, i + 1);
}

/** `uri` relative to the folder `base` (ending in a slash), with `..` folded: what the browser would fetch. */
export function resolveUri(base, uri) {
  const out = [];
  for (const part of (base + uri).split('/')) {
    if (part === '..' && out.length && out.at(-1) !== '..' && out.at(-1) !== '.') out.pop();
    else out.push(part);
  }
  return out.join('/');
}

/** Index of the image a glTF texture shows (EXT_texture_webp first, as GLTFLoader reads it). */
export const imageIndex = (json, textureIndex) => { const t = json.textures?.[textureIndex]; return t?.extensions?.EXT_texture_webp?.source ?? t?.source; };
/** URI of that image, or null when it is embedded. */
export function imageUri(json, textureIndex) {
  const uri = json.images?.[imageIndex(json, textureIndex)]?.uri;
  return uri && !uri.startsWith('data:') ? uri : null;
}

/**
 * Free a tile's materials, and the textures in their slots `maps` that no other tile uses. A material that all tiles
 * share (userData.shared) stays: three.js would drop its shader and compile it again in the next frame, in view. So does
 * the copy that look.js made of a common one (a room's light, clear glass): other tiles may wear it too.
 */
export function freeMaterials(materials, maps, textures) {
  for (const m of materials) {
    if (m.userData.shared || m.userData.common) continue;
    for (const k of maps) if (!textures.has(m[k])) m[k]?.dispose();
    m.dispose();
  }
}

/** Textures may be shared when they show the same file the same way: sampler, colour space, UV set, transform. */
export function textureKey(url, t) {
  return [url, t.wrapS, t.wrapT, t.magFilter, t.minFilter, t.flipY, t.colorSpace, t.channel, t.generateMipmaps,
    t.offset.x, t.offset.y, t.repeat.x, t.repeat.y, t.rotation, t.center.x, t.center.y].join('|');
}

/**
 * One texture per key across tiles. `acquire(owner, key, texture)` returns the texture to use (an earlier
 * owner's, or this one); `release(owner)` disposes the textures no owner uses any more; `has(texture)` tells
 * a shared texture apart from a tile's own, which the tile disposes itself.
 */
export function createTextureShare() {
  const byKey = new Map(), owned = new Map(), mine = new Set();
  return {
    acquire(owner, key, texture) {
      let e = byKey.get(key);
      if (!e) { e = { texture, users: new Set() }; byKey.set(key, e); mine.add(texture); }
      e.users.add(owner);
      if (!owned.has(owner)) owned.set(owner, new Set());
      owned.get(owner).add(key);
      return e.texture;
    },
    release(owner) {
      for (const key of owned.get(owner) ?? []) {
        const e = byKey.get(key); if (!e) continue;
        e.users.delete(owner);
        if (!e.users.size) { e.texture.dispose(); byKey.delete(key); mine.delete(e.texture); }
      }
      owned.delete(owner);
    },
    has: texture => mine.has(texture),
    clear() { for (const e of byKey.values()) e.texture.dispose(); byKey.clear(); owned.clear(); mine.clear(); },
    get size() { return byKey.size; },
  };
}

// ---- materials ----
// Every tile brings its own copy of the campus's materials: 12,800 of which 1,900 differ. three.js sorts what it draws by
// material and sets one only when the next mesh has another, so with a copy in each tile it set one for nearly every draw.
/** What says nothing of the look: a name of its own, how often it was compiled, who listens, and its hooks, which the key of its program stands for. */
const NOT_LOOK = new Set(['uuid', 'version', '_listeners', 'onBeforeCompile', 'customProgramCacheKey']);
/**
 * All that a dressed material (after look.js decorate) says of its look, as text: two with the same text draw the same. look.js makes a
 * shader's hook, and the numbers it holds, from the material's name, category, colours and pictures, which are all in here.
 * null for one that must stay with its tile: a leaf's sways from the foot of its own plant, a lamp's glass is lit through
 * the list of its tile, one with another hook of its own; and for one that is the same in all tiles already.
 */
export function materialKey(m) {
  if (m.userData.shared || m.userData.sway || m.userData.lampDay !== undefined) return null;
  let out = m.customProgramCacheKey();
  for (const k of Object.keys(m)) {
    const v = m[k]; if (NOT_LOOK.has(k)) continue;
    if (typeof v === 'function') return null;
    out += `|${k}:${v?.isTexture ? v.uuid : JSON.stringify(v?.toArray ? v.toArray() : v)}`;
  }
  return out;
}
/** What a mesh asks of the program of its material `m` beside its look: worn by two that differ here, three.js would look for the program anew at each change. */
const wear = (o, m) => `${!!o.isInstancedMesh}|${!!o.instanceColor}|${m.vertexColors && o.geometry.attributes.color?.itemSize === 4}|${!!o.geometry.attributes.tangent}`;

/**
 * One material per key across tiles. `acquire(owner, key, material)` returns the one to wear (an earlier owner's, or this one, which gets
 * `userData.common`); `release(owner)` and `clear()` return those that no owner wears any more, for the caller to free.
 */
export function createMaterialShare() {
  const byKey = new Map(), worn = new Map(), owned = new Map(); // key -> material; material -> { keys, users }; owner -> its materials
  const drop = (m, keys) => { for (const k of keys) byKey.delete(k); worn.delete(m); delete m.userData.common; return m; };
  return {
    acquire(owner, key, material) {
      const m = byKey.get(key) ?? material;
      if (!worn.has(m)) { worn.set(m, { keys: new Set(), users: new Set() }); m.userData.common = true; }
      const e = worn.get(m); byKey.set(key, m); e.keys.add(key); e.users.add(owner);
      if (!owned.has(owner)) owned.set(owner, new Set());
      owned.get(owner).add(m);
      return m;
    },
    release(owner) {
      const gone = [];
      for (const m of owned.get(owner) ?? []) {
        const { keys, users } = worn.get(m); users.delete(owner);
        if (!users.size) gone.push(drop(m, keys));
      }
      owned.delete(owner);
      return gone;
    },
    clear() { const all = [...worn].map(([m, { keys }]) => drop(m, keys)); owned.clear(); return all; },
    get size() { return worn.size; },
  };
}
/** Give the meshes under `root` the common materials of `share` in place of their own equal ones. `kind`: tiles of different kinds do not share. */
export function shareMaterials(root, share, kind = '') {
  const looks = new Map();
  root.traverse(o => {
    if (!o.isMesh) return;
    const common = m => {
      if (!m) return m;
      if (!looks.has(m)) looks.set(m, materialKey(m));
      const look = looks.get(m); return look === null ? m : share.acquire(root, `${kind}|${wear(o, m)}|${look}`, m);
    };
    o.material = Array.isArray(o.material) ? o.material.map(common) : common(o.material);
  });
}

/** Bytes of the shared images `tiles` name (manifest `tex` lists), each image once. */
export function sharedBytes(tiles, sizes) {
  const files = new Set(tiles.flatMap(t => t.tex ?? []));
  let n = 0; for (const f of files) n += sizes[f] ?? 0;
  return n;
}

/** Bytes of the shared images of `tile` not counted yet; marks them counted in `seen`. */
export function newBytes(tile, seen, sizes) {
  let n = 0;
  for (const f of tile.tex ?? []) if (!seen.has(f)) { seen.add(f); n += sizes[f] ?? 0; }
  return n;
}
