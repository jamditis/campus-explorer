// Tree LOD: per-instance culling for instanced trees, two middle versions, and baked cards past a
// quality-set distance. Every instanced tree group (crown + trunk meshes sharing a parent and instance list) keeps
// its original matrices; each update writes the instances that are in view to the full meshes (near), to one of
// two middle versions (TREE_MID, TREE_FAR_MID: the same buffers with the thinnest bark left out, see
// viewer/treelod-math.js) or, out to FAR, to a camera-facing card: a picture of the same species' near tree, baked
// from the near meshes by tools/treebake/bake.mjs into viewer/treecards.webp, from the view angle nearest the eye.
// Trees that are plain meshes (a tree used once in a tile, or joined copies) get the same middle versions through
// their draw range. Shrub leaf-card batches draw one card in SHRUB_THIN, grown, past SHRUB_REACH. Bed plants have
// levels of their own (viewer/plants.js).
import * as THREE from 'three';
import { GROUND } from './viewer/weather-glsl.js';
import { SURFACE } from './viewer/weather-math.js';
import { farCells, LOW_PLANT, standIn, STAND_IN } from './viewer/trees-math.js';
import { createHold } from './viewer/hold.js';
import { createPlants } from './viewer/plants.js';
import { loadInto } from './viewer/bitmap.js';
import { borrowSpecies, cardTint, hash2 } from './viewer/treecards-math.js';
import {
  barkOrder, reorderIndex, thinPick, scaleLinear, treeBand,
  TREE_MID, TREE_FAR_MID, BARK_MIN_DIAMETER, BARK_SHARE, SHRUB_REACH, SHRUB_THIN, LITE_CARD, liteDraw,
} from './viewer/treelod-math.js';

const DIST = { low: 220, medium: 420, high: 700 };
const FAR = 2600;
// a land-cover tree's card is sized so its crown is this many times its LiDAR crown's width, so a wood closes from the
// air, and never taller than its LiDAR height (UNVERIFIED, by eye; no more pixels to fill than main's crowns on a phone)
const CROWN_FILL = 1.3;
const CACHE = 64; // reordered bark indices kept for meshes that recur across tiles at the same scale

// The lite profile's swap from a near tree's meshes to its card (LITE_CARD, viewer/treelod-math.js): x the middle of
// the band, y its half width; y 0 is off (the full profile, where the swap is far enough not to need it). Both draw
// across the band and share the pixels by one screen dither: the mesh keeps a pixel where the dither is at or over the
// card's share at that distance, the card where it is under, so together they fill the tree's pixels once.
const FADE = { value: new THREE.Vector2(LITE_CARD.at, 0) };
/** The longest time between two picks of what draws (`update`; viewer/scenery.js calls it as often while the eye moves). */
const PICK_MS = 250;
const FADE_GLSL = `uniform vec2 treeFade;
  float treeDither() { return fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))); }
  float treeFadeAt(float d) { return clamp((d - treeFade.x + treeFade.y) / (2.0 * treeFade.y), 0.0, 1.0); }`;
/**
 * A near tree material's side of the swap. Only an instance with `treeBase` w 1 (an instanced attribute trees.js puts on
 * the meshes of its tree groups) takes part; anything else drawn with the material (a shrub batch, a plain tree) reads
 * the default w 0 and is never cut. `treeBase` xyz is the trunk base in the mesh's own space, the point trees.js and the
 * card measure from (a quantized mesh's origin can lie metres from it).
 */
function fadeMesh(m) {
  if (m.userData.treeFade) return;
  m.userData.treeFade = true;
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.defaultAttributeValues = { ...m.defaultAttributeValues, treeBase: [0, 0, 0, 0] };
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r);
    sh.uniforms.treeFade = FADE;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 treeBase;\nvarying float vTreeFd;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        #ifdef USE_INSTANCING
          vTreeFd = treeBase.w > 0.5 ? distance((modelMatrix * instanceMatrix * vec4(treeBase.xyz, 1.0)).xyz, cameraPosition) : -1.0;
        #else
          vTreeFd = -1.0;
        #endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying float vTreeFd;\n${FADE_GLSL}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        if (vTreeFd >= 0.0 && treeFade.y > 0.0 && treeDither() < treeFadeAt(vTreeFd)) discard;`);
  };
  m.customProgramCacheKey = () => key + '_treeFade';
  m.needsUpdate = true;
}

/**
 * @param onChange called when work done in idle time changed what is drawn (middle versions became ready)
 */
/**
 * Make an instanced sphere material read as a tree crown from afar, with no more triangles: the light falls on
 * leafy clumps (the normal is bent by smooth noise in the crown's own space, different for every tree), the outline
 * is ragged (the clump noise cuts away the rim where the surface turns from the eye), the top and the sun side
 * are lighter than the shaded side, and the green is lifted and varied tree to tree, so the crowns stop reading as
 * dark balls. UNVERIFIED look, set by eye against the full trees.
 */
export function crownLook(m) {
  m.onBeforeCompile = sh => {
    sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.crown) };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vCrP;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vCrP = position * 2.6;
        #ifdef USE_INSTANCING
          vCrP += instanceMatrix[3].xyz * 0.37; // a seed per tree
        #endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vCrP;
        vec3 crClump(vec3 p) { return sin(p.yzx * 1.7 + sin(p.zxy * 2.3)); }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        vec3 crG = crClump(vCrP);
        float crFace = abs(dot(normal, normalize(vViewPosition)));
        if (crFace < 0.42 && 0.5 + 0.5 * crG.x * crG.y > crFace * 2.1 + 0.22) discard; // a ragged rim
        // bent toward the eye at the rim, so the leaves there are lit as the crown's side and not as its edge
        normal = normalize(normal + 0.5 * mat3(viewMatrix) * (crG * vec3(1.0, 0.6, 1.0)) + (1.0 - crFace) * 0.6 * normalize(vViewPosition));
        float crUp = (vec4(normal, 0.0) * viewMatrix).y; // the bent normal in the world: up is the sky side
        diffuseColor.rgb *= 1.25 * (0.92 + 0.16 * crG.z) * (0.82 + 0.3 * max(crUp, 0.0)) * (1.0 + 0.25 * (1.0 - crFace));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.14, 0.12) * (0.8 + 0.4 * crG.z), 0.8 * wxGround.w); // leafless`);
  };
  m.customProgramCacheKey = () => 'crownLook';
  m.needsUpdate = true;
  return m;
}

/**
 * The material of the far-tree cards. Each instance's matrix holds the tree's base (translation), its height (scale)
 * and its turn about the vertical (rotation); `cardSp` its species, the atlas row. The vertex shader stands a square
 * card at the tree's middle, facing the eye, and picks the baked picture whose view is nearest; the fragment shader
 * lights it with the baked normals, which lie in the card's own axes, so the sun and shade of the scene fall on it as
 * on the near tree. The shadow pass runs the same sums from the light: the card then shows the tree as the sun sees it.
 */
function cardMaterial(meta, maps, sun, depth = false, fade = false) {
  const n = meta.species.length, el = meta.el;
  const m = depth
    ? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: maps.albedo, alphaTest: 0.3, side: THREE.DoubleSide })
    : new THREE.MeshStandardMaterial({ map: maps.albedo, alphaTest: 0.3, roughness: 0.92, envMapIntensity: 0.25, side: THREE.DoubleSide });
  m.onBeforeCompile = sh => {
    sh.uniforms.cardSpecies = { value: meta.species.map(s => new THREE.Vector3(s.r, s.yaw0, /Pine|Spruce/.test(s.name) ? 0 : 1)) }; // z: sheds its leaves in snow
    if (depth) sh.uniforms.wxGround = GROUND; else sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.crown) };
    sh.uniforms.cardN = { value: maps.normal };
    sh.uniforms.cardSun = sun;
    if (fade) sh.uniforms.treeFade = FADE;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute float cardSp;
        uniform vec3 cardSpecies[${n}]; varying float vCardFalls;
        uniform vec3 cardSun;
        varying vec2 vCardUv;${fade ? '\nattribute float cardFade; varying float vCardFd;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        mat4 cardM = modelMatrix * instanceMatrix;${fade ? '\nvCardFd = cardFade > 0.5 ? distance(cardM[3].xyz, cameraPosition) : -1.0;' : ''}
        vec3 cardX = cardM[0].xyz; float cardH = length(cardM[1].xyz), cardWf = length(cardX) / cardH; // across: the tree's own proportion
        vec3 cardS = cardSpecies[int(cardSp + 0.5)]; vCardFalls = cardS.z;
        vec3 cardC = cardM[3].xyz + vec3(0.0, 0.5 * cardH, 0.0);
        vec3 cardR = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 cardU = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        vec3 cardZ = vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
        vec3 cardEye = -(mat3(cardR, cardU, cardZ) * viewMatrix[3].xyz);
        vec3 cardTo = projectionMatrix[3][3] > 0.5 ? cardZ : normalize(cardEye - cardC); // a light's view is parallel
        float cardEl = degrees(asin(clamp(cardTo.y, -1.0, 1.0)));
        float cardJ = ${el.map((e, i) => i ? `step(${((e + el[i - 1]) / 2).toFixed(1)}, cardEl)` : '0.0').join(' + ')};
        float cardStep = 6.2831853 / ${meta.az.toFixed(1)};
        float cardK = mod(floor((atan(cardTo.x, cardTo.z) - (atan(-cardX.z, cardX.x) - cardS.y)) / cardStep + 0.5), ${meta.az.toFixed(1)});
        vec2 cardF = position.xy * 0.5 + 0.5;
        vCardUv = vec2((cardJ * ${meta.az.toFixed(1)} + cardK + cardF.x) / ${meta.grid[0].toFixed(1)}, 1.0 - (cardSp + 1.0 - cardF.y) / ${meta.grid[1].toFixed(1)});
        vec3 cardW = cardC + (cardR * position.x * cardWf + cardU * position.y) * cardS.x * cardH;`)
      .replace('#include <project_vertex>', `vec4 mvPosition = viewMatrix * vec4(cardW, 1.0);
        gl_Position = projectionMatrix * mvPosition;`)
      .replace('#include <worldpos_vertex>', depth ? 'vec4 worldPosition = vec4(cardW, 1.0);'
        // the shadow map holds each card facing the sun at its tree's middle, so the card the eye sees crosses it
        // there: its shadow is looked up one crown radius toward the sun, in front of its own shadow card, so its
        // lower half is not shaded along that line. Other shadows on it move as little.
        : 'vec4 worldPosition = vec4(cardW + cardSun * cardS.x * cardH, 1.0);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        #define WX_LEAF
        ${depth ? 'uniform vec4 wxGround;' : ''}
        varying vec2 vCardUv; varying float vCardFalls;
        uniform sampler2D cardN;${fade ? `\nvarying float vCardFd;\n${FADE_GLSL}` : ''}`)
      .replace('#include <map_fragment>', (fade ? 'if (vCardFd >= 0.0 && treeFade.y > 0.0 && treeDither() >= treeFadeAt(vCardFd)) discard;\n' : '')
        + `diffuseColor *= texture2D(map, vCardUv);
        if (wxGround.w > 0.0 && vCardFalls > 0.5) { // leafless: more than half the picture's pixels go, the rest turns the colour of twigs
          if (fract(sin(dot(floor(vCardUv * vec2(${(meta.grid[0] * meta.frame).toFixed(1)}, ${(meta.grid[1] * meta.frame).toFixed(1)})), vec2(12.9898, 78.233))) * 43758.5453) < 0.55 * wxGround.w) discard;
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.14, 0.12) * (0.6 + 4.0 * dot(diffuseColor.rgb, vec3(0.3333))), wxGround.w);
        }`);
    // no sheen: look.js leafLight cuts the near leaves' specular the same way
    if (!depth) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        reflectedLight.directSpecular *= 0.1; reflectedLight.indirectSpecular *= 0.3;`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        // the baked normal (the leaves' own, turned to the eye as a double-sided leaf is) lies in the card's axes,
        // which are the view's; bent up as far as look.js bends the near leaves (LEAF_UP), so a card in back light
        // takes the sun as its mesh does
        normal = normalize(mix(texture2D(cardN, vCardUv).xyz * 2.0 - 1.0, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), 0.65));`);
  };
  m.customProgramCacheKey = () => `treeCard${depth ? 'D' : ''}${fade ? 'F' : ''}${n}`;
  return m;
}

/** One card: a 2 x 2 square in x and y; bounds that hold the card of a tree of height 1 based at the origin. */
function cardGeometry() {
  const g = new THREE.PlaneGeometry(2, 2);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 1.7);
  g.boundingBox = new THREE.Box3(new THREE.Vector3(-1.7, -1.2, -1.7), new THREE.Vector3(1.7, 2.2, 1.7));
  return g;
}

/** Atlas, normals and frame list, loaded once; a failed load is forgotten, so the next call tries again. */
let cardAssets = null;
function loadCards() {
  if (cardAssets) return cardAssets;
  const url = f => new URL(`./viewer/${f}`, import.meta.url).href, tex = f => loadInto(new THREE.Texture(), url(f));
  cardAssets = Promise.all([fetch(url('treecards.json')).then(r => r.json()), tex('treecards.webp'), tex('treecards-n.webp')])
    .then(([meta, albedo, normal]) => {
      albedo.colorSpace = THREE.SRGBColorSpace; albedo.anisotropy = 4;
      normal.colorSpace = THREE.NoColorSpace;
      return { meta, maps: { albedo, normal } };
    })
    .catch(e => { cardAssets = null; throw e; });
  return cardAssets;
}

export function createTrees(scene, camera, onChange = () => {}, hold = createHold()) {
  let groups = [], plains = [], shrubs = [], last = 0, eye = null; // eye: where the camera was at the last update
  let dist = DIST.medium, mid = TREE_MID.medium, farMid = TREE_FAR_MID.medium, reach = SHRUB_REACH.medium;
  let lite = false; // the lite profile: near trees swap to cards at LITE_CARD.at
  const plants = createPlants(THREE, fn => later(fn));
  const cap = 30000;
  // the far versions of the near trees and the stand-ins of tiles not in memory: one instanced mesh of cards
  const cardGeo = cardGeometry();
  const impSp = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); impSp.setUsage(THREE.DynamicDrawUsage);
  // cardFade: 1 for the card of a near tree that shares its pixels with the tree's meshes (lite), 0 for a stand-in
  const impFd = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); impFd.setUsage(THREE.DynamicDrawUsage);
  const impGeo = cardGeo.clone(); impGeo.setAttribute('cardSp', impSp); impGeo.setAttribute('cardFade', impFd);
  const imp = new THREE.InstancedMesh(impGeo, new THREE.MeshBasicMaterial({ visible: false }), cap);
  imp.count = 0; imp.frustumCulled = false; imp.castShadow = true; imp.receiveShadow = true; imp.name = 'tree_impostors';
  imp.setColorAt(0, new THREE.Color()); imp.visible = false; imp.userData.treeCard = true; imp.onBeforeRender = readSun; scene.add(imp);
  // { meta, maps, mat, depth } once the atlas is in. Until then a near tree past the swap draws its second middle
  // version, and stand-ins and far trees wait; a failed load is tried again when a tile or a tree list arrives.
  let cards = null, loading = false;
  // the direction toward the shadow-casting sun, world axes, read before each card mesh is drawn (look.js moves it)
  const sun = { value: new THREE.Vector3(0, 1, 0) }, sp1 = new THREE.Vector3(), sp2 = new THREE.Vector3();
  let suns = null; // the scene's directional lights, found once (again after a new tile, if none were found)
  function readSun() {
    if (!suns) { suns = []; scene.traverse(o => { if (o.isDirectionalLight) suns.push(o); }); }
    const l = suns.find(o => o.castShadow); // shadows off: nothing to look up
    if (l) sun.value.subVectors(l.getWorldPosition(sp1), l.target.getWorldPosition(sp2)).normalize();
  }
  function ensureCards() {
    if (cards || loading) return;
    loading = true;
    hold.run(() => loadCards().then(ready, e => { loading = false; console.warn('tree cards:', e); onChange(); }));
  }
  ensureCards();
  function ready(a) {
    loading = false;
    cards = { ...a, mat: cardMaterial(a.meta, a.maps, sun), depth: cardMaterial(a.meta, a.maps, sun, true) };
    imp.material = cardMaterial(a.meta, a.maps, sun, false, true); imp.customDepthMaterial = cards.depth; imp.visible = true;
    for (const g of groups) g.sp = speciesOf(g);
    for (const gh of ghosts.values()) for (const t of gh.trees) t.sp = borrowed(t);
    if (farPending) addFar(farPending);
    update(true); onChange();
  }
  // a group's species is in its mesh names (Tree_<Species>_LOD1...); one the atlas lacks borrows by shape
  function speciesOf(g) {
    const name = g.list.map(o => /^Tree_([A-Za-z]+?)_LOD/.exec(o.name)?.[1]).find(Boolean);
    const i = cards.meta.species.findIndex(s => s.name === name);
    return i >= 0 ? i : borrowed(g.imps[0]);
  }
  const borrowed = t => borrowSpecies(cards.meta.species, hash2(t.base.x, t.base.z));
  const cq = new THREE.Quaternion(), cs = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), tint = new THREE.Color();
  // card i of `mesh` for tree `t` (base, h, yaw, sp; s, its crown's half-size, or w, its width against its species'
  // picture), tinted by its position (cardTint). A tree drawn narrower or wider than its prototype (a non-uniform
  // instance scale) gets a card as much narrower or wider, so it keeps its outline when it swaps.
  function setCard(mesh, i, t, spAttr, fd = 0) {
    const w = t.w ?? Math.min(2.5, Math.max(0.4, 2 * Math.max(t.s.x, t.s.z) / 0.95 / t.h / cards.meta.species[t.sp].width));
    cq.setFromAxisAngle(up, t.yaw); cs.set(t.h * w, t.h, t.h * w);
    im4.compose(t.base, cq, cs); mesh.setMatrixAt(i, im4);
    mesh.setColorAt(i, tint.setRGB(...cardTint(hash2(t.base.z, t.base.x), hash2(t.base.x + 1, t.base.z))));
    spAttr.array[i] = t.sp;
    if (mesh === imp) impFd.array[i] = fd;
  }

  function add(root) {
    ensureCards();
    if (suns && !suns.length) suns = null;
    root.updateMatrixWorld(true);
    const byKey = new Map();
    root.traverse(o => {
      if (!o.isInstancedMesh || o.count < 2 || o.userData.treeLod) return;
      // two kinds of plant under one parent can be equally many: their first places tell them apart
      const k = `${o.parent.uuid}:${o.count}${LOW_PLANT.test(o.name) ? `:${o.instanceMatrix.array.slice(12, 15)}` : ''}`;
      if (!byKey.has(k)) byKey.set(k, []);
      byKey.get(k).push(o);
    });
    const m4 = new THREE.Matrix4(), p = new THREE.Vector3(), s = new THREE.Vector3(), q = new THREE.Quaternion(), rec = new Float32Array(STAND_IN);
    for (const list of byKey.values()) {
      // whole trees only: a group needs leaf crowns AND a trunk/branch mesh; instanced shrub leaf cards
      // (Leaf_Shrub_*, one card per instance) and bed plants with their blossoms stay outside the tree LOD
      const crowns = list.filter(o => [].concat(o.material)[0]?.userData.leaf);
      if (list.some(o => LOW_PLANT.test(o.name))) { if (list.some(o => tris(o.geometry) > 4)) plants.add(list); continue; }
      if (!crowns.length || crowns.length === list.length) continue;
      const a = list[0], n = a.count;
      // local crown box (all leaf meshes) and full tree box, in instance space
      const cb = new THREE.Box3(), tb = new THREE.Box3();
      for (const o of list) {
        if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
        tb.union(o.geometry.boundingBox);
        if (crowns.includes(o)) cb.union(o.geometry.boundingBox);
      }
      const pos = new Float32Array(n * 3), rad = new Float32Array(n), imps = [], mats = list.map(o => o.instanceMatrix.array.slice());
      const cc = cb.getCenter(new THREE.Vector3()), cs = cb.getSize(new THREE.Vector3());
      let smax = 0; // the largest instance scale: no instance loses a branch thicker than BARK_MIN_DIAMETER
      for (let i = 0; i < n; i++) {
        a.getMatrixAt(i, m4); m4.premultiply(a.matrixWorld);
        p.copy(cc).applyMatrix4(m4); pos.set([p.x, p.y, p.z], i * 3);
        m4.decompose(new THREE.Vector3(), q, s);
        smax = Math.max(smax, Math.abs(s.x), Math.abs(s.y), Math.abs(s.z));
        const base = new THREE.Vector3(cc.x, tb.min.y, cc.z).applyMatrix4(m4);
        rec.set([p.x, p.y, p.z, cs.x * s.x / 2, cs.y * s.y / 2, cs.z * s.z / 2, base.x, base.y, base.z, (tb.max.y - tb.min.y) * s.y / 2, 0, 0, 0]); // no colour: the card has its own
        const t = toImp(standIn(rec)); rad[i] = t.rad; t.yaw = Math.atan2(-m4.elements[2], m4.elements[0]); imps.push(t);
      }
      for (const o of list) {
        o.userData.treeLod = true; o.frustumCulled = false;
        // the trunk base (as t.base below) for every instance: the same point in the mesh's space
        const tbA = new Float32Array(n * 4); for (let i = 0; i < n; i++) tbA.set([cc.x, tb.min.y, cc.z, 1], i * 4);
        o.geometry.setAttribute('treeBase', new THREE.InstancedBufferAttribute(tbA, 4));
        for (const m of [].concat(o.material)) fadeMesh(m);
      }
      const g = { list, n, pos, rad, mats, imps, mids: null, sp: 0 };
      if (cards) g.sp = speciesOf(g);
      groups.push(g);
      // the middle versions are built in idle time; until then the full meshes draw in their place
      later(() => { if (groups.includes(g)) g.mids = middles(list, smax); });
    }
    root.traverse(o => {
      if (!o.isMesh || o.userData.treeLod) return;
      const m = [].concat(o.material)[0];
      if (o.isInstancedMesh) {
        if (o.count >= 2 && m?.userData.leaf && /shrub/i.test(o.name) && tris(o.geometry) <= 4) shrubs.push(thinned(o));
        return;
      }
      // a plain tree's bark (a tree used once in its tile, or copies joined into one mesh)
      if (!/^Tree_/.test(o.name) || m?.userData.leaf || !o.geometry.index) return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      const scale = o.matrixWorld.getMaxScaleOnAxis();
      const t = { o, c: o.geometry.boundingSphere.center.clone().applyMatrix4(o.matrixWorld), r: o.geometry.boundingSphere.radius * scale, kept: null };
      plains.push(t);
      later(() => {
        if (!plains.includes(t)) return;
        t.kept = ordered(o.geometry, scale);
        o.geometry.boundsTree = null; // collision: a BVH built on the old triangle order is built again when a ray needs it
      });
    });
    update(true);
  }

  let bare = false;
  /** Leafless (weather.js, once the snow lies): the leaves that fall are not drawn. The branches are meshes of their own and stay. */
  function setBare(on) { if (on !== bare) { bare = on; update(true); } }

  const tris = geo => (geo.index ? geo.index.count : geo.attributes.position.count) / 3;
  // Reorder a bark geometry's triangles for its middle versions (viewer/treelod-math.js), once per geometry; the
  // same mesh in another tile (same counts, same first vertex, same scale) reuses the reordered index.
  const cache = new Map();
  function ordered(geo, scale) {
    if (geo.userData.barkKept) return geo.userData.barkKept;
    const pos = geo.attributes.position, idx = geo.index;
    let kept = [tris(geo), tris(geo)];
    if (pos && idx && pos.count) {
      const key = `${idx.count}:${pos.count}:${pos.getX(0)}:${pos.getY(0)}:${pos.getZ(0)}:${scale.toFixed(2)}`;
      let hit = cache.get(key);
      if (!hit) {
        // as the GPU sees them: quantized (normalized, often interleaved) positions read back as floats
        const a = new Float32Array(pos.count * 3);
        for (let i = 0; i < pos.count; i++) { a[i * 3] = pos.getX(i); a[i * 3 + 1] = pos.getY(i); a[i * 3 + 2] = pos.getZ(i); }
        const r = barkOrder(a, idx.array, { minDiameter: BARK_MIN_DIAMETER, scale, shares: [BARK_SHARE.near, BARK_SHARE.far] });
        hit = { index: reorderIndex(idx.array, r.order), kept: r.kept };
        cache.set(key, hit);
        if (cache.size > CACHE) cache.delete(cache.keys().next().value);
      }
      idx.array.set(hit.index); idx.needsUpdate = true; // in place: the same GPU buffer, now in the new order
      kept = hit.kept;
    }
    geo.userData.barkKept = kept;
    return kept;
  }
  // The two middle versions of an instanced tree group: for each of its meshes an instanced mesh beside it on the
  // same geometry buffers, the bark drawn over a shorter range, the leaves whole.
  function middles(list, smax) {
    return [0, 1].map(b => list.map(o => {
      const leaf = [].concat(o.material)[0]?.userData.leaf;
      let geo = o.geometry;
      if (!leaf) {
        const kept = ordered(o.geometry, smax * o.matrixWorld.getMaxScaleOnAxis());
        geo = new THREE.BufferGeometry();
        for (const [k, v] of Object.entries(o.geometry.attributes)) geo.setAttribute(k, v);
        geo.setIndex(o.geometry.index); geo.setDrawRange(0, kept[b] * 3);
        geo.boundingBox = o.geometry.boundingBox; geo.boundingSphere = o.geometry.boundingSphere;
      }
      const m = new THREE.InstancedMesh(geo, o.material, o.instanceMatrix.count);
      m.name = `${o.name}_mid${b + 1}`; m.count = 0; m.visible = false; m.frustumCulled = false;
      m.castShadow = o.castShadow; m.receiveShadow = o.receiveShadow;
      m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale);
      m.userData.treeLod = true;
      o.parent.add(m); m.updateMatrixWorld(true);
      return m;
    }));
  }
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
    return { o, t, box: o.boundingBox.clone().applyMatrix4(o.matrixWorld) };
  }

  // work for idle time, a piece per slice; the view is refreshed once the queue is empty
  const queue = []; let pumping = false;
  const idle = fn => (globalThis.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1000 }) : setTimeout(() => fn(null), 16));
  function later(fn) { queue.push(fn); if (!pumping) { pumping = true; idle(pump); } }
  function pump(deadline) {
    const t0 = performance.now();
    // at least one piece per call: a busy page gives idle callbacks no time left once their timeout passes
    if (queue.length) do queue.shift()();
    while (queue.length &&(deadline ? deadline.timeRemaining() > 2 : performance.now() - t0 < 8));
    if (queue.length) { idle(pump); return; }
    pumping = false; update(true); onChange();
  }

  // a stand-in's card: its base, height and a turn from its position (the record keeps no turn)
  const toImp = t => ({ c: new THREE.Vector3(...t.c), s: new THREE.Vector3(...t.s), base: new THREE.Vector3(...t.base), trunkH: t.trunkH, h: t.h, rad: t.rad, yaw: hash2(t.base[0], t.base[2]) * 6.283, sp: 0 });
  // Stand-ins for the instanced trees of a tile that is not in memory (lite profile), from its far version's
  // `trees` records (viewer/trees-math.js STAND_IN): drawn as impostors at any distance while `on`.
  const ghosts = new Map();
  function addPoints(key, a, on) {
    ensureCards();
    const trees = []; for (let i = 0; i < Math.floor(a.length / STAND_IN); i++) { const t = toImp(standIn(a, i)); if (cards) t.sp = borrowed(t); trees.push(t); }
    ghosts.set(key, { trees, on }); update(true);
  }
  function showPoints(key, on) { const g = ghosts.get(key); if (g && g.on !== on) { g.on = on; update(true); } }
  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), sph = new THREE.Sphere(), v = new THREE.Vector3();
  const im4 = new THREE.Matrix4();
  function update(force) {
    const now = performance.now(); if (!force && now - last < PICK_MS) return; const dt = now - last; last = now;
    camera.updateMatrixWorld(); pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); frustum.setFromProjectionMatrix(pv);
    const cp = camera.position; let ni = 0;
    const thin = bare ? Infinity : farMid; // a bare tree is its twigs: never the version without them
    // how far the eye can go before the next pick, at the speed it went since the last one (liteDraw)
    const ahead = eye && dt > 0 ? eye.distanceTo(cp) / dt * PICK_MS : 0; eye = (eye ?? new THREE.Vector3()).copy(cp);
    FADE.value.y = lite && cards ? LITE_CARD.half : 0; // no cards yet: the meshes draw whole; showAll turns it off
    for (const g of groups) {
      const k = [0, 0, 0], lists = g.mids ? [g.list, ...g.mids] : [g.list];
      for (let i = 0; i < g.n; i++) {
        sph.center.set(g.pos[i * 3], g.pos[i * 3 + 1], g.pos[i * 3 + 2]); sph.radius = g.rad[i] * 1.3;
        const d = sph.center.distanceTo(cp);
        if (d > FAR || !frustum.intersectsSphere(sph)) continue;
        const put = b => {
          const list = lists[g.mids ? b : 0], kb = g.mids ? b : 0;
          for (let j = 0; j < list.length; j++) list[j].instanceMatrix.array.set(g.mats[j].subarray(i * 16, i * 16 + 16), k[kb] * 16);
          k[kb]++;
        };
        if (lite && cards) {
          // by the trunk base, as the shaders measure; both across the dithered band
          const db = g.imps[i].base.distanceTo(cp), w = liteDraw(db, LITE_CARD, ahead);
          if (w.mesh) put(treeBand(db, mid, thin, Infinity));
          if (w.card && ni < cap) { const t = g.imps[i]; t.sp = g.sp; setCard(imp, ni++, t, impSp, 1); }
          continue;
        }
        const band = cards ? treeBand(d, mid, thin, dist) : Math.min(2, treeBand(d, mid, thin, dist));
        if (band < 3) put(band);
        else if (ni < cap) {
          const t = g.imps[i]; t.sp = g.sp;
          setCard(imp, ni++, t, impSp);
        }
      }
      lists.forEach((list, b) => { for (const o of list) { o.count = k[b]; o.instanceMatrix.needsUpdate = true; o.visible = k[b] > 0 && !(bare && [].concat(o.material)[0]?.userData.falls); } });
    }
    // the stand-ins of tiles not in memory are cards only: none drawn until the atlas is in (their records wait)
    if (cards) for (const gh of ghosts.values()) {
      if (!gh.on) continue;
      for (const t of gh.trees) {
        sph.center.copy(t.c); sph.radius = t.rad * 1.3;
        const d = sph.center.distanceTo(cp);
        if (d > FAR || ni >= cap || !frustum.intersectsSphere(sph)) continue;
        setCard(imp, ni++, t, impSp);
      }
    }
    for (const t of plains) {
      if (!t.kept) continue;
      const band = treeBand(Math.max(0, t.c.distanceTo(cp) - t.r), mid, thin, Infinity);
      t.o.geometry.setDrawRange(0, band ? t.kept[band - 1] * 3 : Infinity);
    }
    plants.update(cp, frustum, bare);
    for (const sh of shrubs) {
      const d = sh.box.distanceToPoint(cp);
      sh.o.visible = d < reach; sh.t.visible = d >= reach && d < FAR;
    }
    imp.count = ni;
    imp.instanceMatrix.needsUpdate = true; if (imp.instanceColor) imp.instanceColor.needsUpdate = true; impSp.needsUpdate = true; impFd.needsUpdate = true;
  }
  // far-field trees from land cover: [x, y, z, crown radius, height] in three.js axes, always cards. One instanced
  // mesh per FAR_CELL ground cell (trees-math.js), each with its own bounding sphere, so the frustum skips the cells
  // out of view in the view and in the shadow map. Built once the atlas is in.
  let far = null, farPending = null;
  function addFar(a) {
    if (!cards) { farPending = a; ensureCards(); return; }
    farPending = null;
    if (far) { scene.remove(far); for (const o of far.children) { o.geometry.dispose(); o.dispose(); } }
    far = new THREE.Group(); far.name = 'far_trees_cells';
    const t = { base: new THREE.Vector3(), h: 0, w: 1, yaw: 0, sp: 0 }; // sized to its LiDAR crown already
    for (const [key, ids] of farCells(a)) {
      const geo = cardGeo.clone(), sp = new THREE.InstancedBufferAttribute(new Float32Array(ids.length), 1);
      geo.setAttribute('cardSp', sp);
      const mesh = new THREE.InstancedMesh(geo, cards.mat, ids.length);
      mesh.customDepthMaterial = cards.depth;
      mesh.name = 'far_trees'; mesh.userData.cell = key; mesh.userData.treeCard = true; mesh.onBeforeRender = readSun; mesh.castShadow = true; mesh.receiveShadow = true;
      ids.forEach((i, k) => {
        const x = a[i * 5], y = a[i * 5 + 1], z = a[i * 5 + 2], r = a[i * 5 + 3], h = a[i * 5 + 4];
        t.sp = borrowSpecies(cards.meta.species, hash2(x, z));
        t.base.set(x, y, z); t.h = Math.min(h, 2 * r * CROWN_FILL / cards.meta.species[t.sp].width); t.yaw = (i * 2.399) % 6.283;
        setCard(mesh, k, t, sp);
      });
      mesh.computeBoundingSphere();
      far.add(mesh);
    }
    scene.add(far);
  }
  /** Draw every tree in full, whatever the camera sees (for a picture from another camera). `update(true)` undoes it. */
  function showAll() {
    FADE.value.y = 0; // every tree whole, whatever its distance from the other camera
    plants.showAll();
    for (const g of groups) {
      g.list.forEach((o, j) => { o.instanceMatrix.array.set(g.mats[j]); o.count = g.n; o.instanceMatrix.needsUpdate = true; o.visible = true; });
      for (const list of g.mids || []) for (const o of list) { o.count = 0; o.visible = false; }
    }
    // the stand-ins of tiles not in memory, all of them (no culling for another camera)
    let ni = 0;
    if (cards) for (const gh of ghosts.values()) if (gh.on) for (const t of gh.trees) {
      if (ni >= cap) break;
      setCard(imp, ni++, t, impSp);
    }
    imp.count = ni; imp.instanceMatrix.needsUpdate = true; if (imp.instanceColor) imp.instanceColor.needsUpdate = true; impSp.needsUpdate = true; impFd.needsUpdate = true;
  }
  /** Forget the trees of a tile that was dropped from memory. */
  function remove(root) {
    const under = o => { for (let p = o; p; p = p.parent) if (p === root) return true; return false; };
    const n = groups.length; groups = groups.filter(g => !under(g.list[0]));
    plains = plains.filter(t => !under(t.o)); shrubs = shrubs.filter(sh => !under(sh.o)); plants.remove(under);
    if (groups.length !== n) update(true);
  }
  /**
   * Lower trees whose trunk base hangs over the ground. `gapAt(base, group)` returns how far the base is above
   * the ground under it, or 0 to leave the tree alone. Returns how many trees moved.
   */
  function settle(gapAt) {
    const sc = new THREE.Vector3(); let moved = 0;
    for (const g of groups) {
      const sy = sc.setFromMatrixScale(g.list[0].matrixWorld).y || 1;
      for (let i = 0; i < g.n; i++) {
        const t = g.imps[i], gap = gapAt(t.base, g);
        if (!(gap > 0)) continue;
        for (const m of g.mats) m[i * 16 + 13] -= gap / sy; // the instance's own translation, in the mesh's space
        g.pos[i * 3 + 1] -= gap; t.c.y -= gap; t.base.y -= gap; moved++;
      }
    }
    if (moved) update(true);
    return moved;
  }
  function setQuality(name) {
    const q = DIST[name] ? name : 'medium';
    dist = DIST[q]; mid = TREE_MID[q]; farMid = TREE_FAR_MID[q]; reach = SHRUB_REACH[q]; plants.setQuality(q);
    update(true);
  }
  /** The lite profile (near trees to cards at LITE_CARD.at, dithered) or the full one. */
  function setLite(on) {
    lite = !!on;
    update(true);
  }
  function reset() {
    groups = []; plains = []; shrubs = []; plants.reset(); ghosts.clear(); queue.length = 0; imp.count = 0;
  }
  /**
   * Crowns of the trees within `r` metres of (x, z): { c, s }, centre and half-size (THREE.Vector3, world metres,
   * shared: do not change them). Instanced trees, the stand-ins of tiles not in memory and single-mesh trees (their
   * bounding sphere). The film keeps its eye-level shots clear of them (viewer/cinema.js).
   */
  function crownsNear(x, z, r) {
    const out = [], near = c => Math.abs(c.x - x) <= r && Math.abs(c.z - z) <= r;
    for (const g of groups) for (const t of g.imps) if (near(t.c)) out.push(t);
    for (const gh of ghosts.values()) if (gh.on) for (const t of gh.trees) if (near(t.c)) out.push(t);
    for (const t of plains) if (near(t.c)) out.push({ c: t.c, s: new THREE.Vector3(t.r, t.r, t.r) });
    return out;
  }

  return {
    add, remove, settle, showAll, addFar, addPoints, showPoints, update, setQuality, setLite, setBare, reset, crownsNear,
    /** The card atlas is not on its way: in, so the far trees given to addFar are drawn, or its load failed. */
    get cardsSettled() { return !loading; },
    /** Trees drawn per version, plain trees drawn as a middle version, shrub batches thinned, idle work left. */
    get stats() {
      const n = (g, b) => (b === 0 ? g.list : g.mids?.[b - 1])?.[0].count ?? 0;
      return {
        groups: groups.length, impostors: imp.count, pending: queue.length,
        full: groups.reduce((a, g) => a + n(g, 0), 0),
        middle: groups.reduce((a, g) => a + n(g, 1), 0), farMiddle: groups.reduce((a, g) => a + n(g, 2), 0),
        plainMiddle: plains.filter(t => t.kept && t.o.geometry.drawRange.count !== Infinity).length,
        shrubsThinned: shrubs.filter(sh => sh.t.visible).length, plants: plants.stats,
      };
    },
  };
}
