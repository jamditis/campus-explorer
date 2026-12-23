// The grown trees in the scene. Each form (a kind of tree at an age, tree-grow-math.js formOf) is grown in the page once, in idle time, a few milliseconds at
// a time, and drawn at every place that asks for it: as meshes near the eye (all its branches and leaves) and in the middle distance (a quarter of
// them). Past the swap a tree is a card (treecards.js). trees.js says which tree stands where and what of it draws; this module grows what is asked for,
// nearest first, holds the places, and draws the pictures of the trees without leaves for the cards. Nothing here is on the way of the
// first view: until a form has grown, its trees are cards.
import * as THREE from 'three';
import { habitOf, grow, mesh } from './tree-grow-math.js';
import { leavesOf, cards } from './crown-math.js';
import { leafAtlas } from './leaf-math.js';
import { leafTexture, leafGeometry, leafMaterial, leafDepth, woodShade, woodSway } from './leaves.js';
import { fadeMesh, readTarget, TARGET, upload } from './treecards.js';
import { TREE_NEAR, swapTo, swapStep } from './treelod-math.js';
import { sheds, viewsOf } from './treecards-math.js';

const SLICE_MS = [6, 30]; // of idle time at once: the first where frames come fast, up to the second where one takes long (a tenth of the time between two slices)
const GATHER_MS = 600; // while more are growing, the sets that are ready come in together, this long after the ones before
const KEEP_BYTES = 28e6; // while the shapes are under this, those that no tree needs now stay for the next snow or the next leaves; not on a phone
const LITE_SETS = 14; // so many grown sets a phone keeps: those of the trees last near the eye
const BIG = 4; // a picture is drawn this many times larger and averaged down, so that a twig thinner than a pixel leaves its share

const works = []; // one queue
const idle = f => (globalThis.requestIdleCallback ? requestIdleCallback(f, { timeout: 100 }) : setTimeout(f, 16)); // on a busy page ten slices a second
let longest = 0, over = 0; // the longest slice so far, ms; when the last one ended
/** Run `work`, a generator, to its end in idle time, after what was asked for before it. */
function inIdle(work) { return new Promise((done, fail) => { if (works.push({ work, done, fail }) === 1) { over = performance.now(); idle(slice); } }); }
function slice() {
  const from = performance.now(), end = from + Math.min(SLICE_MS[1], Math.max(SLICE_MS[0], (from - over) / 10));
  do {
    const { work, done, fail } = works[0];
    try { const r = work.next(); if (!r.done) continue; done(r.value); } catch (e) { fail(e); }
    works.shift();
  } while (works.length && performance.now() < end);
  over = performance.now(); longest = Math.max(longest, over - from);
  if (works.length) idle(slice);
}

// ---- the wood ----
/**
 * Where a point of a tree's mesh stands (tree-grow-math.js mesh). A thin branch is a ribbon that turns its flat side to
 * the eye, in the shadow pass to the light, with a normal as round as the branch: two points where a tube takes six.
 * `stand` x: a limb ends where it comes lower than this share of the tree's height, and all that grows beyond.
 * A ribbon thinner than `treeTarget` x lets through at that distance would come and go from pixel to pixel: it is drawn that
 * wide, and of such branches only as many as keep the tree's shade the same (`normal` x is a branch's rank).
 * `vLimb`: how level it runs, and how much of its round side the pixels show (weather-glsl.js WX_LIMB). `limbWide`, its
 * half width there, becomes the length of the normal: between the two edges and the tip of a twig the sum of the three is then round
 * at every point, not only at the base.
 */
const LIMB = `attribute vec4 limb, stand; uniform vec2 treeTarget; varying vec2 vLimb; float limbWide = 1.0;
#ifndef USE_COLOR_ALPHA
attribute vec4 color;
#endif
vec3 limbAt(mat4 m, inout vec3 n) {
  bool cut = color.a < stand.x; vLimb = vec2(0.0, 1.0); // its points close up to one line
  if (limb.w == 0.0) return cut ? position - normalize(normal) * limb.x : position;
  vec3 s = vec3(dot(m[0].xyz, m[0].xyz), dot(m[1].xyz, m[1].xyz), dot(m[2].xyz, m[2].xyz)); // the tree's scale, squared
  vec3 eye = projectionMatrix[3][3] > 0.5 ? vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]) * mat3(m) / s
    : (cameraPosition - m[3].xyz) * mat3(m) / s - position;
  vec3 across = cross(limb.xyz, eye); across /= max(length(across), 1e-6);
  float w = abs(limb.w), away = projectionMatrix[3][3] > 0.5 ? 1.0 : max(0.0, -(viewMatrix * m * vec4(position, 1.0)).z);
  float least = treeTarget.x * away / (projectionMatrix[1][1] * sqrt(s.y));
  vLimb = vec2(1.0 - limb.y * limb.y, smoothstep(1.0, 3.0, w / max(least * sqrt(treeTarget.y), 1e-9)));
  if (w < least) w = least * clamp(10.0 * (w / least - normal.x), 0.0, 1.0);
  n = normalize(sign(limb.w) * 0.8 * across + 0.6 * normalize(eye)); limbWide = max(w, 1e-7);
  return position + across * (cut ? 0.0 : sign(limb.w) * w);
}`;
const LIMB_M = `
  #ifdef USE_INSTANCING
    mat4 limbM = modelMatrix * instanceMatrix;
  #else
    mat4 limbM = modelMatrix;
  #endif`;
// a pixel's middle lies beside a twig thinner than the pixel, and a normal read there leans too far: it is read where the twig is
const within = chunk => THREE.ShaderChunk[chunk].replace('varying vec3 vNormal', 'centroid varying vec3 vNormal');
/** Put the ribbons in front of what a material's own hook does. */
function ribbons(m) {
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r); sh.uniforms.treeTarget = TARGET;
    let v = sh.vertexShader.replace('#include <common>', `#include <common>\n${LIMB}`).replace('#include <normal_pars_vertex>', within('normal_pars_vertex'));
    if (m.isMeshDepthMaterial) v = v.replace('#include <begin_vertex>', `#include <begin_vertex>${LIMB_M}\n  vec3 limbN = vec3(0.0); transformed = limbAt(limbM, limbN);`);
    else v = v.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>${LIMB_M}\n  vec3 limbP = limbAt(limbM, objectNormal);`)
      .replace('#include <normal_vertex>', '#include <normal_vertex>\n  vNormal *= limbWide;').replace('#include <begin_vertex>', '#include <begin_vertex>\n  transformed = limbP;');
    sh.vertexShader = v; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n#define WX_LIMB\nvarying vec2 vLimb;').replace('#include <normal_pars_fragment>', within('normal_pars_fragment'));
  };
  m.customProgramCacheKey = () => key + '_limb';
  return m;
}
/** The bark of the grown trees: its colours are in the mesh, its grain, snow and wet as on the model's own trunks (look.js). */
export function woodMaterial(look) {
  const m = look.barkWood(new THREE.MeshStandardMaterial({ name: 'grown_bark', vertexColors: true, shadowSide: THREE.DoubleSide }));
  return fadeMesh(woodSway(woodShade(ribbons(m)), look.swayUniforms));
}
export const woodDepth = () => ribbons(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }));
export function geometryOf(d) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(d.position, 4, true));
  const n = new THREE.InterleavedBuffer(d.normal, 4); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(n, 3, 0, true)); g.setAttribute('open', new THREE.InterleavedBufferAttribute(n, 1, 3, true));
  g.setAttribute('limb', new THREE.BufferAttribute(d.limb, 4, true));
  g.setAttribute('color', new THREE.BufferAttribute(d.color, 4, true));
  g.setIndex(new THREE.BufferAttribute(d.index, 1));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 0.8);
  g.boundingBox = new THREE.Box3(new THREE.Vector3(-0.6, 0, -0.6), new THREE.Vector3(0.6, 1, 0.6));
  return g;
}
/** The attributes of a shape leave the page's memory once the GPU has them: what it holds after a lost context is grown again. */
function lent(geo) {
  const free = function () { this.array = null; };
  for (const a of [geo.index, ...Object.values(geo.attributes)]) (a.data ?? a).onUpload(free);
  return geo;
}
/**
 * The meshes of a form in one of its versions, and the places where it stands: they share `matrix`, `stand` (its limbs' clear height, the share of the
 * tree that its meshes draw, the share of its leaves that the season has taken: under 0 an evergreen; how closely other trees stand round it) and the colour of the leaves. `parts`: [geometry, material, shadow material, is it leaves].
 * The leaves have their outline in their own shader alone, so look.js leaves them out of the pass that draws every mesh with a material of its own (`treeCard`). The wood is in it
 * with its trunk and thick limbs; its ribbons have no width there.
 */
function standOf(name, parts) {
  const P = { trees: [], cap: 0, matrix: null, stand: null, colour: null, meshes: [], room(n) {
    if (n <= P.cap) return; P.cap = Math.max(8, P.cap); while (P.cap < n) P.cap *= 2;
    const list = size => new THREE.InstancedBufferAttribute(new Float32Array(P.cap * size), size).setUsage(THREE.DynamicDrawUsage);
    P.matrix = list(16); P.stand = list(4); P.colour = list(3);
    for (const o of P.meshes) { o.instanceMatrix = P.matrix; if (o.userData.crown) o.instanceColor = P.colour; o.geometry.setAttribute('stand', P.stand); }
  } };
  for (const [geo, mat, depth, crown] of parts) {
    const o = new THREE.InstancedMesh(geo, mat, 0); o.name = `grown_${crown ? 'crown' : 'wood'}_${name}`; o.visible = o.frustumCulled = false; o.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1);
    o.castShadow = o.receiveShadow = true; o.customDepthMaterial = depth; o.onBeforeRender = o.onBeforeShadow = readTarget;
    o.renderOrder = crown ? 2 : 1; // after the ground and the walls, the wood before the leaves that hide it, both before the cards: the fewest pixels drawn twice
    o.userData.treeLod = true; o.userData.crown = o.userData.treeCard = crown; // drawn or hidden here alone, and it keeps no snow off the ground; the leaves stay out of the occlusion pass, as the cards do (look.js)
    P.meshes.push(o);
  }
  P.room(1); return P;
}

// ---- the pictures ----
/**
 * The cards' winter pictures: an atlas framed as viewer/treecards.webp is (tools/treebake/bake.mjs), so the card
 * finds a tree's picture at the same place. Red: the share of the texel the wood covers. Green: that times how much of it
 * is bark and not twig (the card has the colours).
 */
const PLANES = { format: THREE.RGFormat, colorSpace: THREE.NoColorSpace };
const newAtlas = ({ grid: [cols, rows], frame: F }) => new THREE.WebGLRenderTarget(cols * F, rows * F, { ...PLANES, depthBuffer: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, anisotropy: 4 });
function* bake(renderer, meta, geos, atlas) { // `geos`: by row, the wood of the tree there; null for an evergreen
  const rows = meta.grid[1], F = meta.frame, big = new THREE.WebGLRenderTarget(F * BIG, F * BIG, { ...PLANES, samples: 4 });
  const tone = { value: new THREE.Vector3() }, twig = { value: new THREE.Vector3() };
  const wood = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, defaultAttributeValues: { stand: [0, 1, 0, 0] }, uniforms: { tone, twig, treeTarget: { value: new THREE.Vector2(0, 1) } }, // every twig as thin as it is
    vertexShader: `${LIMB}\nuniform vec3 tone, twig; varying float vTone;
      void main() { vec3 n = normal; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(limbAt(modelMatrix, n), 1.0); vTone = dot(color.rgb - twig, tone); }`,
    fragmentShader: 'varying float vTone; void main() { gl_FragColor = vec4(1.0, clamp(vTone, 0.0, 1.0), 0.0, 1.0); }',
  });
  const down = new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false, uniforms: { map: { value: big.texture } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: `uniform sampler2D map; varying vec2 vUv; void main() { vec2 p = vec2(${(1 / (F * BIG)).toFixed(8)});
      gl_FragColor = 0.25 * (texture2D(map, vUv + p) + texture2D(map, vUv - p) + texture2D(map, vUv + vec2(p.x, -p.y)) + texture2D(map, vUv + vec2(-p.x, p.y))); }`,
  });
  const tree = new THREE.Mesh(undefined, wood), from = new THREE.Scene().add(tree), to = new THREE.Scene().add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), down));
  tree.frustumCulled = to.children[0].frustumCulled = false;
  const cam = new THREE.OrthographicCamera(), clear = new THREE.Color(), views = viewsOf(meta.az, meta.el), last = geos.reduce((a, g, i) => (g ? i : a), 0);
  /** Into a target and back: the page's own frames come between the slices. */
  const draw = (target, scene) => {
    const was = renderer.getRenderTarget(), alpha = renderer.getClearAlpha(); renderer.getClearColor(clear);
    renderer.setRenderTarget(target); renderer.setClearColor(0x000000, 0);
    try { renderer.clear(); renderer.render(scene, cam); } finally { renderer.setClearColor(clear, alpha); renderer.setRenderTarget(was); }
  };
  atlas.scissorTest = true;
  for (const [row, s] of meta.rows.entries()) {
    if (!geos[row]) continue;
    const S = habitOf(s.name, s.age), d = S.bark.map((v, i) => v - S.twigs[i]), l = d.reduce((a, v) => a + v * v, 0);
    tone.value.fromArray(d).divideScalar(l); twig.value.fromArray(S.twigs);
    tree.geometry = whole(geos[row]);
    Object.assign(cam, { left: -s.r, right: s.r, top: s.r, bottom: -s.r, near: 0.1, far: 4 * s.r }); cam.updateProjectionMatrix();
    for (const [col, { a, e }] of views.entries()) {
      cam.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(2 * s.r); cam.position.y += 0.5;
      cam.lookAt(0, 0.5, 0); cam.updateMatrixWorld();
      const x = col * F, y = (rows - 1 - row) * F;
      atlas.viewport.set(x, y, F, F); atlas.scissor.set(x, y, F, F);
      atlas.texture.generateMipmaps = row === last && col === views.length - 1; // once, with the last picture
      draw(big, from); draw(atlas, to);
      yield;
    }
  }
  big.dispose(); wood.dispose(); down.dispose(); to.children[0].geometry.dispose();
}
/** The same tree at no place: with every limb. */
export function whole(geo) {
  const g = new THREE.BufferGeometry(); g.setIndex(geo.index); g.boundingSphere = geo.boundingSphere; g.boundingBox = geo.boundingBox; // its points may be on the GPU alone (lent)
  for (const [k, a] of Object.entries(geo.attributes)) if (!a.isInstancedBufferAttribute) g.setAttribute(k, a);
  return g;
}

// ---- the forms ----
/**
 * The grown trees of a page. `meta`: the list of the cards' pictures (treecards.json), whose trees without leaves are drawn here too.
 * `changed(fresh)`: what draws has changed; `fresh`: new shapes throw a shadow. For each pick of what draws, trees.js calls begin(), ask() for the trees
 * in reach and put() for those in view, and end().
 */
export function createGrownTrees({ renderer, scene, look }, meta, changed) {
  const forms = new Map(); // key -> { name, age, seed, level, sets: { leaf, bare }, null while not grown, asked: how near a tree that wants them stands }
  const all = new Set(), sway = look.swayUniforms; // the sets there are
  let kit = null, lite = false, keepBytes = KEEP_BYTES, bareNear = 70, leafBand = null, woodBand = null; // kit: the materials with the leaves' pictures
  let bare = 0, cold = false, season = [0, 0]; // the share of the leaves that is down; whether it is or will be white; the least and the most that the season took from a tree that sheds
  let working = false, waiting = [], began = 0, came = 0, moving = [], going = 0, ticked = 0; // waiting: sets that have grown and are to come in together; when the ones before began to, and when they were all there (0: not yet); the trees on their way between meshes and card, and how many there were at the pick before
  const compiled = { leaf: null, bare: null }; // true when it is done

  function formFor({ key, name, age, seed }) {
    let f = forms.get(key); if (!f) forms.set(key, f = { key, name, age, seed, sheds: sheds(name), level: 0, sets: { leaf: null, bare: null }, asked: { leaf: Infinity, bare: Infinity } });
    return f;
  }
  function* materials() {
    const map = leafTexture(yield* leafAtlas()); yield;
    kit = { leaf: fadeMesh(leafMaterial(map, { sway })), leafDepth: leafDepth(map), wood: woodMaterial(look), woodDepth: woodDepth() };
  }
  /** Grow one set of a form: its leaves with the wood under them ('leaf'), or the wood of the tree without leaves ('bare'). */
  function* raise(f, what) {
    if (!kit) yield* materials();
    const tree = yield* grow(f.name, f.seed, f.age), s = yield* leavesOf(tree), open = s.open; f.level = tree.level; yield;
    const crown = what === 'leaf' ? leafGeometry(yield* cards(s)) : null, at = [], buffers = new Set(); yield;
    for (const mid of lite && crown ? [false] : [false, true]) { // on a phone a tree in leaf is a card before its middle version would draw
      const parts = [[geometryOf(yield* mesh(tree, { mid, open, leafy: !!crown })), kit.wood, kit.woodDepth, false]]; yield;
      if (crown) parts.push([crown[mid ? 'far' : 'near'], kit.leaf, kit.leafDepth, true]);
      for (const [g] of parts) { for (const a of [g.index, ...Object.values(g.attributes)]) buffers.add(a.data ?? a); lent(g); }
      at.push(standOf(`${f.key}${mid ? '_mid' : ''}`, parts));
    }
    const set = f.sets[what] = { f, what, at, bytes: [...buffers].reduce((n, b) => n + b.array.byteLength, 0), used: performance.now(), on: false, kept: false };
    all.add(set); waiting.push(set); yield* warm(set); return set;
  }
  function drop(set) {
    all.delete(set); waiting = waiting.filter(s => s !== set); set.f.sets[set.what] = null;
    for (const P of set.at) for (const o of P.meshes) { scene.remove(o); o.dispose(); o.geometry.dispose(); }
  }
  /** A phone keeps LITE_SETS: the others go, those first that no tree near the eye has used for the longest time. */
  function spare(but) { if (lite) for (const s of [...all].filter(s => s !== but && !s.kept && s.f.asked[s.what] === Infinity).sort((a, b) => a.used - b.used)) { if (all.size <= LITE_SETS) break; drop(s); } }
  const needed = (f, what) => (what === 'bare' ? f.sheds && (cold || bare > 0 || season[1] > 0) : !f.sheds || (!(bare === 1 && cold) && season[0] < 1));
  /**
   * The set to grow next: that of the nearest tree that has none (before a snow the bare wood first: the snow waits for it), and on the full profile, when those near by are there, any other that the campus has. While leaves fall or
   * come back a kind needs both its sets, and then only those in reach get the second one: all of them would be 40 MB.
   */
  function next() {
    let best = null, least = Infinity;
    for (const f of forms.values()) for (const what of ['leaf', 'bare']) {
      if (f.sets[what] || !needed(f, what) || (what === 'leaf' && f.sheds && cold)) continue; // no leaves that are about to fall
      const d = Math.min(f.asked[what], lite || needed(f, what === 'leaf' ? 'bare' : 'leaf') ? Infinity : 1e9) + (cold && what === 'leaf' ? 1e4 : 0); if (d < least) { least = d; best = { f, what }; }
    }
    return best;
  }
  function* growing() {
    for (let job; !painting && (job = next());) { // the winter's pictures go first: the snow waits for them
      const set = yield* raise(job.f, job.what);
      trim(); spare(set); arrive(); yield;
    }
  }
  function work() {
    if (working || painting || !next()) return; working = true;
    inIdle(growing()).then(() => { working = false; arrive(); }, e => { working = false; console.warn('grown trees:', e); });
  }
  const as = (o, material) => Object.assign(Object.create(o), { material });
  /** Compile what a set draws with before the first one is drawn, for the quality level of now: one program at a time, or it is a long task on a phone. */
  function* warm({ what, at }) {
    if (compiled[what]) return; const jobs = [], done = () => { compiled[what] = true; arrive(); }; compiled[what] = 'on its way';
    for (const o of at[0].meshes) { yield; jobs.push(look.warm([o])); yield; jobs.push(look.warm([as(o, o.customDepthMaterial)], true)); }
    Promise.all(jobs).then(done, done);
  }
  /** Let the grown sets into the scene, those that show together: each time the shadows are drawn once more. What stands behind the leaves till they fall comes at once and asks for no picture. */
  function arrive() {
    const shows = s => s.f.asked[s.what] < Infinity && (s.what === 'leaf' ? !s.f.sheds || bare < 1 : bare > 0 || season[1] > 0), now = performance.now();
    const come = list => { waiting = waiting.filter(s => !list.includes(s)); for (const s of list) { s.on = true; for (const P of s.at) for (const o of P.meshes) scene.add(o); } };
    const list = waiting.filter(s => compiled[s.what] === true), seen = list.filter(shows); come(list.filter(s => !seen.includes(s)));
    if (!seen.length || (working && began && (!came || now - came < Math.max(GATHER_MS, 2 * (came - began))))) return; // where a frame takes long, fewer of them go to this
    began = now; came = 0; come(seen); changed(true);
  }

  // ---- one pick of what draws ----
  /** `bands`: { leaf, wood } where trees give way to their cards (treelod-math.js swapBand). */
  function begin(bands) {
    leafBand = bands.leaf; woodBand = bands.wood;
    for (const f of forms.values()) f.asked.leaf = f.asked.bare = Infinity;
    for (const s of all) for (const P of s.at) P.trees.length = 0;
    going = moving.length; moving = [];
  }
  /** A tree `d` metres off, in view (`seen`) or not: when it is in reach its form is to be grown, the nearest first. */
  function ask(t, d, seen) {
    const f = t.form ??= formFor(t), { asked } = f, rank = seen ? d : d + 150;
    if (rank < asked.leaf && d < leafBand.at + leafBand.half + 30 && needed(f, 'leaf') && t.down < 1 && (f.sets.leaf || !(f.sheds && cold))) asked.leaf = rank;
    if (rank < asked.bare && d < woodBand.at + woodBand.half + 30 && needed(f, 'bare') && (cold || bare > 0 || t.down > 0)) asked.bare = rank;
  }
  const LEAST = 0.02; // from here on the meshes throw the shadow, not the card
  /**
   * Stand a tree in view among the meshes, as far as they have grown. `t.inLeaf`, `t.inWood`: the share of its leaves and of its bare wood that they draw (0: the card
   * draws them whole, 1: the card draws nothing), on its way to `t.toLeaf`, `t.toWood`. `cut`: the eye did not see it before, so it is there at once.
   */
  function put(t, d, cut) {
    const { sets } = t.form ??= formFor(t), down = t.sheds ? Math.max(bare, t.down) : 0, leaf = down < 1 && sets.leaf?.on ? sets.leaf : null, wood = down > 0 && sets.bare?.on ? sets.bare : null; t.d = d;
    if (wood && !t.stripped) t.inWood = t.inLeaf; // the bare wood takes the place of the wood under the leaves, as far as that was there
    t.stripped = wood ? 1 : 0; // its wood comes from the tree without leaves, and the leaves draw alone
    t.toLeaf = leaf ? swapTo(t.toLeaf, d, leafBand) : 0; t.toWood = wood ? swapTo(t.toWood, d, woodBand) : 0;
    t.inLeaf = !leaf || cut ? t.toLeaf : Math.max(t.inLeaf, LEAST * t.toLeaf); t.inWood = !wood || cut ? t.toWood : Math.max(t.inWood, LEAST * t.toWood);
    t.leafAt = t.woodAt = null; if (t.inLeaf !== t.toLeaf || t.inWood !== t.toWood) moving.push(t);
    if (t.inLeaf > 0) leaf.at[d < TREE_NEAR || !leaf.at[1] ? 0 : 1].trees.push(t);
    if (t.inWood > 0) wood.at[d < bareNear ? 0 : 1].trees.push(t);
  }
  const order = (a, b) => a.stripped - b.stripped || a.d - b.d; // front to back, those that bring their wood first
  function end() {
    const now = performance.now(); if (!going) ticked = now;
    for (const s of all) {
      const leafy = s.what === 'leaf';
      for (const P of s.at) {
        const n = P.trees.length; if (!n) { for (const o of P.meshes) { o.count = 0; o.visible = false; } continue; }
        s.used = now; P.room(n); let wooded = 0, near = P.trees[0]; for (const t of P.trees) if (t.d < near.d) near = t; if (n > 1) P.trees.sort(order);
        for (let i = 0; i < n; i++) {
          const t = P.trees[i]; P.matrix.array.set(t.m, i * 16); P.colour.array.set(t.colour, i * 3);
          P.stand.array[i * 4] = t.clear; P.stand.array[i * 4 + 1] = leafy ? t.inLeaf : t.inWood; P.stand.array[i * 4 + 2] = t.sheds ? t.down : -1; P.stand.array[i * 4 + 3] = t.crowd; P.moves = false;
          if (leafy) { t.leafAt = P; t.leafI = i; } else { t.woodAt = P; t.woodI = i; }
          if (!leafy || !t.stripped) wooded++;
        }
        upload(renderer, leafy ? [P.matrix, P.stand, P.colour] : [P.matrix, P.stand], n);
        for (const o of P.meshes) { o.count = o.userData.crown ? n : wooded; o.visible = o.count > 0; o.boundingSphere.center.copy(near.c); } // the nearest first: three.js sorts by this
      }
    }
    work();
  }
  /**
   * The next frame: the trees on their way between meshes and card go on, by the time that has passed. `card(t)` tells the card of one. Returns 0 when nothing
   * moved, 1 when something did, 2 when a tree has arrived: a pick then takes away the side that draws nothing more.
   */
  function tick(card) {
    const now = performance.now(), dt = Math.min(now - ticked, 1000) / 1000; ticked = now; let there = 1;
    if (began && !came && (!moving.length || now - began > 1000)) came = now;
    arrive(); if (!moving.length) return 0;
    const to = (P, i, share) => { if (P) { P.stand.array[i * 4 + 1] = share; P.moves = true; } };
    for (const t of moving) {
      t.inLeaf = swapStep(t.inLeaf, t.toLeaf, dt); t.inWood = swapStep(t.inWood, t.toWood, dt); to(t.leafAt, t.leafI, t.inLeaf); to(t.woodAt, t.woodI, t.inWood); card(t);
      if (t.inLeaf === t.toLeaf && t.inWood === t.toWood) there = 2;
    }
    for (const s of all) for (const P of s.at) if (P.moves) { upload(renderer, [P.stand], P.trees.length); P.moves = false; }
    return there;
  }

  // ---- without leaves ----
  let atlas = null, painted = null, painting = false;
  /** Draw the cards' pictures of the trees without leaves: { atlas, tones }, by row, null for an evergreen. */
  async function paint() {
    painting = true; const kept = [];
    try {
      const sets = await inIdle((function* () {
        const out = [];
        for (const r of meta.rows) { // each is a picture of a form that the campus has
          const f = formFor({ ...r, key: `${r.name}_${r.age}_${r.seed}` }); if (!f.sheds) { out.push(null); continue; }
          const set = f.sets.bare ?? (yield* raise(f, 'bare')); set.kept = true; kept.push(set); out.push(set); yield;
        }
        return out;
      })());
      atlas ??= newAtlas(meta); await inIdle(bake(renderer, meta, sets.map(s => s && s.at[0].meshes[0].geometry), atlas));
      return { atlas: atlas.texture, tones: sets.map(s => { if (!s) return null; const { bark, twigs } = habitOf(s.f.name, s.f.age); return { bark, twigs, level: s.f.level }; }) };
    } finally { painting = false; for (const s of kept) s.kept = false; trim(); spare(); arrive(); work(); }
  }
  /** What no tree needs goes, the longest unused first: on a phone at once, else when there is no room for it. */
  function trim() {
    let bytes = [...all].reduce((n, s) => n + s.bytes, 0);
    for (const s of [...all].filter(s => !s.kept && !needed(s.f, s.what)).sort((a, b) => a.used - b.used)) if (lite || bytes > keepBytes) { bytes -= s.bytes; drop(s); }
  }

  // a lost context takes the shapes with it (lent)
  renderer.domElement.addEventListener('webglcontextrestored', () => { for (const s of [...all]) drop(s); if (painted) paint().then(() => changed(true), e => console.warn('grown trees:', e)); changed(true); });
  return {
    begin, ask, put, end, tick, get moving() { return moving.length > 0; },
    set({ lite: phone, bareNear: near, keep = KEEP_BYTES }) { if (phone !== lite) for (const s of [...all]) if (!s.kept) drop(s); lite = phone; bareNear = near; keepBytes = keep; },
    /**
     * The share `k` of the leaves that is down, and whether it is or will be white (`on`), so that what is asked for grows in time: the wood before the
     * first leaf falls, the leaves before the first comes back.
     */
    setBare(k, on) { if (k === bare && on === cold) return; bare = k; cold = on; if (!painting) trim(); },
    setSeason(least, most) { season = [least, most]; trim(); },
    winterCards: () => (painted ??= paint().catch(e => { painted = null; throw e; })),
    hide() { for (const s of all) for (const P of s.at) for (const o of P.meshes) o.visible = false; },
    reset() { for (const s of [...all]) drop(s); forms.clear(); },
    /** The bare wood of a tree in reach has not grown yet, or the winter's pictures are being drawn: what a snow waits for. */
    get busy() { return painting || [...forms.values()].some(f => f.asked.bare < Infinity && !f.sets.bare?.on); },
    get stats() {
      const n = (what, i) => [...all].reduce((a, s) => a + (s.what === what ? s.at[i]?.trees.length ?? 0 : 0), 0);
      return { forms: forms.size, sets: all.size, bytes: [...all].reduce((a, s) => a + s.bytes, 0), waiting: works.length + waiting.length + moving.length, longest, near: n('leaf', 0), middle: n('leaf', 1), bareNear: n('bare', 0), bareMiddle: n('bare', 1) };
    },
  };
}
