// The grown trees in the scene. Each form (a kind of tree at an age, tree-grow-math.js formOf) is grown once, in a worker (aside.js), and drawn at every
// place that asks for it: as meshes near the eye (all its branches and leaves) and in the middle distance (a quarter of them). Past the swap a tree is a
// card (treecards.js). trees.js says which tree stands where and what of it draws; this module grows what is asked for, nearest first, and holds the
// places. Nothing here is on the way of the first view: until a form has grown, its trees are cards, with leaves or without.
import * as THREE from 'three';
import { asideLong } from './aside.js';
import { leafTexture, leafGeometry, leafMaterial, leafDepth, woodShade, woodSway } from './leaves.js';
import { fadeMesh, readTarget, TARGET, upload } from './treecards.js';
import { TREE_NEAR, nearFor, swapTo, swapStep, swapBand } from './treelod-math.js';
import { sheds } from './treecards-math.js';

const SLICE_MS = [6, 30]; // of idle time at once: the first where frames come fast, up to the second where one takes long (a tenth of the time between two slices)
const GATHER_MS = 600; // while more are growing, the sets that are ready come in together, this long after the ones before
const KEEP_BYTES = 28e6; // while the shapes are under this, those that no tree needs now stay for the next snow or the next leaves; not on a phone
const LITE_SETS = 14; // so many grown sets a phone keeps: those of the trees last near the eye

const NONE = [0, 0], STILL = [0, 0, 0, 0];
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
export const LIMB = `attribute vec4 limb, stand; uniform vec2 treeTarget; varying vec2 vLimb; float limbWide = 1.0;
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
/** The same shape with places of its own, for the meshes that throw its shadows: the GPU holds its points once. */
function again(geo) {
  const g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(geo.attributes)) if (k !== 'stand' && k !== 'turn') g.setAttribute(k, a);
  g.setIndex(geo.index); g.setDrawRange(geo.drawRange.start, geo.drawRange.count); g.boundingSphere = geo.boundingSphere; g.boundingBox = geo.boundingBox; return g;
}
/**
 * The meshes of a form in one of its versions, and the places where it stands: they share `matrix`, `stand` (its limbs' clear height, the share of the
 * tree that its meshes draw, the share of its leaves that the season has taken: under 0 an evergreen; how closely other trees stand round it) and the colour of the leaves. `parts`: [geometry, material, shadow material, is it leaves].
 * The leaves have their outline in their own shader alone, so look.js leaves them out of the pass that draws every mesh with a material of its own (`treeCard`). The wood is in it
 * with its trunk and thick limbs; its ribbons have no width there.
 */
function standOf(name, parts) {
  const P = { name, trees: [], laid: [], parts, cap: 0, matrix: null, stand: null, colour: null, turn: null, meshes: [], room(n) {
    if (n <= P.cap) return; P.laid.length = 0; P.cap = Math.max(8, P.cap); while (P.cap < n) P.cap *= 2;
    const list = size => new THREE.InstancedBufferAttribute(new Float32Array(P.cap * size), size).setUsage(THREE.DynamicDrawUsage);
    P.matrix = list(16); P.stand = list(4); P.colour = list(3); P.turn = list(4);
    for (const o of P.meshes) { o.instanceMatrix = P.matrix; if (o.userData.crown) { o.instanceColor = P.colour; o.geometry.setAttribute('turn', P.turn); } o.geometry.setAttribute('stand', P.stand); }
  } };
  for (const [geo, mat, depth, crown] of parts) {
    const o = new THREE.InstancedMesh(geo, mat, 0); o.name = `grown_${crown ? 'crown' : 'wood'}_${name}`; o.visible = o.frustumCulled = false; o.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1);
    o.receiveShadow = true; o.castShadow = false; o.customDepthMaterial = depth; // cast() throws their shadows
    o.onBeforeRender = o.onBeforeShadow = readTarget;
    o.renderOrder = crown ? 2 : 1; // after the ground and the walls, the wood before the leaves that hide it, both before the cards: the fewest pixels drawn twice
    o.userData.treeLod = true; o.userData.crown = o.userData.treeCard = crown; // drawn or hidden here alone, and it keeps no snow off the ground; the leaves stay out of the occlusion pass, as the cards do (look.js)
    P.meshes.push(o);
  }
  P.room(1); return P;
}

// ---- the forms ----
/**
 * The grown trees of a page. `changed(fresh)`: what draws has changed; `fresh`: new shapes throw a shadow. For each pick of what draws, trees.js calls begin(), ask() for the trees
 * in reach and put() for those in view, and end().
 */
export function createGrownTrees({ renderer, scene, look }, changed) {
  const forms = new Map(); // key -> { name, age, seed, level, sets: { leaf, bare }, null while not grown, asked: how near a tree that wants them stands }
  const all = new Set(), sway = look.swayUniforms; // the sets there are
  let kit = null, lite = false, keepBytes = KEEP_BYTES, bareNear = 70, leafBand = null, woodBand = null; // kit: the materials with the leaves' pictures
  let bare = 0, cold = false, season = null; // the share of the leaves that the snow took; whether it is or will be white; by kind the least and the most that the season has taken from one of its trees, null: none
  let airy = 1, working = false, waiting = [], began = 0, came = 0, moving = [], going = 0, ticked = 0; // waiting: sets that have grown and are to come in together; when the ones before began to, and when they were all there (0: not yet); the trees on their way between meshes and card, and how many there were at the pick before
  const compiled = { leaf: null, bare: null }; // true when it is done

  function formFor({ key, name, age, seed }) {
    let f = forms.get(key); if (!f) forms.set(key, f = { key, name, age, seed, sheds: sheds(name), level: 0, sets: { leaf: null, bare: null }, asked: { leaf: Infinity, bare: Infinity } });
    return f;
  }
  async function materials() {
    const map = leafTexture(await asideLong('leaves', {}, inIdle));
    kit = { leaf: fadeMesh(leafMaterial(map, { sway })), leafDepth: leafDepth(map), wood: woodMaterial(look), woodDepth: woodDepth() };
  }
  /** Grow one set of a form: its leaves with the wood under them ('leaf'), or the wood of the tree without leaves ('bare'). */
  async function raise(f, what) {
    if (!kit) await materials(); const leafy = what === 'leaf';
    const shapes = await asideLong('tree', { name: f.name, seed: f.seed, age: f.age, leafy, mids: lite && leafy ? [false] : [false, true] }, inIdle); // on a phone a tree in leaf is a card before its middle version would draw
    f.level = shapes.level; return inIdle(build(f, what, shapes));
  }
  function* build(f, what, { crown: leaves, wood }) {
    const crown = leaves && leafGeometry(leaves), at = [], buffers = new Set(); yield;
    for (const [i, branches] of wood.entries()) {
      const parts = [[geometryOf(branches), kit.wood, kit.woodDepth, false]]; yield;
      if (crown) parts.push([crown[i ? 'far' : 'near'], kit.leaf, kit.leafDepth, true]);
      for (const [g] of parts) { for (const a of [g.index, ...Object.values(g.attributes)]) buffers.add(a.data ?? a); lent(g); }
      at.push(standOf(`${f.key}${i ? '_mid' : ''}`, parts));
    }
    const set = f.sets[what] = { f, what, at, bytes: [...buffers].reduce((n, b) => n + b.array.byteLength, 0), used: performance.now(), on: false };
    all.add(set); waiting.push(set); yield* warm(set); return set;
  }
  function drop(set) {
    all.delete(set); waiting = waiting.filter(s => s !== set); set.f.sets[set.what] = null;
    for (const P of set.at) { P.gone = true; for (const o of [...P.meshes, ...(P.shade?.meshes ?? [])]) { scene.remove(o); o.dispose(); o.geometry.dispose(); } }
  }
  /** A phone keeps LITE_SETS: the others go, those first that no tree near the eye has used for the longest time. */
  function spare(but) { if (lite) for (const s of [...all].filter(s => s !== but && s.f.asked[s.what] === Infinity).sort((a, b) => a.used - b.used)) { if (all.size <= LITE_SETS) break; drop(s); } }
  const taken = f => (f.sheds && season?.(f.name)) || NONE;
  const needed = (f, what) => (what === 'bare' ? f.sheds && (cold || bare > 0 || taken(f)[1] > 0) : !f.sheds || (!(bare === 1 && cold) && taken(f)[0] < 1));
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
  async function growing() {
    for (let job; (job = next());) {
      const set = await raise(job.f, job.what); if (forms.get(job.f.key) !== job.f) drop(set); // forgotten meanwhile (keep)
      trim(); spare(set); arrive();
    }
  }
  function work() {
    if (working || !next()) return; working = true;
    growing().then(() => { working = false; arrive(); }, e => { working = false; console.warn('grown trees:', e); });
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
    if (!waiting.length) return;
    const shows = s => s.f.asked[s.what] < Infinity && (s.what === 'leaf' ? !s.f.sheds || bare < 1 : bare > 0 || taken(s.f)[1] > 0), now = performance.now();
    const come = list => { waiting = waiting.filter(s => !list.includes(s)); for (const s of list) { s.on = true; for (const P of s.at) for (const o of P.meshes) scene.add(o); } };
    const list = waiting.filter(s => compiled[s.what] === true), seen = list.filter(shows); come(list.filter(s => !seen.includes(s)));
    if (!seen.length || (working && began && (!came || now - came < Math.max(GATHER_MS, 2 * (came - began))))) return; // where a frame takes long, fewer of them go to this
    began = now; came = 0; come(seen); changed(true);
  }

  // ---- one pick of what draws ----
  // where the wood of a tree gives way to its card: on lite farther out as its own leaves go, so that a crown with most of them on asks for no wood behind its card
  const BY_DOWN = Array.from({ length: 9 }, (_, i) => swapBand('lite', i / 8));
  const woodOf = t => { if (!lite || !t.sheds || !(t.down > 0)) return woodBand; const own = BY_DOWN[Math.ceil(t.down * 8)]; return own.at > woodBand.at ? own : woodBand; };
  /** `bands`: { leaf, wood } where trees give way to their cards (treelod-math.js swapBand), the wood by the snow. */
  function begin(bands) {
    leafBand = bands.leaf; woodBand = bands.wood;
    for (const f of forms.values()) f.asked.leaf = f.asked.bare = Infinity;
    for (const s of all) for (const P of s.at) P.trees.length = 0;
    going = moving.length; moving = []; throwing.length = 0;
  }
  /** A tree `d` metres off, in view (`seen`) or not: when it is in reach its form is to be grown, the nearest first. */
  function ask(t, d, seen) {
    const f = t.form ??= formFor(t), { asked } = f, rank = seen ? d : d + 150;
    if (rank < asked.leaf && d < leafBand.at + leafBand.half + 30 && needed(f, 'leaf') && t.down < 1 && (f.sets.leaf || !(f.sheds && cold))) asked.leaf = rank;
    if (rank < asked.bare && d < woodOf(t).at + woodOf(t).half + 30 && needed(f, 'bare') && (cold || bare > 0 || t.down > 0)) asked.bare = rank;
  }
  const LEAST = 0.02; // from here on the meshes throw the shadow, not the card
  const throwing = []; // the trees that are meshes since the last pick, in the picture or not
  /**
   * Stand a tree among the meshes, as far as they have grown; `shown`: in the picture, so that they are drawn, and not only throw its shadow. `t.inLeaf`, `t.inWood`: the share of its leaves and of its bare wood that they draw (0: the card
   * draws them whole, 1: the card draws nothing), on its way to `t.toLeaf`, `t.toWood`. `cut`: the eye did not see it before, so it is there at once.
   */
  function put(t, d, cut, shown = true) {
    if (!shown) cut = true;
    const { sets } = t.form ??= formFor(t), down = t.sheds ? Math.max(bare, t.down) : 0, leaf = down < 1 && sets.leaf?.on ? sets.leaf : null, wood = down > 0 && sets.bare?.on ? sets.bare : null; t.d = d;
    if (wood && !t.stripped) t.inWood = t.inLeaf; // the bare wood takes the place of the wood under the leaves, as far as that was there
    t.stripped = wood ? 1 : 0; // its wood comes from the tree without leaves, and the leaves draw alone
    t.toLeaf = leaf ? swapTo(t.toLeaf, d, leafBand) : 0; t.toWood = wood ? swapTo(t.toWood, d, woodOf(t)) : 0;
    t.inLeaf = !leaf || cut ? t.toLeaf : Math.max(t.inLeaf, LEAST * t.toLeaf); t.inWood = !wood || cut ? t.toWood : Math.max(t.inWood, LEAST * t.toWood);
    t.leafAt = t.woodAt = null; if (t.inLeaf !== t.toLeaf || t.inWood !== t.toWood) moving.push(t);
    t.leafOf = t.inLeaf > 0 ? leaf.at[d < TREE_NEAR || !leaf.at[1] ? 0 : 1] : null; t.woodOf = t.inWood > 0 ? wood.at[d < nearFor(bareNear, t.h ?? 0) ? 0 : 1] : null;
    if (shown) { t.leafOf?.trees.push(t); t.woodOf?.trees.push(t); } if (t.leafOf || t.woodOf) throwing.push(t);
  }
  const order = (a, b) => a.stripped - b.stripped || a.d - b.d; // front to back, those that bring their wood first
  /** Write the places of `P.trees` and send them, unless the GPU has just these; how many of them bring their wood. `leafy`: a set in leaf. */
  function lay(P, leafy) {
    const n = P.trees.length; P.room(n); if (n > 1) P.trees.sort(order);
    let wooded = 0, same = P.laid.length === n; const { matrix, colour, turn, stand, laid } = P;
    for (let i = 0; i < n; i++) {
      const t = P.trees[i], share = leafy ? t.inLeaf : t.inWood, a = stand.array; if (!leafy || !t.stripped) wooded++;
      if (same && laid[i] === t && a[i * 4 + 1] === Math.fround(share)) continue;
      same = false; laid[i] = t; matrix.array.set(t.m, i * 16); colour.array.set(t.leaf ?? t.colour, i * 3); turn.array.set(t.turn ?? STILL, i * 4);
      a[i * 4] = t.clear; a[i * 4 + 1] = share; a[i * 4 + 2] = t.sheds ? t.down : -1; a[i * 4 + 3] = t.crowd * airy;
    }
    laid.length = n; if (!same) upload(renderer, leafy ? [matrix, stand, colour, turn] : [matrix, stand], n);
    for (const o of P.meshes) { o.count = o.userData.crown ? n : wooded; o.visible = o.count > 0; }
  }
  function end() {
    const now = performance.now(); if (!going) ticked = now;
    for (const s of all) {
      const leafy = s.what === 'leaf';
      for (const P of s.at) {
        const n = P.trees.length; P.moves = false; if (!n) { for (const o of P.meshes) { o.count = 0; o.visible = false; } continue; }
        s.used = now; lay(P, leafy); let near = P.trees[0]; for (const t of P.trees) if (t.d < near.d) near = t;
        P.trees.forEach((t, i) => { if (leafy) { t.leafAt = P; t.leafI = i; } else { t.woodAt = P; t.woodI = i; } });
        for (const o of P.meshes) o.boundingSphere.center.copy(near.c); // the nearest first: three.js sorts by this
      }
    }
    work();
  }
  /**
   * The meshes that throw the shadows of the trees in `box` (the frustum of the shadow map), each in the version that is drawn of it, put into the list `out`. They are not in the
   * scene (look.js setCasters), and as many trees as stand there: neither the picture nor a turn has a say in it.
   */
  function cast(box, out) {
    for (const s of all) for (const P of s.at) if (P.shade) P.shade.trees.length = 0;
    for (const t of throwing) {
      if (!box.intersectsSphere(t.ball)) continue;
      for (const P of [t.leafOf, t.woodOf]) if (P && !P.gone) (P.shade ??= standOf(`${P.name}_shade`, P.parts.map(([g, ...rest]) => [again(g), ...rest]))).trees.push(t);
    }
    for (const s of all) for (const P of s.at) if (P.shade?.trees.length) {
      lay(P.shade, s.what === 'leaf'); for (const o of P.shade.meshes) { o.castShadow = true; if (o.visible) out.push(o); }
    }
  }
  /**
   * The next frame: the trees on their way between meshes and card go on, by the time that has passed. `card(t)` tells the card of one. Returns 0 when nothing
   * moved, 1 when something did, 2 when a tree has arrived: a pick then takes away the side that draws nothing more.
   */
  function tick(card) {
    const now = performance.now(), dt = Math.min(now - ticked, 1000) / 1000; ticked = now; let there = 1;
    if (began && !came && (!moving.length || now - began > 1000)) came = now;
    arrive(); if (!moving.length) return 0;
    const to = (P, i, share) => { if (P) { P.stand.array[i * 4 + 1] = share; P.moves = true; } }; // laid[] keeps: the array is what the next pick compares with
    for (const t of moving) {
      t.inLeaf = swapStep(t.inLeaf, t.toLeaf, dt); t.inWood = swapStep(t.inWood, t.toWood, dt); to(t.leafAt, t.leafI, t.inLeaf); to(t.woodAt, t.woodI, t.inWood); card(t);
      if (t.inLeaf === t.toLeaf && t.inWood === t.toWood) there = 2;
    }
    for (const s of all) for (const P of s.at) if (P.moves) { upload(renderer, [P.stand], P.trees.length); P.moves = false; }
    return there;
  }

  function renew() { for (const s of all) for (const P of s.at) { P.laid.length = 0; if (P.shade) P.shade.laid.length = 0; } }
  /** What no tree needs goes, the longest unused first: on a phone at once, else when there is no room for it. */
  function trim() {
    let bytes = [...all].reduce((n, s) => n + s.bytes, 0);
    for (const s of [...all].filter(s => !needed(s.f, s.what)).sort((a, b) => a.used - b.used)) if (lite || bytes > keepBytes) { bytes -= s.bytes; drop(s); }
  }

  // a lost context takes the shapes with it (lent)
  renderer.domElement.addEventListener('webglcontextrestored', () => { for (const s of [...all]) drop(s); changed(true); });
  return {
    begin, ask, put, end, cast, tick, get moving() { return moving.length > 0; },
    set({ lite: phone, bareNear: near, keep = KEEP_BYTES }) { if (phone !== lite) for (const s of [...all]) drop(s); lite = phone; bareNear = near; keepBytes = keep; },
    /**
     * The share `k` of the leaves that is down, and whether it is or will be white (`on`), so that what is asked for grows in time: the wood before the
     * first leaf falls, the leaves before the first comes back.
     */
    setBare(k, on) { if (k === bare && on === cold) return; bare = k; cold = on; trim(); },
    /** `reach(kind)`: [least, most] that the season has taken of the leaves of its trees (season-math.js reachOf); null: summer. A kind grows only what its trees wear. `open`: how much of the shade of a wood is left without its leaves. */
    setSeason(reach, open = 1) { season = reach; airy = open; renew(); trim(); },
    /** The places, colours or shares of the trees that stand are others than before: the next pick writes them all. */
    renew,
    /** Only the forms of the trees in `list` stay: what was grown for a place that is no longer shown goes. */
    keep(list) {
      const here = new Set(list.map(t => t.key)); for (const [key, f] of forms) if (!here.has(key)) { for (const s of Object.values(f.sets)) if (s) drop(s); forms.delete(key); }
      renew();
    },
    reset() { for (const s of [...all]) drop(s); forms.clear(); },
    /** The bare wood of a tree in reach has not grown yet: what a snow waits for. */
    get busy() { return [...forms.values()].some(f => f.asked.bare < Infinity && !f.sets.bare?.on); },
    get stats() {
      const n = (what, i) => [...all].reduce((a, s) => a + (s.what === what ? s.at[i]?.trees.length ?? 0 : 0), 0);
      return { forms: forms.size, sets: all.size, bytes: [...all].reduce((a, s) => a + s.bytes, 0), waiting: Math.max(works.length, +working) + waiting.length + moving.length, longest, near: n('leaf', 0), middle: n('leaf', 1), bareNear: n('bare', 0), bareMiddle: n('bare', 1) };
    },
  };
}
