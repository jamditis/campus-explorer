// How the leaves of the grown trees are drawn: the texture of the leaf pictures (leaf-math.js), the geometry of a crown's cards
// (crown-math.js) and the shader parts, each a function on a material: where a card stands and what it shows (leafShape), how the
// tree moves (leafSway, woodSway), how the light falls on it (leafLight, woodShade). What builds and places the trees is not in here.
import * as THREE from 'three';
import { CELLS, CUT } from './leaf-math.js';
import { SPAN, REACH, FEW, GROWN, LATES } from './crown-math.js';
import { TURN_GLSL } from './season-math.js';
import { SURFACE } from './weather-math.js';
import { GROUND, BOUGH_SNOW } from './weather-glsl.js';
import { JULY, BARE } from './treecards-math.js';
import { TARGET, AMONG, AMONG_DEEP, AMONG_EYE, AMONG_SUN, AMONG_SKY, AMONG_GLOW, GLOW, SHADE } from './treecards.js';

/**
 * The texture of leafAtlas(): its own smaller pictures, no colour space (the numbers are no colours). One size is read at a time: a
 * mean of two sizes, or of several places, shows fewer leaves over the cut than either, and a far crown would get thin.
 */
export function leafTexture({ width, height, levels }) {
  const t = new THREE.DataTexture(levels[0], width, height, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.mipmaps = levels.map((data, i) => ({ data, width: width >> i, height: height >> i })); t.generateMipmaps = false;
  t.minFilter = THREE.LinearMipmapNearestFilter; t.magFilter = THREE.LinearFilter; t.name = 'leaves'; t.needsUpdate = true;
  return t;
}
const crown = g => { g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 0.85); g.boundingBox = new THREE.Box3(new THREE.Vector3(-0.65, 0, -0.65), new THREE.Vector3(0.65, 1.1, 0.65)); return g; };
/** The geometry of cards(), for a tree near the eye and for one past LEAF_FAR y: the two share their buffers, the second draws the sprays that a tree some way off keeps. */
export function leafGeometry(d) {
  const near = new THREE.BufferGeometry(), far = new THREE.BufferGeometry(), pair = (a, one, four) => { const b = new THREE.InterleavedBuffer(a, 4); near.setAttribute(one, new THREE.InterleavedBufferAttribute(b, 3, 0, true)); near.setAttribute(four, new THREE.InterleavedBufferAttribute(b, 1, 3, true)); };
  pair(d.position, 'position', 'low'); pair(d.normal, 'normal', 'open'); near.setAttribute('spray', new THREE.BufferAttribute(d.spray, 4, true));
  near.setAttribute('leaf', new THREE.BufferAttribute(d.leaf, 4)); near.setIndex(new THREE.BufferAttribute(d.index, 1));
  for (const [k, a] of Object.entries(near.attributes)) far.setAttribute(k, a); far.setIndex(near.index); far.setDrawRange(0, d.few);
  return { near: crown(near), far: crown(far) };
}
/** Between which distances from the eye (metres) a crown goes over from all its sprays to the few larger ones of a tree some way off. The change is even: a tree past y may be drawn by either geometry. */
export const LEAF_FAR = { value: new THREE.Vector2(35, 55) };

const chain = (m, name, hook) => { const base = m.onBeforeCompile, key = m.customProgramCacheKey.call(m); m.onBeforeCompile = (sh, r) => { base.call(m, sh, r); hook(sh); }; m.customProgramCacheKey = () => key + name; return m; };
const into = (text, pairs) => { for (const [a, b] of pairs) { if (!text.includes(a)) throw new Error(`no place for ${a}`); text = text.replace(a, () => b); } return text; };
const matrix = name => `
  #ifdef USE_INSTANCING
    mat4 ${name} = modelMatrix * instanceMatrix;
  #else
    mat4 ${name} = modelMatrix;
  #endif`;
const NUM = v => v.toFixed(5);
const NEEDLES = 0.6; // a kind through which less light passes than this (crown-math.js `through`) has needles: they stay on in winter and have no face
/**
 * A card's points and its picture. The instance's matrix places the tree and gives it its width; the card itself keeps its shape,
 * so a wide tree has no wide leaves. A card is gone when its limb is (`stand` x, as in the wood) or its leaves have fallen
 * (wxGround.w, or `stand` z, what the season has taken of this tree's; needles stay). With distance (LEAF_FAR) most cards close and the rest grow, as crown-math.js thin() says, and take the finer picture one after the other.
 * The leaves' edges are as smooth as the target's samples allow (alpha to coverage), and hard where it has none. A card nearer than about
 * 1.5 m thins out, as every leaf of the page does (look.js leafLight).
 */
export function leafShape(m, map) {
  const depth = m.isMeshDepthMaterial;
  if (!depth) Object.assign(m, { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); // the page's own alpha stays
  return chain(m, '_leafShape', sh => {
    sh.uniforms.leafMap = { value: map }; sh.uniforms.leafFar = LEAF_FAR; sh.uniforms.treeTarget = TARGET; if (depth) sh.uniforms.wxGround = GROUND;
    sh.vertexShader = into(sh.vertexShader, [
      ['#include <common>', `#include <common>
attribute vec4 spray, leaf; attribute float low; attribute vec4 stand; uniform vec4 wxGround; uniform vec2 leafFar; varying vec2 vLeafUv; varying vec3 vLeafEye;
vec3 leafMid, leafOut; // a card's middle, and its corner from there
vec3 leafAt(mat4 m) {
  float tall = length(m[1].xyz), s = sqrt(tall * length(m[0].xyz)), rank = leaf.z / 256.0; // the card's scale: between the tree's height and its width
  float k = ${depth ? '1.0' : 'smoothstep(leafFar.x, leafFar.y, distance(m[3].xyz, cameraPosition))'}, stay = mix(1.0, ${NUM(GROWN)}, k);
  vLeafUv = leaf.xy / 256.0; if (leaf.w > 127.5 && rank < ${NUM(FEW)} * k) vLeafUv.x += ${NUM(1 / CELLS)};
  leafMid = position * ${NUM(SPAN)}; leafOut = spray.xyz * ${NUM(REACH)};
  leafOut *= rank < ${NUM(FEW)} ? stay : sqrt(max(0.0, (mix(1.0, ${NUM(FEW * GROWN ** 2)}, k) - ${NUM(FEW)} * stay * stay) / ${NUM(1 - FEW)}));
  if (low < stand.x || (mod(leaf.w, 128.0) > ${NUM(NEEDLES * 96)} && fract(rank * 7.0) < max(wxGround.w, stand.z))) leafOut = vec3(0.0); // the leaves do not fall in the order in which the cards close
  ${depth ? `if (mod(leaf.w, 128.0) > ${NUM(NEEDLES * 96)}) leafOut *= 0.85; // light finds its way between leaves\n  ` : ''}leafOut *= s / vec3(length(m[0].xyz), tall, length(m[2].xyz));
  return leafMid + leafOut;
}`],
      ['#include <begin_vertex>', `#include <begin_vertex>${depth ? matrix('leafM') : ''}\n  transformed = leafAt(leafM);`],
      ['#include <project_vertex>', '#include <project_vertex>\n  vLeafEye = mvPosition.xyz;'],
      ...(depth ? [] : [['#include <beginnormal_vertex>', `#include <beginnormal_vertex>${matrix('leafM')}`]]),
    ]);
    sh.fragmentShader = into(sh.fragmentShader, [
      ['#include <common>', '#include <common>\nuniform sampler2D leafMap; uniform vec2 treeTarget; varying vec2 vLeafUv; varying vec3 vLeafEye;'],
      ['#include <alphatest_fragment>', `
  vec4 leafT = texture2D(leafMap, vLeafUv);
  leafT.a -= smoothstep(0.26, 0.08, abs(dot(normalize(cross(dFdx(vLeafEye), dFdy(vLeafEye))), isOrthographic ? vec3(0.0, 0.0, 1.0) : normalize(vLeafEye)))); // a card seen on edge is a spear, not leaves: it closes, near and far alike
  ${depth ? '' : `float leafBy = smoothstep(0.6, 1.5, length(vLeafEye));
  if (leafBy < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > leafBy) discard;`}
${depth ? `  if (leafT.a < ${CUT.toFixed(2)}) discard;` : `  float leafE = clamp(fwidth(leafT.a), 0.01, 0.49); // an edge as wide as a pixel, or the small leaves of a tree some way off flicker
  diffuseColor.a = treeTarget.y > 1.5 ? smoothstep(${CUT.toFixed(2)} - leafE, ${CUT.toFixed(2)} + leafE, leafT.a) : step(${CUT.toFixed(2)}, leafT.a);
  if (diffuseColor.a == 0.0) discard;`}`],
    ]);
  });
}
/** How far the wind moves a point of the tree `m` at the share `y` of its height, world metres: 1.2 cm to a metre of its height at the top, in two slow beats, and next to nothing low down. */
const BEND = `uniform float swayT, swayK, swayW;
vec3 treeBend(mat4 m, float y) {
  float ph = dot(m[3].xz, vec2(0.071, 0.053));
  return vec3(sin(swayT * 0.9 + ph), 0.0, sin(swayT * 0.67 + ph * 1.3)) * 0.012 * y * y * length(m[1].xyz) * swayK * swayW;
}`;
const SWAY = (sh, sway) => Object.assign(sh.uniforms, { swayT: sway.time, swayK: sway.k, swayW: sway.wind });
/**
 * The crown bends in the wind with its wood (woodSway), and every spray trembles about its foot. `sway`: { time, k, wind }, uniforms as look.js keeps them (swayUniforms).
 */
export function leafSway(m, sway) {
  return chain(m, '_leafSway', sh => {
    SWAY(sh, sway);
    sh.vertexShader = into(sh.vertexShader, [
      ['#include <common>', `#include <common>\n${BEND}`],
      ['transformed = leafAt(leafM);', `transformed = leafAt(leafM);
  if (swayK * swayW > 0.0) {
    vec3 swS = vec3(length(leafM[0].xyz), length(leafM[1].xyz), length(leafM[2].xyz)), swW = treeBend(leafM, leafMid.y);
    if ((gl_VertexID & 3) != 0) { float swF = swayT * 3.1 + dot(leafMid, vec3(37.0, 61.0, 43.0)) + leafM[3].x; swW += vec3(sin(swF), 0.6 * sin(swF * 1.31), cos(swF * 0.83)) * 0.1 * length(leafOut * swS) * swayK * swayW; } // all but the foot
    transformed += swW * mat3(leafM) / (swS * swS);
  }`],
    ]);
  });
}
/** The same bend for the wood that bears them (growntrees.js woodMaterial). */
export function woodSway(m, sway) {
  return chain(m, '_woodSway', sh => {
    SWAY(sh, sway);
    sh.vertexShader = into(sh.vertexShader, [
      ['#include <common>', `#include <common>\n${BEND}`],
      ['#include <project_vertex>', `if (swayK * swayW > 0.0) {${matrix('swM')}
    vec3 swS = vec3(length(swM[0].xyz), length(swM[1].xyz), length(swM[2].xyz)); transformed += treeBend(swM, transformed.y) * mat3(swM) / (swS * swS);
  }
#include <project_vertex>`],
    ]);
  });
}
/**
 * The light on leaves. A corner of a card knows how open the crown is there (crown-math.js opening): the sky reaches it by that share, and so does the sun
 * where no shadow map speaks, so the masses have a lit and a shaded side and it is dark between them on every quality level. Leaves lie more level than
 * the crown's own shape and each leans as its picture says. The sun and the sky light a leaf from above: from below one sees what comes through it, a clearer green.
 * The fewer leaves are left (stand z), the less they shade each other: the crown is as open there as that share of its leaves leaves it.
 * Needles stand every way and have no face: such a spray is as light as a rough ball is, by the angle between the sun and the eye.
 * UNVERIFIED: the numbers are set by eye and by measuring crowns beside photographs of the campus (tones and hue of a maple before Chapin Hall, percentile by percentile).
 */
export function leafLight(m) {
  m.roughness = 0.9; m.metalness = 0;
  return chain(m, '_leafLight', sh => {
    sh.uniforms.wxMat = { value: new THREE.Vector4(...SURFACE.leaf) };
    sh.vertexShader = into(sh.vertexShader, [
      ['#include <common>', `#include <common>\nattribute float open; attribute vec4 turn; varying vec4 vLeafOpen, vLeafTint;${AMONG_EYE}\n${TURN_GLSL}`],
      ['#include <color_vertex>', `#include <color_vertex>
  float leafTag = floor(spray.w * 127.0 + 0.5);
  #if defined( USE_INSTANCING_COLOR ) || defined( USE_COLOR )
    vColor.rgb = treeTurn(vColor.rgb, turn, floor(leafTag / 8.0) / ${NUM(LATES - 1)}); // a tuft is of one colour
  #endif`],
      ['transformed = leafAt(leafM);', `transformed = leafAt(leafM);
  vLeafOpen = vec4((viewMatrix * vec4(mat3(leafM) * (normal / vec3(length(leafM[0].xyz), length(leafM[1].xyz), length(leafM[2].xyz))), 0.0)).xyz, pow(max(open, 0.001), 1.0 - clamp(stand.z, 0.0, 1.0))); vLeafTint = vec4(mod(leafTag, 8.0) / 7.0, mod(leaf.w, 128.0) / 96.0, ${AMONG_DEEP('leafMid.y')}, treeCrowd(stand.w, leafM, max(wxGround.w, stand.z)));`],
    ]);
    sh.fragmentShader = into(sh.fragmentShader, [
      ['#include <common>', `#include <common>
#define WX_LEAF
varying vec4 vLeafOpen, vLeafTint; // vLeafTint: its light and dark, what light comes through it, how deep it is in the crown and how closely other trees stand round it
${AMONG}`],
      ['#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
vec4 wxRow; // the leaves' row of SURFACE or the needles'
#define wxMat wxRow
vec3 leafWay = vec3(0.0), leafTop = vec3(0.0); bool leafIsNeedle = false; float leafMapped = 0.0; // leafTop: the way the leaf's upper face looks; leafMapped: how far the shadow map speaks here
vec3 leafThrough() { return vLeafTint.y * vec3(1.28, 1.5, 0.78); } // the light that comes through a leaf, against what it throws back
${GLOW}
float leafSees(vec3 way, float wide) { return clamp(vLeafOpen.w + wide * dot(vLeafOpen.xyz, way), 0.0, 1.0); }
float leafAmong(float up, float least) { return treeAmong(vLeafTint.z, up, vLeafTint.w, least); }
void RE_Direct_Leaf(const in IncidentLight light, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  float share = mix(mix(0.13, 1.0, leafSees(light.direction, 1.0)) * leafAmong(dot(light.direction, viewMatrix[1].xyz), ${AMONG_SUN}), 1.0, leafMapped), on = dot(n, light.direction); // the crown's shade once, not twice
  vec3 lit = on > 0.0 ? vec3(on) : -on * leafThrough();
  if (leafIsNeedle) lit = vec3(0.85 * pow(0.5 + 0.5 * dot(v, light.direction), 1.7) * clamp(0.15 + 1.5 * on, 0.08, 1.7));
  r.directDiffuse += RECIPROCAL_PI * light.color * share * material.diffuseColor * lit;
  if (on > 0.0 && !leafIsNeedle) { // the wax on a leaf: a few of them flash
    vec3 h = normalize(light.direction + v); float nh = dot(n, h), d = 1.0 - 0.91 * nh * nh;
    r.directSpecular += light.color * share * on * (0.04 + 0.3 * pow(1.0 - dot(v, h), 5.0)) * 0.00716 / (d * d);
  }
}
void RE_IndirectDiffuse_Leaf(const in vec3 irradiance, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  vec3 sent = RECIPROCAL_PI * irradiance * leafAmong(max(0.5, dot(leafIsNeedle ? n : leafTop, viewMatrix[1].xyz)), ${AMONG_SKY});
  if (leafIsNeedle) { r.indirectDiffuse += sent * mix(mix(0.72, 0.45, smoothstep(-0.2, 0.6, dot(n, viewMatrix[1].xyz))), 1.0, leafSees(n, 0.667)) * (material.diffuseColor + 0.012); return; }
  r.indirectDiffuse += sent * mix(${SHADE}, 0.9, leafSees(leafTop, 0.667)) * (dot(n, leafTop) > 0.0 ? material.diffuseColor + 0.01 : material.diffuseColor * leafThrough());
}
void RE_IndirectSpecular_Leaf(const in vec3 radiance, const in vec3 irradiance, const in vec3 cr, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial material, inout ReflectedLight r) {
  RE_IndirectDiffuse_Leaf(irradiance, p, n, v, cn, material, r); // three.js hands the light of the sky over here
  if (!leafIsNeedle) r.indirectDiffuse += RECIPROCAL_PI * treeGlow(vLeafOpen.w, v, viewMatrix[1].xyz) * leafAmong(0.7, ${AMONG_GLOW}) * treeHue(material.diffuseColor) * vLeafTint.y; // here alone: three.js calls the function above twice
}
#undef RE_Direct
#define RE_Direct RE_Direct_Leaf
#undef RE_IndirectDiffuse
#define RE_IndirectDiffuse RE_IndirectDiffuse_Leaf
#undef RE_IndirectSpecular
#define RE_IndirectSpecular RE_IndirectSpecular_Leaf`],
      ['#include <lights_fragment_maps>', `
  #if NUM_HEMI_LIGHTS > 0
    irradiance = getAmbientLightIrradiance( ambientLightColor ) + getHemisphereLightIrradiance( hemisphereLights[ 0 ], leafTop );
  #endif
  #if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV )
    iblIrradiance += getIBLIrradiance( leafTop ); // a leaf mirrors nothing: the lookups for that are saved
  #endif`],
      ['#include <normal_fragment_maps>', `
  vec2 leafLean = (leafT.rg * 255.0 - 128.0) / 127.0;
  leafWay = leafLean.x * viewMatrix[0].xyz + leafLean.y * viewMatrix[2].xyz; leafIsNeedle = vLeafTint.y < ${NEEDLES.toFixed(1)};
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
    vec2 leafBox = shadowSpot(vDirectionalShadowCoord[0].xy / vDirectionalShadowCoord[0].w); leafBox = min(leafBox, 1.0 - leafBox); // it ends as look.js lets it end
    if (receiveShadow) leafMapped = directionalLightShadows[0].shadowIntensity * smoothstep(0.0, 0.05, min(leafBox.x, leafBox.y));
  #endif
  normal = normalize(0.9 * vLeafOpen.xyz + 0.7 * viewMatrix[1].xyz + 1.3 * leafWay);
  leafTop = normal; if (!leafIsNeedle && dot(normal, viewMatrix[1].xyz) < 0.0) leafTop = -normal; // the sky lights a leaf from above, whichever face is seen
  if (!leafIsNeedle && dot(normal, vViewPosition) < 0.0) normal = -normal; // the face that is seen
  {
    float tone = leafT.b * 2.0, wood = 1.0 - smoothstep(0.05, 0.12, leafT.b);
    diffuseColor.rgb = mix(diffuseColor.rgb * tone * (0.8 + 0.4 * vLeafTint.x), vec3(0.09, 0.07, 0.05), wood);
    wxRow = leafIsNeedle ? vec4(${SURFACE.needle.map(NUM).join(', ')}) : vec4(${SURFACE.leaf.map(NUM).join(', ')});
    if (leafIsNeedle) { // a bough bears its snow on its upper side, where the sky is open over it; beside the snow its green is dark and grey
      wxUp = 0.5 + 0.4 * leafSees(viewMatrix[1].xyz, 0.8) + 0.35 * (tone - 1.0); wxHold = ${BOUGH_SNOW};
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722))) * vec3(0.62, 0.66, 0.70), 0.7 * wxGround.y);
    }
  }`],
    ]);
  });
}
/** The leaves of every grown tree: the colour is the instance's (setColorAt), linear. */
export function leafMaterial(map, { sway = null } = {}) {
  const m = new THREE.MeshStandardMaterial({ name: 'leaves', side: THREE.DoubleSide });
  leafShape(m, map); if (sway) leafSway(m, sway); leafLight(m);
  return m;
}
/**
 * Wood under leaves stands in their shade: the light on a limb by how open the crown is there (tree-grow-math.js mesh). HABIT's tones of bark are for a day
 * of snow: beside leaves the photographs of July show it darker and browner (trunks .03 to .07, half in shade), by JULY (treecards-math.js). Both go as the leaves fall, so that the
 * wood is as light as the bare tree's when that one takes its place. `stand` z under 0: an evergreen, whose wood stays as it is.
 */
export function woodShade(m) {
  return chain(m, '_woodShade', sh => {
    sh.vertexShader = into(sh.vertexShader, [['#include <common>', `#include <common>\nattribute float open; uniform vec4 wxGround; varying float vWoodOpen, vWoodAmong; flat varying float vWoodSeason;${AMONG}${AMONG_EYE}`], ['#include <begin_vertex>', `#include <begin_vertex>${matrix('woodM')}\n  vWoodOpen = open; vWoodSeason = stand.z; vWoodAmong = treeAmong(${AMONG_DEEP('position.y')}, 0.7, treeCrowd(stand.w, woodM, wxGround.w), ${AMONG_SKY});`]]);
    sh.fragmentShader = into(sh.fragmentShader, [['#include <common>', '#include <common>\nvarying float vWoodOpen, vWoodAmong; flat varying float vWoodSeason;'], ['#include <lights_fragment_end>', `#include <lights_fragment_end>
  {
    float bare = vWoodSeason < 0.0 ? 0.0 : max(wxGround.w, vWoodSeason), sunny = mix(vWoodOpen * vWoodOpen * (2.0 - vWoodOpen), 1.0, bare), airy = mix(0.25 + 0.75 * vWoodOpen, 1.0, bare) * vWoodAmong;
    vec3 tone = vWoodSeason < 0.0 ? vec3(1.0) : mix(vec3(${JULY.map(NUM).join(', ')}), mix(vec3(${BARE.map(NUM).join(', ')}), vec3(1.0), wxGround.w), bare);
    reflectedLight.directDiffuse *= sunny * tone; reflectedLight.directSpecular *= sunny; reflectedLight.indirectDiffuse *= airy * tone; reflectedLight.indirectSpecular *= airy;
  }`]]);
  });
}
/** Their shadow: always that of the few large sprays, so that the shade in a crown and under it stays as it is where a tree goes over from near to far. The light knows nothing of the eye. */
export const leafDepth = map => leafShape(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), map);
