// viewer/world.js in node: tiles written here as small GLB files, a scene and a camera of the vendored three.js, and no
// renderer that draws. For the tests of what the tile streamer keeps in the scene.
import { register } from 'node:module';

const vendor = new URL('../vendor/', import.meta.url).href;
register(`data:text/javascript,${encodeURIComponent(`export const resolve = (name, context, next) => {
  const to = name === 'three' ? 'three.module.js' : name === 'three-mesh-bvh' ? 'three-mesh-bvh.module.js' : name.startsWith('three/addons/') ? 'addons/' + name.slice(13) : null;
  return to ? { url: ${JSON.stringify(vendor)} + to, shortCircuit: true } : next(name, context);
};`)}`);
globalThis.self ??= globalThis; globalThis.window ??= globalThis;
export const THREE = await import('three');
const { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js');
MeshoptDecoder.useWorkers = undefined; // no workers here
const { createPictures } = await import('../viewer/pictures.js');
const { createWorld } = await import('../viewer/world.js');
const { createParts } = await import('../viewer/parts.js');

/**
 * A GLB of boxes. `parts`: { name, at: [x, y, z] (the middle), size: [x, y, z], mat (the index of its material), many (places of its copies: an
 * instanced mesh), extras }; `materials`: glTF materials; `images`: the files their textures show, then `inside`, the bytes of pictures in the tile itself: one texture each.
 */
export function glb({ parts, materials = [{ name: 'Brick' }], images = [], inside = [], box = new THREE.BoxGeometry(1, 1, 1) }) {
  const chunks = [], views = [], accessors = []; let at = 0;
  const put = (array, type, componentType, count, more) => {
    const bytes = Buffer.from(array.buffer, array.byteOffset, array.byteLength), pad = Buffer.alloc((4 - bytes.length % 4) % 4);
    views.push({ buffer: 0, byteOffset: at, byteLength: bytes.length }); chunks.push(bytes, pad); at += bytes.length + pad.length;
    return accessors.push({ bufferView: views.length - 1, componentType, type, count, ...more }) - 1;
  };
  const n = box.attributes.position.count, attributes = {
    POSITION: put(box.attributes.position.array, 'VEC3', 5126, n, { min: [-0.5, -0.5, -0.5], max: [0.5, 0.5, 0.5] }),
    NORMAL: put(box.attributes.normal.array, 'VEC3', 5126, n), TEXCOORD_0: put(box.attributes.uv.array, 'VEC2', 5126, n),
  }, indices = put(new Uint16Array(box.index.array), 'SCALAR', 5123, box.index.count);
  const nodes = parts.map(({ name, at: translation, size: scale, many, extras }, mesh) => ({ name, mesh, translation, scale, extras,
    ...(many && { extensions: { EXT_mesh_gpu_instancing: { attributes: { TRANSLATION: put(new Float32Array(many.flat()), 'VEC3', 5126, many.length) } } } }) }));
  const pictures = [...images.map(uri => ({ uri })), ...inside.map(bytes => { put(bytes, 'SCALAR', 5121, bytes.length); return { bufferView: accessors.pop().bufferView, mimeType: 'image/webp' }; })];
  const json = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: nodes.map((_, i) => i) }], nodes, materials,
    meshes: parts.map(p => ({ primitives: [{ attributes, indices, material: p.mat ?? 0 }] })), accessors, bufferViews: views, buffers: [{ byteLength: at }],
    ...(pictures.length && { images: pictures, textures: pictures.map((_, source) => ({ source })) }), extensionsUsed: ['EXT_mesh_gpu_instancing'] };
  let head = Buffer.from(JSON.stringify(json)); head = Buffer.concat([head, Buffer.alloc((4 - head.length % 4) % 4, 32)]);
  const u32 = (...a) => Buffer.from(new Uint32Array(a).buffer);
  return Buffer.concat([u32(0x46546C67, 2, 28 + head.length + at, head.length, 0x4E4F534A), head, u32(at, 0x004E4942), ...chunks]);
}

/** The bytes of a committed GLB without its pictures: nothing here decodes them. */
export function plain(bytes) {
  const n = bytes.readUInt32LE(12), json = JSON.parse(bytes.subarray(20, 20 + n)), cut = o => { for (const [k, v] of Object.entries(o)) if (/Texture$/.test(k)) delete o[k]; else if (v && typeof v === 'object') cut(v); };
  for (const m of json.materials ?? []) cut(m);
  let head = Buffer.from(JSON.stringify(json)); head = Buffer.concat([head, Buffer.alloc((4 - head.length % 4) % 4, 32)]);
  return Buffer.concat([Buffer.from(new Uint32Array([0x46546C67, 2, bytes.length - n + head.length, head.length, 0x4E4F534A]).buffer), head, bytes.subarray(20 + n)]);
}

/** A renderer that draws nothing. */
const noParts = { plan() {}, put() {}, release() {}, clear() {}, restore() {}, toCompile: root => root, stow: () => [], unstow: () => [] }; // the pages of parts.js want a chip: under blind() every mesh stands for itself
const blind = (blocks = false) => ({ compile: () => new Set(), getRenderTarget: () => null, setRenderTarget() {}, render() {}, initTexture() {}, info: { render: {}, programs: [] }, extensions: { has: () => blocks }, properties: { get: () => ({}) }, domElement: new EventTarget(), getContext: () => ({ isContextLost: () => false }) });

/**
 * The manifest's `levels` for `tiles` that stand each in a square of their own, one cell in each, 4 m high; their files go into `files`: a box of 4 m, 0.1 m
 * thicker in each level, or what `make(level, tile, name)` gives (`name`: of the node).
 */
export function levelsOf(tiles, files, make = (k, _, name) => glb({ parts: [{ name, at: [0, 2, 0], size: [4, 4, 1 + k / 10] }] })) {
  const squares = tiles.map(t => {
    const [x, z] = t.center, id = t.file.replace('.glb', ''), names = [1, 2, 3].map(k => `levels/${k}_${id}.glb`);
    names.forEach((name, i) => { files[name] ??= make(i + 1, t, `lv${i + 1}_${id}_0`); });
    return { at: [x / 160, -z / 160], tiles: [t.file], whole: [], files: names, bytes: names.map(n => files[n].length), cells: [{ q: 0, box: [x - 80, 0, z - 80, x + 80, 4, z + 80] }] };
  });
  return { errors: [0.12, 0.25, 1], squares };
}

/**
 * A world of `files` (name -> bytes) with the manifest `tiles` and `levels`, loaded. `prepare`, `release`, `profile`, `whole`, `begin`: as world.js takes them; `idle`: what app.isIdle() says;
 * the camera stands `up` metres over `at`; `focus`: the place (Vector3) that an orbit view looks at; without it the camera walks; `renderer`: one of three.js (fake-gl.mjs).
 * `wait`: false gives the world back while it loads; `stream`, `place`: as world.load takes them; `etc`: the sheets that the manifest offers as blocks, which the chip reads when `blocks` is true.
 */
export async function campus({ files, tiles, levels, prepare = () => {}, release = () => {}, profile = 'full', whole = false, at = { x: 0, z: 0 }, up = 2, begin = null, place = null, focus = null, idle = true, stream = true, wait = stream, blocks = false, renderer = blind(blocks), etc }) {
  const was = globalThis.fetch, asked = [];
  globalThis.fetch = async url => {
    const name = String(url.url ?? url).replace('./models/main/', ''); asked.push(name);
    const body = name === 'manifest.json' ? JSON.stringify({ tiles: tiles.map(t => ({ bytes: files[t.file].length, ...t })), levels, etc }) : files[name];
    return new Response(body ?? 'none', { status: body ? 200 : 404 });
  };
  const on = {}, app = {
    renderer, scene: new THREE.Scene(),
    camera: new THREE.PerspectiveCamera(50, 1.6, 0.5, 33000), look: { quality: 'medium', arrive: async () => {}, dressAhead() {}, atRoom: () => false, forget() {} }, bounds: new THREE.Box3(), state: { mode: focus ? 'orbit' : 'walk' }, idle,
    on(name, f) { (on[name] ??= []).push(f); }, emit(name, e) { for (const f of on[name] ?? []) f(e); }, invalidate() {}, isIdle: () => app.idle,
    focus: v => v.copy(focus ?? app.camera.position), canvas: null,
  };
  app.pictures = createPictures({ changed: () => app.invalidate(true) }); app.parts = renderer.getContext?.().createBuffer ? createParts(renderer, app.scene) : noParts;
  app.camera.position.set(at.x, up, at.z);
  const world = app.world = createWorld(app, prepare, release); app.on('camera', () => world.updateLevels()); // as scenery.js does
  const all = new Promise(r => app.on('scene:complete', r));
  const loading = world.load({ focus: at, begin, place, stream, profile, whole });
  if (!wait) return { app, world, asked, close() { world.dispose(); globalThis.fetch = was; } };
  await loading; await all;
  for (let i = 0; i < 200 && world.levels.waiting.length; i++) await new Promise(r => setTimeout(r, 5));
  return { app, world, asked, close() { world.dispose(); globalThis.fetch = was; } };
}
