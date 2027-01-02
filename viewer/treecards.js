// The cards of the trees: a square turned to the eye with a picture of a grown tree on it (tools/treebake/bake.mjs takes the pictures
// of the trees that viewer/growntrees.js grows), from the baked view nearest to the eye's. A picture holds no light: it says how open the crown is
// at each place and which way, and the card is lit from that as the leaves are (leaves.js leafLight), so that a tree keeps its light where its
// meshes give way to its card. While it goes over, the two share its pixels by one screen dither (treeDither). trees.js places the cards.
import * as THREE from 'three';
import { GROUND, SOAKED, BOUGH_SNOW } from './weather-glsl.js';
import { SURFACE } from './weather-math.js';
import { loadInto } from './bitmap.js';
import { fetchJson } from './fetching.js';
import { habitOf } from './tree-grow-math.js';
import { TURN_GLSL } from './season-math.js';
import { sheds, trunkTone, JULY, BARE, LAYERS } from './treecards-math.js';

/**
 * What is drawn into, read before each draw that asks (three.js onBeforeRender, onBeforeShadow): x half the least width of a line in it (its height is 2), y its samples in a pixel.
 * A material whose see-through goes to those samples blends only where there are some: into a picture of floats without samples many GPUs cannot blend, and the draw is lost.
 */
export const TARGET = { value: new THREE.Vector2(0, 1) };
export function readTarget(renderer, scene, camera, geometry, material) {
  const t = renderer.getRenderTarget(), n = Math.max(1, t ? t.samples : renderer.getContextAttributes()?.antialias ? 4 : 1);
  TARGET.value.set(1 / ((t ? t.height : renderer.domElement.height) * Math.sqrt(n)), n);
  if (material?.alphaToCoverage) material.blending = n > 1 ? THREE.CustomBlending : THREE.NoBlending;
}

/**
 * Send the first `n` places of these instanced attributes to the GPU before the next picture. three.js uploads a mesh once per frame number, and it counts the number up between the look at the scene and the
 * shadow pass: so a picture right after one with shadows finds its number used and draws with the old places, or, if the list has outgrown its buffers, with none, and it keeps that. A new number: it looks again.
 * What an earlier call sent and no picture has fetched yet goes with it.
 */
export function upload(renderer, attributes, n) {
  for (const a of attributes) { const count = Math.max(n * a.itemSize, ...a.updateRanges.map(r => r.count)); a.clearUpdateRanges(); a.addUpdateRange(0, count); a.needsUpdate = true; }
  if (renderer?.info) renderer.info.render.frame++;
}

// ---- where a tree goes over from its meshes to its card ----
const DITHER = 'float treeDither() { return fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))); }';
/**
 * The meshes' side of that: a pixel is theirs where the dither is at or over the card's share, the card's where it is under. `stand` y, the share of
 * the tree that its meshes draw, is an attribute of each place (growntrees.js); the card has the same number (`cardIn`).
 */
export function fadeMesh(m) {
  const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m);
  m.onBeforeCompile = (sh, r) => {
    base.call(m, sh, r);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nflat varying float vTreeShare;').replace('#include <project_vertex>', '#include <project_vertex>\n  vTreeShare = stand.y;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nflat varying float vTreeShare;\n${DITHER}`)
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n  if (vTreeShare < 1.0 && treeDither() < 1.0 - vTreeShare) discard;');
  };
  m.customProgramCacheKey = () => key + '_treeSwap';
  return m;
}

// ---- the light in a wood ----
/**
 * The trees beside a crown take the light from its sides: none at its top, most of it lower down, and more of a low sun's than of what comes from above. `deep`: how far a place is under the
 * top of its tree (AMONG_DEEP of its height as a share of the tree's); `up`: the upward part of the way to the light; `least`: what finds its way in all the same (of the sun AMONG_SUN, of the sky AMONG_SKY, of GLOW AMONG_GLOW);
 * `crowd`: how closely they stand (trees-math.js crowdBook), for the eye by AMONG_EYE.
 * Set beside the wood east of the campus as the photograph 5Ghhq8c has it (a quarter of it under .015, the mean .053): UNVERIFIED.
 */
export const AMONG = `
float treeAmong(float deep, float up, float crowd, float least) { return mix(1.0, least + (1.0 - least) * exp(-deep * (0.35 + 0.65 * min(2.5, sqrt(max(0.0, 1.0 - up * up)) / max(up, 0.2)))), crowd); }`;
/**
 * The sun's light that the leaves hand on from one to the next, until it comes out in the shade inside a crown: a share of the sun for a place that is `open` so far, and more of it for an eye that
 * looks toward the sun (`v` to the eye, `l` to the sun). A shadow map knows nothing of it. The same for the leaves of a mesh and for a card. UNVERIFIED, by eye.
 */
export const GLOW = `
vec3 treeHue(vec3 c) { return c * (1.0 + 0.4 * c / max(max(c.r, c.g), 1e-4)); } // from leaf to leaf light takes on more of their colour: red leaves pass on red
#if NUM_DIR_LIGHTS > 0
  vec3 treeGlow(float open, vec3 v, vec3 up) { vec3 l = directionalLights[0].direction; float c = max(0.0, -dot(v, l)); return directionalLights[0].color * smoothstep(-0.05, 0.2, dot(l, up)) * mix(0.1, 0.34, open) * (0.65 + 1.15 * c * c); }
#else
  vec3 treeGlow(float open, vec3 v, vec3 up) { return vec3(0.0); }
#endif`;
export const SHADE = '0.11'; // so much of the sky's light reaches a leaf where the crown is closed
export const AMONG_DEEP = y => `7.0 * max(0.0, 0.8 - ${y})`, AMONG_SUN = '0.07', AMONG_SKY = '0.25', AMONG_GLOW = '0.4';
/**
 * How much of that shade an eye sees on a tree that stands by the matrix `m`. The picture has one exposure for the whole campus, an eye has not: in a wood it opens to the shade.
 * So the trees next to an eye that is lower than they are look as they do alone, and those further off, or seen from above, have their shade (UNVERIFIED, by eye). When the leaves are down, a wood is open.
 */
export const AMONG_EYE = `
float treeCrowd(float crowd, mat4 m, float leafless) {
  vec3 to = cameraPosition - m[3].xyz;
  return crowd * (1.0 - 0.8 * leafless) * mix(0.1, 1.0, max(smoothstep(0.4, 1.0, to.y / length(m[1].xyz)), smoothstep(10.0, 50.0, length(to.xz))));
}`;

// ---- the card ----
/** What the picture of the tones says: its square times TONE is how light the leaves are there against what LIGHT below makes of them. */
export const TONE = 2.5;
const LEAF = 0.12; // from leaf to leaf, or tuft to tuft, on a card seen from close by, m (UNVERIFIED)
const TUFT = 4; // how many leaves lie across the largest tuft of them that a card further off shows
const LEAN = 0.66; // how far a leaf leans from level on the mean (leaf-math.js), and a needle's twig 0.5
const vec = (v, n = 4) => v.map(x => x.toFixed(n)).join(', ');
/**
 * The light on a card, the mean over the leaves in a pixel of what leaves.js gives one leaf: they lean every way about the way the crown is open, so
 * four of them stand for all. What is left between the two, a picture of its own has (tools/treebake measures it against the meshes).
 */
const LIGHT = `
#define CARD_SHINE 0.0013 // what the leaves mirror of the sun, on the mean
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
  #define CARD_SUN vCardLeaf.w // in a shadow map the leaves that one sees stand in the sun more than their openness says, a spruce's most (treecards.json sunny)
  #define CARD_STEM(high) (1.0 - 0.7 * cardStem * smoothstep(0.35, 0.7, high)) // a high sun leaves a trunk in the shade of its own crown (UNVERIFIED, by eye beside the meshes)
  #define CARD_BARE(high) (0.86 - 0.18 * high * high) // and bare branches shade each other, those lit from above the most
#else
  #define CARD_SUN 1.0
  #define CARD_STEM(high) 1.0
  #define CARD_BARE(high) 1.0
#endif
vec3 cardT; vec3 cardO, cardUp, cardBase, cardTop; bool cardBare = false, cardIsNeedle = false; float cardRelief = 0.0, cardStem = 0.0; // cardStem: a trunk or a thick limb; cardT: how open the crown is there, the share of the texel that is wood, and when the tuft there turns (crown-math.js late); cardO: the way it is open; cardRelief: how much lighter a bough is than what is round it
float cardSees(vec3 way, float wide) { return clamp(cardT.x + wide * dot(cardO, way), 0.0, 1.0); }
${AMONG}
float cardAmong(float up, float least) { // how high the crown's face is there: it is about as round as a ball
  return treeAmong(${AMONG_DEEP('(0.5 + vCardAt.y * sqrt(1.0 - vCardAt.z * vCardAt.z) + vCardAt.z * sqrt(max(0.0, 0.18 - dot(vCardAt.xy, vCardAt.xy))))')}, up, vCardAt.w, least);
}
vec3 cardLeaf(int i) { return normalize(cardBase + (i > 1 ? viewMatrix[2].xyz : viewMatrix[0].xyz) * ((i & 1) == 0 ? 1.0 : -1.0) * 1.3 * (cardIsNeedle ? 0.5 : ${LEAN.toFixed(2)})); }
${GLOW}
vec3 cardThrough() { return vCardLeaf.x * vec3(1.28, 1.5, 0.78); }
void RE_Direct_Card(const in IncidentLight light, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  vec3 l = light.direction, lit = vec3(0.0), sent = RECIPROCAL_PI * light.color * material.diffuseColor;
  if (cardBare) { // round branches that run every way, by the angle between eye and sun, with the glance of a sun that stands behind them (fitted to the meshes, 8 kinds from 30 sides)
    float c = dot(v, l), h = dot(cardUp, l), glance = max(0.0, - c - 0.5), on = CARD_BARE(h);
    r.directDiffuse += sent * on * 0.345 * pow(1.0 + c, 1.3); r.directSpecular += RECIPROCAL_PI * light.color * on * (0.012 + glance * glance); return;
  }
  for (int i = 0; i < 4; i ++) {
    vec3 m = cardLeaf(i); float on = dot(m, l);
    if (cardIsNeedle) lit += clamp(0.15 + 1.5 * on, 0.08, 1.7);
    else { if (dot(m, v) < 0.0) on = -on; lit += on > 0.0 ? vec3(on) : -on * cardThrough(); }
  }
  // measured on the meshes: with the sun behind the eye one sees more of the lit leaves than of those in their shade, and four leaves catch a little more of a low sun than all of them
  float c = dot(v, l), on = CARD_STEM(dot(cardUp, l)) * CARD_SUN * mix(0.13, 1.0, cardSees(l, 1.0)) * cardAmong(dot(l, cardUp), ${AMONG_SUN});
  if (cardIsNeedle) lit *= 0.85 * pow(0.5 + 0.5 * c, 1.7); else lit *= (1.08 + 0.2 * c + 0.1 * c * c) * mix(0.88, 1.0, smoothstep(0.25, 0.7, dot(cardUp, l)));
  r.directDiffuse += sent * on * 0.25 * lit; r.directSpecular += light.color * on * CARD_SHINE;
}
void RE_IndirectDiffuse_Card(const in vec3 irradiance, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  vec3 sent = RECIPROCAL_PI * irradiance * (cardBare ? 1.0 : cardAmong(max(0.5, dot(cardTop, cardUp)), ${AMONG_SKY}));
  if (cardBare) { r.indirectDiffuse += sent * (0.92 + 0.13 * dot(v, cardUp)) * material.diffuseColor; return; }
  if (cardIsNeedle) { r.indirectDiffuse += sent * mix(mix(0.72, 0.45, smoothstep(-0.2, 0.6, dot(cardTop, cardUp))), 1.0, cardSees(cardTop, 0.667)) * (material.diffuseColor + 0.012); return; }
  float above = 0.2; for (int i = 0; i < 4; i ++) { vec3 m = cardLeaf(i); above += 0.2 * step(0.0, dot(m, cardUp) * dot(m, v)); } // so many leaves show the face that the sky lights
  r.indirectDiffuse += sent * mix(${SHADE}, 0.9, cardSees(cardTop, 0.667)) * mix(material.diffuseColor * cardThrough(), material.diffuseColor + 0.01, above);
}
void RE_IndirectSpecular_Card(const in vec3 radiance, const in vec3 irradiance, const in vec3 cr, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  RE_IndirectDiffuse_Card(irradiance, p, n, v, cn, material, r);
  if (!cardBare && !cardIsNeedle) r.indirectDiffuse += RECIPROCAL_PI * treeGlow(cardT.x, v, cardUp) * cardAmong(0.7, ${AMONG_GLOW}) * treeHue(material.diffuseColor) * vCardLeaf.x;
}
#undef RE_Direct
#define RE_Direct RE_Direct_Card
#undef RE_IndirectDiffuse
#define RE_IndirectDiffuse RE_IndirectDiffuse_Card
#undef RE_IndirectSpecular
#define RE_IndirectSpecular RE_IndirectSpecular_Card
vec4 wxRow; // the leaves' row of SURFACE or the needles' (weather-math.js)
#define wxMat wxRow`;

/**
 * The material of the cards. Each instance's matrix holds the tree's foot (translation), its height and width (scale) and its turn about the vertical;
 * `cardSp` is its picture's row in the atlas and how closely other trees stand round it (0: alone), its colour that of its leaves, `cardTurn` how far on its tufts are in fall (season-math.js treeTurn; without it the colour stands for all of them), and `cardIn` how much of it its meshes draw: its leaves, its bare wood (0: the card
 * stands alone), and the share of its leaves that the season has taken. The vertex shader stands a square at the tree's middle, facing the eye, and picks the picture whose
 * view is nearest. The shadow pass runs the same sums from the light: the card then shows the tree as the sun sees it.
 * `bare`: the picture of the same trees without leaves (loadBare), for the days when they fall. A texel keeps its leaf until the share
 * that is down reaches its hash; then it shows the wood (red the share of the texel that wood covers, green that times how much of it is bark and not twig).
 */
export function cardMaterial(meta, maps, sun, { depth = false, bare = null } = {}) {
  const rows = meta.rows, n = rows.length, [cols, high] = meta.grid, { az, el } = meta, size = vec([cols * meta.frame, high * meta.frame], 1);
  const by = list => list.reduceRight((a, v, i) => `cardJ < ${i}.5 ? ${v} : ${a}`); // by the elevation's number
  const m = depth ? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }) : new THREE.MeshStandardMaterial({ name: 'tree_card', roughness: 0.92, side: THREE.DoubleSide });
  m.defaultAttributeValues = { cardIn: [0, 0, 0], cardTurn: [0, 0, 0, 0] }; // the trees of the land beyond have no meshes
  // the share of a pixel that a tree covers goes to its samples; the page's own alpha stays 1
  if (!depth) Object.assign(m, { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  m.onBeforeCompile = sh => {
    const u = sh.uniforms; u.cardRow = { value: rows.map(s => new THREE.Vector4(s.r, s.through, (bare && s.level) || 0, s.sunny ?? 1)) }; u.cardMap = { value: maps.cover }; u.cardSun = sun;
    if (depth) u.wxGround = GROUND; else { u.cardOpen = { value: maps.open }; u.cardTone = { value: maps.tone }; u.cardWoodTone = { value: rows.map(s => new THREE.Vector3(...s.wood)) }; u.cardTrunkTone = { value: rows.map(s => new THREE.Vector3(...trunkTone(habitOf(s.name, s.age).bark, s.wood, sheds(s.name)))) }; u.treeTarget = TARGET; u.wxMat = { value: new THREE.Vector4(...SURFACE.crown) }; }
    if (bare) { u.cardWood = { value: bare }; if (!depth) { const list = k => ({ value: rows.map(s => new THREE.Vector3(...(s.level ? habitOf(s.name, s.age)[k] : [0, 0, 0]))) }); u.cardBark = list('bark'); u.cardTwig = list('twigs'); } }
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 cardSp; attribute vec3 cardIn; uniform vec4 cardRow[${n}]; uniform vec3 cardSun; uniform vec4 wxGround;
        varying vec2 vCardUv; flat varying vec4 vCardShare; // its leaves', its wood's, the leaves that are down, a number of its own
        ${depth ? '' : 'varying vec4 vCardAt; // where on the card, in heights of the tree from its middle, the sine of the height it is seen from, and how closely others stand round it\n        '}flat varying vec4 vCardLeaf; // what light comes through a leaf, how level the branches run (0: it keeps its leaves), how many leaves lie across the picture, CARD_SUN${depth ? '' : `\nuniform vec3 cardWoodTone[${n}], cardTrunkTone[${n}]; attribute vec4 cardTurn; flat varying vec4 vCardWood, vCardTrunk, vCardTurn;${bare ? ` uniform vec3 cardBark[${n}], cardTwig[${n}]; flat varying vec3 vCardBark, vCardTwig;` : ''}${AMONG_EYE}`}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        mat4 cardM = modelMatrix * instanceMatrix; int cardI = int(cardSp.x + 0.5); vec4 cardS = cardRow[cardI];
        float cardH = length(cardM[1].xyz), cardWf = length(cardM[0].xyz) / cardH; vec3 cardA = normalize(cardM[0].xyz); // across: the tree's own proportion; its own axis
        vec3 cardC = cardM[3].xyz + vec3(0.0, 0.5 * cardH, 0.0);
        vec3 cardR = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 cardU = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        vec3 cardZ = vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
        vec3 cardEye = -(mat3(cardR, cardU, cardZ) * viewMatrix[3].xyz);
        vec3 cardTo = projectionMatrix[3][3] > 0.5 ? cardZ : normalize(cardEye - cardC); // a light's view is parallel
        float cardEl = degrees(asin(clamp(cardTo.y, -1.0, 1.0)));
        float cardJ = ${el.map((e, i) => i ? `step(${((e + el[i - 1]) / 2).toFixed(1)}, cardEl)` : '0.0').join(' + ')};
        vec2 cardN = ${by(az.map((a, i) => `vec2(${vec([a, az.slice(0, i).reduce((p, q) => p + q, 0)], 1)})`))}; // its views round the tree, and the column of the first
        float cardK = mod(floor(atan(dot(cardTo, cardA) + 1e-7, cardTo.z * cardA.x - cardTo.x * cardA.z) * cardN.x * ${(1 / (2 * Math.PI)).toFixed(7)} + 0.5), cardN.x); // (1e-7: some GPUs give atan(0, x) as half a turn)
        vec2 cardF = position.xy * 0.5 + 0.5, cardE = ${by(el.map(e => `vec2(${vec([Math.cos(e * Math.PI / 180), Math.sin(e * Math.PI / 180)])})`))};
        vCardUv = vec2((cardN.y + cardK + cardF.x) / ${cols.toFixed(1)}, 1.0 - (cardSp.x + 1.0 - cardF.y) / ${high.toFixed(1)});
        float cardDown = cardS.z > 0.0 ? max(wxGround.w, cardIn.z) : 0.0;${depth ? '' : ` vCardAt = vec4(position.xy * cardS.x, cardE.y, treeCrowd(cardSp.y, cardM, max(wxGround.w, cardIn.z)));`}${depth ? `
        vCardShare = vec4(step(cardIn.x, 0.0), step(cardIn.y, 0.0), cardDown, 0.0); // what its meshes draw throws their shadow` : `
        vec3 cardBy = cameraPosition - cardM[3].xyz; float cardWide = cardS.x * cardH * cardWf; // half as wide as the crown and a little
        float cardIsBy = smoothstep(0.9, 1.5, length(vec2(length(cardBy.xz), max(0.0, cardBy.y - cardH))) / cardWide); // an eye in or under the crown sees no flat picture of it
        vCardShare = vec4(cardIsBy * (1.0 - cardIn.xy), cardDown, fract(0.37 * (cardM[3].x + cardM[3].z)));`}
        bool cardGone = (cardDown >= 1.0 || vCardShare.x <= 0.0) && (cardDown <= 0.0 || vCardShare.y <= 0.0); // nothing of it is the card's to draw: no pixels
        vCardLeaf = vec4(cardS.yz, cardS.x * cardH * ${(2 / LEAF).toFixed(5)}, cardS.w);${depth ? '' : ` vCardTurn = cardTurn; vCardWood = vec4(cardWoodTone[cardI], cardWf); vCardTrunk = vec4(cardTrunkTone[cardI], length(vec2(cardE.x, cardE.y * cardWf)));${bare ? ' vCardBark = cardBark[cardI]; vCardTwig = cardTwig[cardI];' : ''}`}
        vec3 cardW = cardC + (cardR * position.x * cardWf + cardU * position.y * length(vec2(cardE.x, cardE.y * cardWf))) * (cardGone ? 0.0 : cardS.x * cardH);`)
      .replace('#include <project_vertex>', `vec4 mvPosition = viewMatrix * vec4(cardW, 1.0);
        gl_Position = projectionMatrix * mvPosition;`)
      .replace('#include <worldpos_vertex>', depth ? 'vec4 worldPosition = vec4(cardW, 1.0);'
        // the shadow map holds each card facing the sun at its tree's middle, so the card the eye sees crosses it there: its shadow is looked up one crown
        // radius toward the sun, in front of its own shadow card, so its lower half is not shaded along that line. Other shadows on it move as little.
        : 'vec4 worldPosition = vec4(cardW + cardSun * cardS.x * cardH, 1.0);');
    const bareAt = bare ? `
        bool cardIsBare(float leaf) { // patches of no regular shape, in steps of the picture's level, so that a small card loses its leaves as evenly
          vec2 t = vCardUv * vec2(${size}); t /= 1.8 * exp2(max(0.0, floor(log2(max(length(dFdx(t)), length(dFdy(t)))) + 0.5)));
          if (vCardLeaf.y <= 0.0 || vCardShare.z <= 0.0) return false; if (leaf < 0.05 || vCardShare.z >= 1.0) return true;
          vec2 here = floor(t); float best = 9.0, mine = 0.0;
          for (int i = 0; i < 9; i ++) {
            vec2 at = here + vec2(i % 3, i / 3) - 1.0; vec3 h = fract(at.xyx * vec3(0.1031, 0.1030, 0.0973)); h += dot(h, h.yxz + 33.33); h = fract((h.xxy + h.yzz) * h.zyx);
            vec2 d = t - at - h.xy; float far = dot(d, d); if (far < best) { best = far; mine = h.z; }
          }
          return mine < (exp(${LAYERS.toFixed(4)} * vCardShare.z) - 1.0) / ${(Math.exp(LAYERS) - 1).toFixed(4)}; // treecards-math.js gapsOf
        }` : '';
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        #define WX_LEAF
        varying vec2 vCardUv; flat varying vec4 vCardShare, vCardLeaf;${depth ? '' : ' varying vec4 vCardAt;'}
        uniform sampler2D cardMap${bare ? ', cardWood' : ''};${depth ? '' : ` uniform sampler2D cardTone, cardOpen; uniform vec2 treeTarget; flat varying vec4 vCardWood, vCardTrunk, vCardTurn;${bare ? ' flat varying vec3 vCardBark, vCardTwig;' : ''}`}
        ${DITHER}${bareAt}${depth ? '' : `
        ${TURN_GLSL}
        /** Leaves lying every way, about one to a square of p: x the share of the place that has to be covered for one to lie here (every value as likely, within 2 %), y a number of that leaf's own. */
        vec2 cardLeaves(vec2 p, vec2 size, vec2 even) {
          vec2 here = floor(p), best = vec2(9.0, 0.0);
          for (int i = 0; i < 9; i ++) {
            vec2 at = here + vec2(i % 3, i / 3) - 1.0; vec4 h = fract(at.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099)); h += dot(h, h.wzxy + 33.33); h = fract((h.xxyz + h.yzzw) * h.zywx);
            vec2 d = p - at - h.xy, way = vec2(cos(6.2832 * h.z), sin(6.2832 * h.z)); d = vec2(dot(d, way), dot(d, vec2(-way.y, way.x))) / size;
            float t = 0.75 * (h.w + dot(d, d)); if (t < best.x) best = vec2(t, fract(17.3 * h.z + 37.7 * h.w));
          }
          return vec2(1.0 - exp(-pow(best.x * even.x, even.y)), best.y);
        }`}`);
    if (depth) {
      sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', `float cardA = texture2D(cardMap, vCardUv).r, cardHas = vCardShare.x;${bare ? '\n        if (cardIsBare(cardA)) { cardA = texture2D(cardWood, vCardUv).r; cardHas = vCardShare.y; }' : ''}
        if (cardHas < 0.5 || cardA * 0.9 <= treeDither()) discard; // light finds its way between leaves`);
      return;
    }
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${LIGHT}`)
      .replace('#include <map_fragment>', `cardIsNeedle = vCardLeaf.x < 0.6; float cardA = texture2D(cardMap, vCardUv).r, cardHas = vCardShare.x;
        wxRow = cardIsNeedle ? vec4(${vec(SURFACE.needle)}) : vec4(${vec(SURFACE.crown)});${bare ? `
        cardT = texture2D(cardOpen, vCardUv * vec2(1.0, 0.5)).rgb; cardT.x = pow(max(cardT.x, 0.001), 1.0 - vCardShare.z); /* the leaves that are left shade each other less, leaves.js */ vec2 cardB = texture2D(cardWood, vCardUv).rg; cardBare = cardIsBare(cardA) || (vCardShare.z > 0.0 && vCardLeaf.y > 0.0 && cardT.y > 0.6); if (cardBare) { cardA = cardB.r; cardHas = vCardShare.y; }` : ''}
        if (cardHas < 1.0 && treeDither() >= cardHas) discard;
        // nearer than its picture is fine, a card shows leaves and not a blur: as much of each place is one as the picture says is covered, some lighter and some darker
        ${bare ? '' : 'cardT = texture2D(cardOpen, vCardUv * vec2(1.0, 0.5)).rgb; '}cardStem = ${bare ? 'cardBare ? 0.0 : ' : ''}smoothstep(0.6, 0.9, cardT.y); vec2 cardSide = vec2(vCardWood.w, vCardTrunk.w), cardQ = vCardUv * vec2(${vec([cols, high], 1)}) * vCardLeaf.z * cardSide; /* a narrow tree's picture is pressed together, its leaves are not */ float cardPx = max(length(dFdx(cardQ)), length(dFdy(cardQ))), cardRim = max(fwidth(cardA), 0.01), cardSpeck = 1.0;
        // further off it shows tufts of leaves, 2 and ${TUFT} times as large, and less of light and dark among them: each spot of the crown goes over to them at a distance of its own
        float cardFar = max(0.0, log2(cardPx / 0.35)), cardBig = exp2(min(${Math.log2(TUFT).toFixed(1)}, floor(cardFar + fract(sin(dot(floor(cardQ / exp2(floor(cardFar) + 1.0)), vec2(12.9898, 78.233))) * 43758.5453)))); cardQ /= cardBig; cardPx /= cardBig;
        float cardClose = ${bare ? 'cardBare ? 0.0 : ' : ''}1.0 - smoothstep(0.35, 0.9, cardPx);
        if (cardClose > 0.0) { // (the edge of a leaf is a pixel wide, and that of the trunk; what has none stays empty, what is full stays full)
          vec2 leaf = cardLeaves(mod(cardQ, vCardLeaf.z / cardBig * cardSide) + 97.0 * vCardShare.w, cardIsNeedle ? vec2(0.3, 1.4) : vec2(0.5, 1.0), cardIsNeedle ? vec2(1.111, 1.86) : vec2(1.299, 2.22)); // (even: fitted to the two sizes)
          float edge = min(1.0, 1.2 * cardPx), limb = cardStem;
          cardA = mix(cardA, clamp(mix((cardA - 0.5 * edge - leaf.x * (1.0 - edge)) / edge, (cardA - 0.4) / cardRim, limb) + 0.5, 0.0, 1.0), cardClose);
          float lively = 2.2 / sqrt(cardBig); cardSpeck = mix(1.0, exp2(lively * (leaf.y - 0.5)) / (1.0 + 0.0205 * lively * lively), cardClose * (1.0 - limb));
          cardSpeck *= mix(1.0, 0.75 + 0.5 * wxNoise(cardQ * vec2(2.6, 0.5)), cardClose * limb); // the bark's furrows run up the trunk (UNVERIFIED, by eye)
        }
        // so many of the pixel's samples; not the swap's pattern, and moved from tree to tree, so that trees in a row close a gap
        float cardN = floor(cardA * treeTarget.y + fract(52.9829189 * fract(dot(floor(gl_FragCoord.yx), vec2(0.06711056, 0.00583715))) + vCardShare.w));
        if (cardN < 1.0) discard;
        float cardL = texture2D(cardTone, vCardUv).r; if (wxGround.y > 0.0) cardRelief = cardL - texture2D(cardTone, vCardUv, 2.0).r;
        diffuseColor = vec4(mix(treeTurn(vColor, vCardTurn, cardT.z), mix(vCardWood.rgb, vCardTrunk.rgb, cardStem), cardT.y) * cardL * cardL * cardSpeck * ${TONE.toFixed(2)}, min(1.0, cardN / treeTarget.y));
        if (cardIsNeedle) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722))) * vec3(0.62, 0.66, 0.70), 0.7 * wxGround.y); // beside snow their green is dark and grey${bare ? `
        if (cardBare) { // wet and white as the branches are (weather-glsl.js WX_LIMB), on the whole
          float thick = clamp(cardB.g / max(cardB.r, 0.01), 0.0, 1.0); // 1: the trunk and the thickest limbs
          diffuseColor.rgb = mix(vCardTwig, vCardBark, thick) * 0.89 * (1.0 - 0.2 * wxGround.y) * mix(vec3(${vec(JULY.map(v => 0.7 * v))}), mix(vec3(${vec(BARE)}), vec3(1.0 - ${SOAKED}), wxGround.w), vCardShare.z); // among the leaves that are left it stands in their shade, as on the grown trees (leaves.js woodShade)
          float top = max(0.0, 0.65 + 0.72 * dot(normalize(vViewPosition), viewMatrix[1].xyz)); // the higher the eye, the more of it is seen
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.82, 0.85, 0.90), min(1.0, top * wxOnLimb(vCardLeaf.y * 1.1 * (1.0 - thick * thick * thick)))); // none on the trunk
          wxHold = 0.0;
        }` : ''}`)
      .replace('#include <color_fragment>', '')
      .replace('#include <normal_fragment_maps>', `
        cardO = texture2D(cardOpen, vCardUv * vec2(1.0, 0.5) + vec2(0.0, 0.5)).xyz * 2.0 - 1.0; cardUp = viewMatrix[1].xyz; cardBase = 0.9 * cardO + 0.7 * cardUp;
        cardTop = normalize(cardBase); if (dot(cardTop, cardUp) < 0.0) cardTop = -cardTop;
        if (cardIsNeedle) { wxUp = 0.5 + 0.4 * cardSees(cardUp, 0.8) + 2.5 * cardRelief; wxHold = ${BOUGH_SNOW} * (1.0 - cardT.y); } // the snow lies on the upper side of the boughs, as leaves.js lays it, bough by bough, and none on the trunk
        normal = cardTop;${bare ? ' if (cardBare) normal = cardTop = normalize(vec3(0.0, 0.0, 1.0) + 0.34 * (viewMatrix * vec4(cardSun, 0.0)).xyz);' : ''} nonPerturbedNormal = normal;`)
      .replace('#include <lights_fragment_maps>', `
        #if NUM_HEMI_LIGHTS > 0
          irradiance = getAmbientLightIrradiance( ambientLightColor ) + getHemisphereLightIrradiance( hemisphereLights[ 0 ], cardTop );
        #endif
        #if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV )
          iblIrradiance += getIBLIrradiance( cardTop );
        #endif`);
    sh.fragmentShader = 'uniform vec3 cardSun;\n' + sh.fragmentShader;
  };
  m.customProgramCacheKey = () => `treeCard${depth ? 'D' : ''}${bare ? 'B' : ''}${n}`;
  return m;
}

/** One card: a 2 x 2 square in x and y; bounds that hold the card of a tree of height 1 based at the origin. */
export function cardGeometry() {
  const g = new THREE.PlaneGeometry(2, 2);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 1.7);
  g.boundingBox = new THREE.Box3(new THREE.Vector3(-1.7, -1.2, -1.7), new THREE.Vector3(1.7, 2.2, 1.7));
  return g;
}

/**
 * The pictures (`pictures`: viewer/pictures.js lets them go once the GPU has them) and the list of their rows, loaded once; a failed load is forgotten, so the next call tries again. The first view shows them, so they go with its tiles.
 * `cover`: the share of a texel that the tree covers. `tone`: see TONE. `open`, at half the size: in its upper half the way the crown is open (x, y, z in the picture's axes), in its
 * lower half how open it is (red), the share that is wood (green) and when the tuft there turns in fall (blue). See-through and size grow alike in small pictures: each has its own smaller ones.
 */
let assets = null, wood = null;
const url = f => new URL(f, import.meta.url).href, tex = (pictures, f, format, anisotropy) => loadInto(Object.assign(new THREE.Texture(), { name: f, colorSpace: THREE.NoColorSpace, format, anisotropy, unpackAlignment: 1 }), url(f), { first: true, pictures, rgba: [0, 0, 0, 0] });
export function loadCards(pictures) {
  if (assets) return assets;
  const maps = [tex(pictures, 'treecards.webp', THREE.RedFormat, 4), tex(pictures, 'treecards-tone.webp', THREE.RedFormat, 2), tex(pictures, 'treecards-n.webp', THREE.RGBAFormat, 1)];
  assets = Promise.all([fetchJson('./viewer/treecards.json'), ...maps])
    .then(([meta, cover, tone, open]) => ({ meta, maps: { cover, tone, open } }))
    .catch(e => { assets = null; for (const m of maps) m.then(t => t.dispose(), () => {}); throw e; }); // one that arrives later goes too: `pictures` holds it until it is drawn or disposed of
  return assets;
}
/** The picture of the same trees without leaves, asked for when the season or a snow takes them, and kept. Red: the share of a texel that the wood covers; green: that times how much of it is bark and not twig. */
export function loadBare(pictures) { return wood ??= tex(pictures, 'treecards-bare.webp', THREE.RGFormat, 4).catch(e => { wood = null; throw e; }); }
