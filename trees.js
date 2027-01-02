// Every tree of the scene. The campus's own stand where the tiles say (viewer/trees-find.js takes them out of the files) and are grown in the page
// (viewer/growntrees.js): near the eye and in the middle distance as meshes, past the swap (viewer/treelod-math.js SWAP) as cards, squares with a picture of the
// same tree (viewer/treecards.js). Until a kind has grown its trees are cards at every distance, so the first view waits for none. The trees of the land
// beyond, from the land cover, are always cards. This module knows which tree stands where, and picks what draws of it (viewer/pick-math.js).
// While another place is shown (viewer/away.js) its trees stand instead of all of those (visit).
// When the season (viewer/season-math.js) or a snow (viewer/weather.js setBare) has taken the leaves, what sheds stands bare, in the same three versions.
// Shrub leaf-card batches draw one card in SHRUB_THIN, grown, past SHRUB_REACH. Bed plants have levels of their own (viewer/plants.js).
import * as THREE from 'three';
import { aside } from './viewer/aside.js';
import { CHART } from './viewer/tree-chart-math.js';
import { SURFACE } from './viewer/weather-math.js';
import { WOOD, WOODS, BARE_WOOD } from './viewer/weather-glsl.js';
import { woodsBare, lawnOn, woodsOn } from './viewer/season-math.js';
import { farCells, crowdBook, rowTrees, rootedIn, farRooted, LOW_PLANT } from './viewer/trees-math.js';
import { createPlants } from './viewer/plants.js';
import { takeTrees } from './viewer/trees-find.js';
import { farKinds, farShape, rowOf, hash2, leafColour, sheds } from './viewer/treecards-math.js';
import { loadCards, loadBare, cardMaterial, cardGeometry, readTarget, upload } from './viewer/treecards.js';
import { bring, due } from './viewer/fetching.js';
import { trunkOf } from './viewer/trunks-math.js';
import { stillGroup } from './viewer/still.js';
import { openOf, turnOf, spareOf, widen, holds } from './viewer/pick-math.js';
import { thinPick, scaleLinear, swapBand, BARE_NEAR, SHRUB_REACH, SHRUB_THIN } from './viewer/treelod-math.js';

export const FAR = 2600; // no tree of the campus is drawn past this, m
// a land-cover tree's card is sized so its crown is this many times its LiDAR crown's width, so a wood closes from the
// air, and never taller than its LiDAR height (UNVERIFIED, by eye)
const CROWN_FILL = 1.3;
/** While the eye goes on, what draws is picked this often (`follow`); at once where the last pick no longer holds the picture. */
const STILL = [0, 0, 0, 0]; // no tuft has turned (season-math.js treeTurn)
const PICK_MS = 250;

/**
 * Make an instanced sphere material read as a tree crown from afar, with no more triangles: the light falls on
 * leafy clumps (the normal is bent by smooth noise in the crown's own space, different for every tree), the outline
 * is ragged (the clump noise cuts away the rim where the surface turns from the eye), the top and the sun side
 * are lighter than the shaded side, and the green is lifted and varied tree to tree, so the crowns stop reading as
 * dark balls. UNVERIFIED look, set by eye against the full trees.
 */
export function crownLook(m) {
  m.onBeforeCompile = sh => {
    sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.crown) }; sh.uniforms.wxWoods = WOODS;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vCrP; flat varying float vCrSort;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vCrP = position * 2.6; vCrSort = 0.5;
        #ifdef USE_INSTANCING
          vCrP += instanceMatrix[3].xyz * 0.37; vCrSort = fract(sin(dot(instanceMatrix[3].xz, vec2(12.9898, 78.233))) * 43758.5453); // a seed per tree
        #endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vCrP; flat varying float vCrSort;
        vec3 crClump(vec3 p) { return sin(p.yzx * 1.7 + sin(p.zxy * 2.3)); }`)
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>${WOOD}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        vec3 crG = crClump(vCrP);
        float crFace = abs(dot(normal, normalize(vViewPosition)));
        if (crFace < 0.42 && 0.5 + 0.5 * crG.x * crG.y > crFace * 2.1 + 0.22) discard; // a ragged rim
        // bent toward the eye at the rim, so the leaves there are lit as the crown's side and not as its edge
        normal = normalize(normal + 0.5 * mat3(viewMatrix) * (crG * vec3(1.0, 0.6, 1.0)) + (1.0 - crFace) * 0.6 * normalize(vViewPosition));
        float crUp = (vec4(normal, 0.0) * viewMatrix).y; // the bent normal in the world: up is the sky side
        vec4 crWood = wxCrown(diffuseColor.rgb, vCrSort, 1.0); // in the season of the woods round it
        diffuseColor.rgb = crWood.rgb * 1.25 * (0.92 + 0.16 * crG.z) * (0.82 + 0.3 * max(crUp, 0.0)) * (1.0 + 0.25 * (1.0 - crFace));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${BARE_WOOD.join(', ')}) * (0.8 + 0.4 * crG.z), 0.8 * crWood.a); // leafless`);
  };
  m.customProgramCacheKey = () => 'crownLook';
  m.needsUpdate = true;
  return m;
}

/**
 * @param app the shared app object: its scene, camera, renderer and look
 * @param onChange (fresh) what draws has changed outside a pick that was asked for; `fresh`: the shadows too
 */
export function createTrees(app, onChange = () => {}) {
  const { scene, camera } = app;
  const tiles = new Map(); // a tile's file -> { trees, full, listed, known }: its trees, its scene while it is in memory, whether a list of them came (addLists), and whether they are the tile's own
  const found = new WeakMap(); // a scene -> the records of the trees that were taken out of it
  const LISTS_MS = 200; let fresh = 0; // the timer for the lists that came and are not laid out yet (addLists)
  let list = [], shrubs = [], last = 0, eye = null, pick = 0; // the trees that stand on the campus now; eye: where the camera was at the last pick
  let guest = null; // the trees of another place while that is shown (visit); null: the campus is
  const standing = () => guest ?? list; let came = 0;
  const news = new Set(); // trees whose card is to be written, while the others lie as they are: they came, or trees came beside them
  let order = [], stale = true, sorted = null; // the trees as their cards lie, front to back; something in the cards is new (another tree, place, picture or colour); where the eye was when they were laid so
  let quality = 'medium', lite = false;
  // the lighter versions of the bed plants are made in idle time, at least one a call: a busy page gives idle callbacks no time left once their timeout passes
  const jobs = [], idle = fn => (globalThis.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1000 }) : setTimeout(() => fn(null), 16));
  const plants = createPlants(THREE, fn => { if (jobs.push(fn) === 1) idle(pump); }, (a, n) => upload(app.renderer, [a], n));
  function pump(deadline) {
    const t0 = performance.now();
    do { jobs[0](); jobs.shift(); } while (jobs.length && (deadline ? deadline.timeRemaining() > 2 : performance.now() - t0 < 8));
    if (jobs.length) idle(pump); else { update(true); onChange(true); }
  }
  let bare = 0, picked = 0, cold = false; // the share of the leaves that the snow has taken, and at the last pick; it is or will be white
  const im4 = new THREE.Matrix4(), cq = new THREE.Quaternion(), cs = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);

  // ---- the cards of the campus's trees: one instanced mesh ----
  const imp = new THREE.InstancedMesh(cardGeometry(), new THREE.MeshBasicMaterial({ visible: false }), 0), pool = { cap: 0 };
  imp.name = 'tree_impostors'; imp.frustumCulled = false; imp.visible = false; imp.castShadow = imp.receiveShadow = true; imp.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1);
  imp.renderOrder = 3; imp.userData.treeCard = true; imp.onBeforeRender = readSun; scene.add(imp);
  function room(n) {
    if (n <= pool.cap) return; pool.cap = Math.max(1024, pool.cap); while (pool.cap < n) pool.cap *= 2;
    const make = size => new THREE.InstancedBufferAttribute(new Float32Array(pool.cap * size), size).setUsage(THREE.DynamicDrawUsage);
    imp.instanceMatrix = pool.matrix = make(16); imp.instanceColor = pool.colour = make(3);
    imp.geometry.setAttribute('cardSp', pool.row = make(2)); imp.geometry.setAttribute('cardIn', pool.in = make(3)); imp.geometry.setAttribute('cardTurn', pool.turn = make(4));
  }
  room(1);
  function setCard(i, t, leafIn, woodIn, down) {
    pool.matrix.array.set(t.m, i * 16); pool.colour.array.set(t.leaf ?? t.green, i * 3); pool.turn.array.set(t.turn ?? STILL, i * 4); pool.row.array[i * 2] = t.row; pool.row.array[i * 2 + 1] = t.crowd * open;
    pool.in.array[i * 3] = leafIn; pool.in.array[i * 3 + 1] = woodIn; pool.in.array[i * 3 + 2] = down;
  }
  function sendCards(n) {
    imp.count = n; if (n) upload(app.renderer, [pool.matrix, pool.colour, pool.turn, pool.row, pool.in], n);
  }
  /**
   * Every tree within FAR has its card, whichever way the camera looks: a turn writes nothing, and each throws its shadow. Where a tree's meshes draw all of it, its card has no
   * size (treecards.js cardGone). They lie front to back, the fewest pixels drawn twice, and are laid anew when the eye has gone a third of the way to where cards begin.
   * Trees that come before that lie behind them: to lay all anew for each square that comes is a long picture on a phone.
   */
  function layCards(cp, at) {
    if (stale || !sorted || imp.count + news.size > pool.cap || sorted.distanceTo(cp) > 15 + 0.3 * Math.max(at, order[0]?.d ?? 0)) {
      news.clear(); if (stale) order = standing().slice(); stale = false; sorted = (sorted ?? new THREE.Vector3()).copy(cp); order.sort((a, b) => a.d - b.d); room(order.length);
      let n = 0; for (const t of order) { if (t.d > FAR) t.card = -1; else { t.card = n; setCard(n++, t, t.inLeaf, t.inWood, t.down); } }
      sendCards(n); return;
    }
    if (news.size) {
      let n = imp.count; for (const t of news) { if (t.card < 0) { if (t.d > FAR) continue; t.card = n++; } setCard(t.card, t, t.inLeaf, t.inWood, t.down); }
      news.clear(); sendCards(n);
    }
    let top = 0; const a = pool.in.array;
    for (const t of order) { const i = t.card * 3; if (i >= 0 && (a[i] !== Math.fround(t.inLeaf) || a[i + 1] !== Math.fround(t.inWood))) { onCard(t); top = t.card + 1; } }
    if (top) upload(app.renderer, [pool.in], top);
  }
  // the direction toward the shadow-casting sun, world axes, read before each card mesh is drawn (look.js moves it)
  const sun = { value: new THREE.Vector3(0, 1, 0) }, sp1 = new THREE.Vector3(), sp2 = new THREE.Vector3();
  let suns = null, sunIn = -1; // the scene's directional lights, found once (again after a new tile, if none were found); the picture that `sun` was read for
  function readSun(...draw) {
    readTarget(...draw); const frame = draw[0]?.info?.render.frame; if (suns && frame !== undefined && frame === sunIn) return; sunIn = frame;
    if (!suns) { suns = []; scene.traverse(o => { if (o.isDirectionalLight) suns.push(o); }); }
    const l = suns.find(o => o.castShadow); // shadows off: nothing to look up
    if (l) sun.value.subVectors(l.getWorldPosition(sp1), l.target.getWorldPosition(sp2)).normalize();
  }
  // { meta, maps, mat, depth } once the pictures are in; they come with the tiles, for the first view shows them. Until then no tree is
  // drawn; a failed load is tried again when a tile or a tree list arrives, and after a while (fetching.js). `winter`: the materials that can lose their leaves,
  // once the picture of the trees without them is in (`bareIn`): with the first view when the season has taken leaves, else before the first snow
  let cards = null, winter = null, coming = null, dressed = false;
  const bareIn = async () => { const bare = await loadBare(app.pictures), { meta, maps } = await loadCards(app.pictures); winter ??= { mat: cardMaterial(meta, maps, sun, { bare }), depth: cardMaterial(meta, maps, sun, { depth: true, bare }) }; };
  const fallen = () => (season?.most ?? 0) > 0; // the season has taken leaves
  const picturesIn = async () => { // the day may change meanwhile; without the picture of the bare trees all stand in summer green, and the day is asked for again (`day`)
    const [a] = await Promise.all([loadCards(app.pictures), fallen() && !winter && loadBare(app.pictures).then(bareIn, e => { wanted = null; missed(e); wearSeason(null); })]); return fallen() && !winter ? picturesIn() : a;
  };
  function cardsIn() {
    return coming ??= picturesIn().then(a => {
      const { rows } = a.meta; cards = { ...a, mat: cardMaterial(a.meta, a.maps, sun), depth: cardMaterial(a.meta, a.maps, sun, { depth: true }) };
      dressed = !!winter && (bare > 0 || fallen()); wear(dressed ? winter : cards); if (app.covered) ahead(a.maps); app.look.arrive([imp]).then(() => { stands = true; }); imp.visible = true; for (const t of known()) { t.row = rowOf(rows, t); ballOf(t); } stale = true;
      for (const of in farWaits) if (farWaits[of]) addFar(farWaits[of], of); update(true); onChange(true); return cards;
    }, e => { coming = null; failedCards = true; console.warn('tree cards:', e); onChange(false); cardFails++; if (!again) { again = true; due(e, cardFails).then(() => { again = false; cardsIn().catch(() => {}); }); } throw e; });
  }
  /** While the first view is still covered its largest pictures, those of the trees, go to the graphics chip: the first draw would stand still for them. */
  function ahead(maps) { for (const t of Object.values(maps)) app.renderer.initTexture(t); }
  let failedCards = false, stands = false, cardFails = 0, again = false; // stands: the shaders of the cards are built too; again: the next try has its time, for when no tile comes any more
  const ensureCards = () => { failedCards = false; cardsIn().catch(() => {}); };
  /** All cards in one look: the summer's, or the one that can lose its leaves. */
  function wear({ mat, depth }) {
    for (const o of [imp, ...farCards()]) { o.material = mat; o.customDepthMaterial = depth; }
    mat.needsUpdate = depth.needsUpdate = true; // the quality may have changed while they were not in the scene
  }

  // ---- the trees, by tile ----
  /** Every tree there is a record of, on the campus and in the place that is shown. */
  const known = () => [...tiles.values()].flatMap(e => e.trees).concat(guest ?? []);
  function place(t) { im4.compose(t.base, cq.setFromAxisAngle(up, t.yaw), cs.set(t.h * t.wide, t.h, t.h * t.wide)).toArray(t.m); ballOf(t); }
  /** The ball round the tree as it draws: the grown one is wider than the file's by up to three quarters. Before the cards are in nothing draws. */
  function ballOf(t) { const b = t.ball ??= new THREE.Sphere(), r = cards?.meta.rows[t.row]?.r; b.center.copy(t.base); b.center.y += t.h / 2; b.radius = r ? t.h * r * Math.max(1, t.wide) : t.rad * 1.3; }
  /** A record (trees-math.js treeRecord) as a tree that draws: one object, one shape of it, for as long as the page lives. */
  function admit(r) {
    const t = { ...r, green: r.colour, c: new THREE.Vector3(...r.c), s: new THREE.Vector3(...r.s), base: new THREE.Vector3(...r.base), from: r.from ?? null, m: new Float32Array(16), sheds: sheds(r.name), down: 0, row: cards ? rowOf(cards.meta.rows, r) : 0, crowd: 0, beside: null, form: null, d: 0, seen: -1, card: -1, inLeaf: 0, inWood: 0, toLeaf: 0, toWood: 0, stripped: 0 }; // from inLeaf on: growntrees.js put
    place(t); if (season) dressTree(t); return t;
  }
  /** Take the trees out of a tile's scene before look.js decorates it. */
  function prepare(root, listed = null) { found.set(root, takeTrees(root, listed)); }
  const entry = key => tiles.get(key) ?? (tiles.set(key, { trees: [], full: null, listed: false, known: false }), tiles.get(key));
  /** The trees of a tile that has come. One that its list showed already stays the very tree it was, as long as the two say the same of it. Whether they are other trees than those that stood. */
  function hand(e, recs) {
    const was = new Set(e.trees), at = new Map(), cell = (x, z) => `${Math.round(x)},${Math.round(z)}`; for (const t of e.trees) { const k = cell(t.base.x, t.base.z); at.has(k) ? at.get(k).push(t) : at.set(k, [t]); }
    e.trees = recs.map(r => {
      for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const t of at.get(cell(r.base[0] + i, r.base[2] + j)) ?? []) {
        if (t.kind === r.kind && Math.abs(t.h - r.h) < 0.3 && Math.abs(t.wide - r.wide) < 0.05 && Math.hypot(t.base.x - r.base[0], t.base.z - r.base[2]) < 0.5) return t;
      }
      return admit(r);
    });
    return !e.listed || e.trees.length !== was.size || e.trees.some(t => !was.has(t));
  }
  /** What crowdBook reckons a tree by. */
  const crownOf = t => [t.c.x, t.c.z, (t.s.x + t.s.z) / 2, t.c.y, t.base.y + t.h];
  let crowd = crowdBook(); // what the trees beside each one take from its light
  /** `come` are new, and the cards of `told` are to be written (layCards). */
  function lie(come, told) { for (const t of come) order.push(t); for (const t of told) news.add(t); }
  function relist() {
    const was = list, come = []; list = []; for (const e of tiles.values()) if (e.full || e.listed) for (const t of e.trees) list.push(t);
    const now = new Set(list), go = was.filter(t => !now.has(t));
    for (const t of list) if (!t.beside) { t.beside = crownOf(t); come.push(t); }
    const told = crowd.put(come, go); for (const t of go) { t.beside = null; t.card = -1; } if (go.length) stale = true; if (!guest) lie(come, told); // those of another place lie there now, and leave() lays all
    if (come.length || go.length) { came++; chart(LISTS_MS); grown?.renew(); for (const l of [come, go]) for (const t of l) app.look.throwsLater?.(t.ball.center, t.ball.radius); }
  }
  let charting = 0, charts = 0;
  /** The ground learns where the trees stand that are drawn now (viewer/tree-chart-math.js), counted beside the page `after` so many ms: trees that come close together share one count. */
  function chart(after = 0) {
    const mine = ++charts; clearTimeout(charting);
    charting = setTimeout(async () => {
      const spot = t => [t.c.x, t.c.z, (t.s.x + t.s.z) / 2], beside = shownWood()?.at ?? null, size = lite ? CHART.lite : CHART.full; // of the far trees the lite profile draws a share
      try { const made = await aside('chart', { trees: standing().map(spot), beside, size, all: !lite }); if (mine === charts) app.look.setChart?.(made); } catch (e) { console.warn('ground without its trees', e); }
    }, after);
  }
  /** `key` names the tile (its file), as in addLists. */
  function add(root, key) {
    ensureCards(); if (suns && !suns.length) suns = null;
    const e = entry(key); e.full = root; if (hand(e, found.get(root) ?? [])) relist(); e.known = true;
    root.updateMatrixWorld(true); litter?.again?.(standing(), [root]); // ground that was not there
    const beds = new Map(), low = [];
    root.traverse(o => {
      if (!o.isInstancedMesh || o.count < 2 || o.userData.treeLod) return;
      if ([].concat(o.material)[0]?.userData.leaf && /shrub/i.test(o.name) && tris(o.geometry) <= 4) low.push(o);
      if (!LOW_PLANT.test(o.name)) return;
      const k = `${o.parent.uuid}:${o.count}:${o.instanceMatrix.array.slice(12, 15)}`; // two kinds of plant under one parent can be equally many: their first places tell them apart
      if (beds.has(k)) beds.get(k).push(o); else beds.set(k, [o]);
    });
    for (const list of beds.values()) if (list.some(o => tris(o.geometry) > 4)) plants.add(list);
    for (const o of low) if (!o.userData.treeLod) shrubs.push(thinned(o));
    update(true);
  }
  /** The trees of tiles that need not be in memory: they stand from here on. `lists`: a tile's file -> its list (trees-math.js treeRows), as each level of a square has them. */
  function addLists(lists) {
    if (!lists) return; ensureCards(); let come = false;
    for (const [key, rows] of Object.entries(lists)) { const e = entry(key); if (e.listed) continue; e.listed = come = true; if (!e.known) e.trees = rowTrees(rows).map(admit); } // each level of a square brings them
    if (come) fresh ||= setTimeout(layLists, LISTS_MS);
  }
  /** The trees of the lists that came since the last layout take their places: all are laid out anew each time, so lists that come close together wait for each other. */
  function layLists() { if (fresh) { update(true); onChange(true); } }
  /** Forget what was drawn of a tile that was dropped from memory. The trees that its list shows stand on as they are. */
  function remove(root) {
    const under = o => { for (let p = o; p; p = p.parent) if (p === root) return true; return false; };
    shrubs = shrubs.filter(sh => !under(sh.o)); plants.remove(under);
    for (const [key, e] of tiles) if (e.full === root) { e.full = null; if (!e.listed) { tiles.delete(key); relist(); update(true); } }
  }

  // ---- another place instead of the campus (viewer/away.js) ----
  /**
   * The trees of the place in the scene `root` (prepare took them out of it) stand now, grown, lit and dressed as those of the campus, and none of the campus's.
   * Of the campus, tiles, lists and the day go on meanwhile and show when leave() brings it back.
   */
  function visit(roots) { guest = []; guestCrowd = crowdBook(); roots.forEach(settle); turn(); }
  /** More roots of that place: their trees stand with the others, which stay the very trees they were. Each root in a `piece(job)` of its own. */
  async function join(roots, piece = async job => job()) { for (const root of roots) await piece(() => settle(root)); await piece(() => { grown?.renew(); litter?.again?.(guest, roots); turn(false); }); } // renew: the new trees take light from meshes that stand
  let guestCrowd = null; // `crowd`, for the trees of that place
  function settle(root) { const come = (found.get(root) ?? []).map(t => admit(rootedIn(t))); for (const t of come) { t.beside = crownOf(t); guest.push(t); } lie(come, guestCrowd.put(come)); }
  /** The campus again; what was grown for the other place alone goes. */
  function leave() { guest = guestCrowd = null; grown?.keep(list); turn(); }
  /** `all`: other trees stand, not only more. */
  function turn(all = true) { came++; if (all) stale = true; chart(); showWoods(); ensureCards(); update(true); }

  const tris = geo => (geo.index ? geo.index.count : geo.attributes.position.count) / 3;
  // A shrub leaf-card batch and its thinned stand-in: one card in SHRUB_THIN, each grown by sqrt(SHRUB_THIN).
  function thinned(o) {
    const pick = thinPick(o.count, SHRUB_THIN), f = Math.sqrt(SHRUB_THIN);
    const t = new THREE.InstancedMesh(o.geometry, o.material, pick.length);
    const src = o.instanceMatrix.array, dst = t.instanceMatrix.array;
    pick.forEach((i, k) => { dst.set(src.subarray(i * 16, i * 16 + 16), k * 16); scaleLinear(dst, k * 16, f); });
    t.name = `${o.name}_thin`; t.castShadow = o.castShadow; t.receiveShadow = o.receiveShadow; t.visible = false;
    t.position.copy(o.position); t.quaternion.copy(o.quaternion); t.scale.copy(o.scale);
    t.userData.treeLod = true;
    o.parent.add(t); t.updateMatrixWorld(true); t.computeBoundingSphere();
    o.userData.treeLod = true; // out of look.js's size culling: drawn, thinned or hidden here
    o.computeBoundingBox();
    const box = o.boundingBox.clone().applyMatrix4(o.matrixWorld); return { o, t, box, ball: box.getBoundingSphere(new THREE.Sphere()) };
  }

  // ---- the meshes near the eye ----
  let grown = null, asked = null, unloaded = 0;
  /** Load what grows the trees (viewer/growntrees.js), once; scenery.js asks after the first view, the snow at once. A failed load is tried again with the next call. */
  function grow() {
    return asked ??= Promise.all([import(unloaded ? `${import.meta.resolve('./viewer/growntrees.js')}?${unloaded}` : './viewer/growntrees.js'), cardsIn()]).then(([m]) => {
      grown = m.createGrownTrees(app, fresh => { update(true); onChange(fresh); }); setGrown(); update(true); return grown;
    }).catch(e => { asked = null; unloaded++; throw e; });
  }
  function setGrown() { if (!grown) return; grown.set({ lite, bareNear: BARE_NEAR[lite ? 'low' : quality] }); grown.setBare(bare, cold); grown.setSeason(season?.reach ?? null, open); }
  /** The next frame: trees that go over from meshes to card or back, and shapes that have just grown, which come in over their cards. */
  function tick() {
    const n = grown?.tick(onCard); if (!n) return;
    if (told) upload(app.renderer, [pool.in], told); told = 0;
    if (n === 2) update(true);
    onChange(false);
  }
  let told = 0; // so many cards from the front hold all that tick() changed
  const onCard = t => { if (t.card >= 0) { pool.in.array[t.card * 3] = t.inLeaf; pool.in.array[t.card * 3 + 1] = t.inWood; told = Math.max(told, t.card + 1); } };

  // ---- without leaves ----
  /**
   * The share of the leaves that is down (weather.js), from 0 to 1 while the snow settles, and back; `on`: it is or will be white. The shaders drop the leaves; what
   * draws follows where the bare wood comes or goes, and in steps where the cards take over.
   */
  function setBare(k, on = k > 0) {
    if (k === bare && on === cold) return; const turned = (k > 0) !== (bare > 0); bare = k; cold = on; grown?.setBare(k, on);
    if (turned || Math.abs(k - picked) > 0.04 || (k === 1 && picked < 1)) { update(true); if (turned) onChange(true); }
  }
  const as = (o, material) => Object.assign(Object.create(o), { material });
  const warm = ({ mat, depth } = winter) => Promise.all([app.look.warm([as(imp, mat)]), app.look.warm([as(imp, depth)], true)]); // compiled before they draw: no still picture on the way
  /** Ready for a snow: the picture of the trees without leaves for the cards, and the wood of those in reach. Resolves with { warm(), busy }, for weather.js. */
  async function bareTrees() {
    cold = true; await Promise.all([bareIn(), grow()]); setGrown(); update(true); await warm(); update(true);
    for (const end = performance.now() + 20000; grown.busy && performance.now() < end;) await new Promise(f => setTimeout(f, 50)); // the leaves stay till the bare trees in reach are there: behind them these cost no picture
    return { warm, get busy() { return grown.busy; } };
  }
  /** Into the cards that can stand bare, or back into the summer's. */
  function dress(on) { if (on === dressed || (on && !winter)) return; dressed = on; wear(on ? winter : cards); }

  // ---- the season (viewer/season-math.js seasonAt) ----
  let season = null, wanted = null; // the day that is worn and the one asked for; null: summer
  let given = null, tried = null, waits = 0; // the day that setSeason was given last, which `wanted` leaves when its picture fails; the one that has had its second try; the second tries that are still to come
  let open = 1; // so much of the shade that crowns throw on each other is left: when the leaves are down a wood is open
  function dressTree(t) { const { down, colour, green = colour, turn } = season.of(t.name, hash2(t.base.x, t.base.z), hash2(t.base.z, t.base.x), t.green); t.down = t.sheds ? down : 0; t.colour = colour; t.leaf = green; t.turn = turn ?? null; }
  /**
   * The trees of a day (`S`), or null: as they are in summer. All change at once, from what is there: a tree near the eye whose leaves or bare wood has not grown is its card till then. The picture of the trees
   * without leaves may have to come first: the old day stays until it is in, and when it does not come. Then `day` is the old one still, so that scenery.js asks again with the
   * next step of the clock; a date that stands still has no next step, so each day is tried a second time from here (`missed`).
   */
  async function setSeason(S) {
    wanted = given = S;
    if (S?.most > 0 && cards && !winter) {
      try { await bareIn(); await warm(); } catch (e) { if (S !== wanted) return; wanted = season; missed(e); return; }
      if (S !== wanted) return; // another day was asked for meanwhile
    }
    wearSeason(S);
  }
  /** The picture of the trees without leaves did not come: one more try for the day it was asked for, when it is due (fetching.js), unless another day comes first. For a picture that is not there no time is set, so nothing waits for that try. */
  function missed(e) {
    console.warn('trees without leaves:', e); const S = given; if (!S || S === tried) return;
    const soon = e?.status === 404 ? 0 : 1; tried = S; waits += soon; due(e, 1).then(() => { waits -= soon; if (S === given && S !== wanted) setSeason(S); });
  }
  /** The campus's trees, the town's and the painted woods beyond, all in the same frame. */
  function wearSeason(S) {
    season = S; open = 1 - 0.8 * (S ? woodsBare(S.woods) : 0); stale = true;
    for (const t of known()) if (S) dressTree(t); else { t.down = 0; t.colour = t.leaf = t.green; t.turn = null; }
    grown?.setSeason(S?.reach ?? null, open); dressFar(); app.look.setWoods(S?.woods ?? woodsOn(null), S?.lawn ?? lawnOn(null)); update(true); onChange(true);
  }

  // ---- a pick of what draws ----
  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), way = new Float64Array(16);
  let view = null, wayMs = -Infinity, rate = [0, 0, 0]; // what the last pick looked at: { wide, at, fast, spare } (pick-math.js), null for a parallel camera; where the camera looked a moment ago (`way`), when, and how fast it turns
  /** The frustum of a pick: the picture's, opened wider to all sides, more the way the camera turns, and some metres round that. */
  function aim() {
    camera.updateMatrixWorld(); const o = openOf(camera.projectionMatrix.elements), n = camera.near; view = null; pv.copy(camera.projectionMatrix);
    if (o) { const wide = widen(o, rate); view = { wide, at: Float64Array.from(camera.matrixWorld.elements), fast: Math.hypot(...rate), spare: spareOf(nearest) }; pv.makePerspective(-wide.l * n, wide.r * n, wide.u * n, -wide.d * n, n, camera.far); }
    frustum.setFromProjectionMatrix(pv.multiply(camera.matrixWorldInverse)); if (view) for (const p of frustum.planes) p.constant += view.spare;
  }
  /**
   * The eye goes or turns (scenery.js, before each picture of a view that does): pick again at once when this picture could show something that the last pick left out, or
   * the eye has jumped; else at most every PICK_MS, once it has gone a metre or a fast turn is over. Returns whether it did.
   */
  function follow() {
    camera.updateMatrixWorld(); const now = performance.now(), at = camera.matrixWorld.elements, dt = now - wayMs, o = openOf(camera.projectionMatrix.elements), gone = eye ? eye.distanceTo(camera.position) : Infinity;
    rate = dt > 0 && dt < 500 ? turnOf(way, at).map(a => a / dt * 1000) : [0, 0, 0]; if (dt > 60) { way.set(at); wayMs = now; }
    const due = now - last >= PICK_MS && (gone > 1 || (view?.fast > 0.35 && Math.hypot(...rate) < view.fast / 2));
    if (!due && view && o && gone < jump && holds(view.wide, view.at, at, o, nearest, view.spare)) return false;
    update(true); return true;
  }
  let nearest = 0, jump = 0; // at the last pick: so far off was the nearest crown or bed of plants that a pick leaves out when it is not in view; metres to a place that has nothing to do with it
  let litter = null; // viewer/fallen-leaves.js, from the first day on which leaves lie (empty till it is in)
  /** The leaves that lie under the trees near the eye, on a day in fall without snow. */
  function layFallen() {
    const on = season?.day > 200 && season.most > 0 && !(bare > 0);
    if (on && !litter) { litter = {}; bring(n => (n ? import(`./viewer/fallen-leaves.js?${n}`) : import('./viewer/fallen-leaves.js'))).then(m => { litter = m.createFallenLeaves(scene, () => app.world, () => { layFallen(); onChange(false); }); layFallen(); onChange(false); }); }
    else if (on) litter.lay?.(standing(), season.day); else litter?.clear?.();
  }
  /** `force`: now, not PICK_MS after the last one. `still`: for one picture, so a tree that crosses the distance has its other side at once. */
  function update(force, still = false) {
    const now = performance.now(); if (!force && now - last < PICK_MS) return; last = now; pick++; if (force && fresh) { clearTimeout(fresh); fresh = 0; relist(); }
    if (still) rate = [0, 0, 0]; aim();
    const cp = camera.position, name = lite ? 'lite' : quality, leaf = swapBand(name), wood = swapBand(name, bare), reach = Math.max(leaf.at, swapBand(name, fallen() ? 1 : bare).at) + leaf.half + 30;
    const cut = still || !eye || eye.distanceTo(cp) > jump; jump = 15 + 0.35 * leaf.at; eye = (eye ?? new THREE.Vector3()).copy(cp); picked = bare; nearest = Infinity; // cut: a jump to another place, and no way there
    if (cards) {
      dress(bare > 0 || fallen()); grown?.begin({ leaf, wood });
      for (const t of standing()) {
        const d = t.d = t.base.distanceTo(cp), was = t.toLeaf + 2 * t.toWood;
        if (!grown || d >= reach) t.inLeaf = t.inWood = t.toLeaf = t.toWood = 0;
        else { // near the eye a tree is meshes whichever way the camera looks: they throw its shadow; those in the picture and a little past it are drawn
          const shown = frustum.intersectsSphere(t.ball); nearest = Math.min(nearest, t.ball.center.distanceTo(cp) - t.ball.radius);
          grown.ask(t, d, shown); grown.put(t, d, cut || t.seen !== pick - 1, shown); if (shown) t.seen = pick;
        }
        if (t.toLeaf + 2 * t.toWood !== was) app.look.throwsLater?.(t.ball.center, t.ball.radius); // the meshes' shadow is finer than the card's
      }
      layCards(cp, leaf.at); grown?.end(); layFallen(); told = 0; if (grown?.moving) onChange(false);
    }
    if (guest) return; // the campus's plants and shrubs are not in the picture
    nearest = Math.min(nearest, plants.update(cp, frustum));
    for (const sh of shrubs) { const d = sh.box.distanceToPoint(cp), near = d < SHRUB_REACH[quality]; if (sh.o.visible !== near) app.look.throwsLater?.(sh.ball.center, sh.ball.radius); sh.o.visible = near; sh.t.visible = !near && d < FAR; }
  }
  /** The meshes that throw the shadows of the trees and plants in `box`, the frustum of the shadow map, whichever way the camera looks (look.js setCasters). The cards throw their own. */
  const thrown = [];
  function castInto(box) { thrown.length = 0; grown?.cast(box, thrown); if (!guest) plants.cast(box, thrown); return thrown; }
  app.look.setCasters?.(castInto);

  // far-field trees from the laser scan: [x, y, z, crown radius, height] in three.js axes, always cards. One instanced
  // mesh per FAR_CELL ground cell (trees-math.js), each with its own bounding sphere, so the frustum skips the cells
  // out of view in the view and in the shadow map. Built once the pictures are in. The campus and another place have a list each (`woods`);
  // that of the place that is shown stands.
  const woods = { home: null, guest: null }, farWaits = { home: null, guest: null }; // each: { a, beside, group, at }, the list and the shapes that the cards of `group` show
  const shownWood = () => (guest ? woods.guest : woods.home), farCards = () => Object.values(woods).flatMap(w => w?.group.children ?? []);
  function showWoods() { if (woods.home) woods.home.group.visible = !guest; if (woods.guest) woods.guest.group.visible = !!guest; }
  const farYaw = i => (i * 2.399) % 6.283;
  /** `of`: whose trees they are, the campus's ('home') or those of the other place ('guest'). */
  function addFar(a, of = 'home') {
    if (!cards) { farWaits[of] = a; ensureCards(); return; }
    farWaits[of] = null; const { rows } = cards.meta, look = dressed ? winter : cards, old = woods[of]?.group;
    if (old) { scene.remove(old); for (const o of old.children) { o.geometry.dispose(); o.dispose(); } }
    const group = stillGroup('far_trees_cells'), base = new THREE.Vector3(), rgb = [0, 0, 0], kinds = farKinds(rows);
    const n5 = Math.floor(a.length / 5), beside = Array.from({ length: n5 }, (_, i) => {
      const [x, y, z, r, high] = a.subarray(i * 5, i * 5 + 5), seen = farShape(kinds, hash2(x, z), 2 * r * CROWN_FILL, high), shape = farRooted(seen, rows[seen.row], y); return { shape, beside: [x, z, r * CROWN_FILL, shape.y + 0.62 * shape.h, shape.y + shape.h], crowd: 0 };
    });
    crowdBook().put(beside);
    for (const [key, ids] of farCells(a)) {
      const n = ids.length, geo = cardGeometry(), row = new Float32Array(n * 2), green = new Float32Array(n * 3), mesh = new THREE.InstancedMesh(geo, look.mat, n);
      mesh.customDepthMaterial = look.depth; mesh.name = 'far_trees'; mesh.userData.cell = key; mesh.userData.treeCard = true; mesh.renderOrder = 3; mesh.onBeforeRender = readSun; mesh.castShadow = mesh.receiveShadow = true;
      mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
      ids.forEach((i, k) => {
        const [x, , z] = a.subarray(i * 5, i * 5 + 3), { row: sp, h, wide, y } = beside[i].shape, { name } = rows[sp];
        green.set(leafColour(name, hash2(z, x), hash2(x + 1, z), rgb), k * 3); row[k * 2] = sp; mesh.setMatrixAt(k, im4.compose(base.set(x, y, z), cq.setFromAxisAngle(up, farYaw(i)), cs.set(h * wide, h, h * wide)));
      });
      geo.setAttribute('cardSp', new THREE.InstancedBufferAttribute(row, 2)); geo.setAttribute('cardIn', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3));
      mesh.userData.stands = { green, crowd: Float32Array.from(ids, i => beside[i].crowd), at: Float32Array.from(ids.flatMap(i => [a[i * 5], a[i * 5 + 2]])) };
      mesh.computeBoundingSphere(); group.add(mesh);
    }
    woods[of] = { a, beside, group, at: Array.from({ length: n5 }, (_, i) => [a[i * 5], a[i * 5 + 2], a[i * 5 + 3] * CROWN_FILL]) };
    came++; dressFar(group.children); showWoods(); scene.add(group); chart(LISTS_MS);
  }
  /** The far trees of `list` on the day `S`, where they stand. */
  function dressFar(list = farCards(), S = season) {
    const { rows } = cards?.meta ?? {};
    for (const mesh of list) {
      const { green, crowd, at } = mesh.userData.stands, { cardSp, cardIn } = mesh.geometry.attributes, colour = mesh.instanceColor;
      for (let k = 0; k < mesh.count; k++) {
        const x = at[k * 2], z = at[k * 2 + 1], g = green.subarray(k * 3, k * 3 + 3), s = S ? S.of(rows[cardSp.array[k * 2]].name, hash2(x, z), hash2(z, x), [g[0], g[1], g[2]]) : null;
        colour.array.set(s?.colour ?? g, k * 3); cardIn.array[k * 3 + 2] = s?.down ?? 0; cardSp.array[k * 2 + 1] = crowd[k] * open;
      }
      upload(app.renderer, [colour, cardSp, cardIn], mesh.count);
    }
  }

  function setQuality(name) { quality = SHRUB_REACH[name] ? name : 'medium'; plants.setQuality(quality); setGrown(); update(true); }
  /** The lite profile (near trees to cards from 40 m on) or the full one. */
  function setLite(on) { if (lite !== !!on) chart(LISTS_MS); lite = !!on; setGrown(); update(true); }
  function reset() { tiles.clear(); list = []; guest = null; order = []; stale = true; crowd = crowdBook(); shrubs = []; plants.reset(); grown?.reset(); imp.count = 0; }
  /**
   * Crowns of the trees within `r` metres of (x, z): { c, s }, centre and half-size (THREE.Vector3, world metres,
   * shared: do not change them). The film keeps its eye-level shots clear of them (viewer/cinema.js).
   */
  /** The trunks near (x, z) that stop a walker (viewer/trunks-math.js), those of the far trees too. */
  function trunksNear(x, z, r) {
    const out = crownsNear(x, z, r).map(trunkOf); const wood = shownWood(); if (!wood) return out.filter(Boolean);
    const { a, beside } = wood, { rows } = cards.meta;
    for (let i = 0; i < beside.length; i++) if (Math.abs(a[i * 5] - x) <= r && Math.abs(a[i * 5 + 2] - z) <= r) {
      const { row, h, wide, y } = beside[i].shape, { name, age } = rows[row]; out.push(trunkOf({ name, age, h, wide, yaw: farYaw(i), base: { x: a[i * 5], y, z: a[i * 5 + 2] } }));
    }
    return out.filter(Boolean);
  }
  const crownsNear = (x, z, r) => standing().filter(({ c }) => Math.abs(c.x - x) <= r && Math.abs(c.z - z) <= r);

  return {
    prepare, load: ensureCards, add, addLists, layLists, remove, visit, join, leave, addFar, update, follow, tick, grow, setQuality, setLite, setBare, bareTrees, setSeason, reset, crownsNear, trunksNear, /** Counts up when trees come or go. */ get changes() { return came; },
    /** The day of the year that the trees wear or wait for; null: summer. */
    get day() { return wanted?.day ?? null; },
    /** The trees stand as they will: they wear the day that was asked for last, no second try for it is to come, and none near the eye still grows or goes over between card and meshes. Pictures and measurements wait for it. */
    get settled() { return season === wanted && !waits && !grown?.stats.waiting; },
    /** The cards' pictures are not on their way: in, so every tree is drawn, or their load failed. */
    get cardsSettled() { return stands || failedCards; },
    /** Trees that stand, cards (one for each, also where its meshes draw all of it), shrub batches thinned, and what has grown (growntrees.js). */
    get stats() { const all = standing(); return { trees: all.length, picks: pick, impostors: imp.count, down: all.reduce((a, t) => a + t.down, 0) / (all.length || 1), shrubsThinned: shrubs.filter(sh => sh.t.visible).length, plants: plants.stats, grown: grown?.stats ?? null }; },
  };
}
