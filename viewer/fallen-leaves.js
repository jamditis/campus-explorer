// The leaves that lie under the trees in fall: a thin sheet over the ground round each tree near the eye, and on it the leaves, drawn in the shader, in the colour
// of the crown they came from. One mesh for all of them. trees.js says which trees and when.
import * as THREE from 'three';
import { habitOf } from './tree-grow-math.js';
import { DOWNWIND } from './weather-math.js';

const SIDES = 20, RINGS = [0.15, 0.35, 0.55, 0.8, 1.1, 1.5], LIFT = 0.03, STEP = 0.2; // the sheet: its corners round about, its rings in crown radii, metres over the ground, and the height of a curb and a little
export const FALLEN_FAR = 90, FALLEN_MOST = 48; // metres from the eye, and trees at a time
const DAYS = [330, 362]; // on which the leaves are raked up or gone to pieces. UNVERIFIED
const POINTS = 1 + SIDES * RINGS.length, CELL = 0.125, LEAF = [0.08, 0.12]; // the side of the cell that a leaf lies in, and how wide a leaf is, metres
const LEE = 0.22, SOFT = /^(grass|mulch|gravel|river)$/, HARD = 0.15; // how far the wind shifts the whole, in crown radii; the surfaces that hold leaves, and the share that stays on a walk or a street. UNVERIFIED

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** How much of the ground under a crown its leaves cover on `day`, when the share `down` of them has fallen: the first ones already show. */
export const coverOf = (day, down) => (day < 200 ? 0 : 0.9 * Math.min(1, down * 1.6) ** 0.4 * (1 - smooth(DAYS[0], DAYS[1], day)));
/** The corners of the sheet for a crown of the radius 1: [x, z, distance from the trunk]. */
export const sheet = () => [[0, 0, 0], ...RINGS.flatMap(r => Array.from({ length: SIDES }, (_, i) => { const a = i / SIDES * 2 * Math.PI; return [r * Math.cos(a), r * Math.sin(a), r]; }))];
/** Half as wide as the crown that is drawn, metres. */
const wideOf = t => t.h * t.wide * habitOf(t.name, t.age).box / 2;
/**
 * The heights of the corners of a sheet over `ground`, their heights there (null: it may not lie there): [height, 1 or 0]. A corner on a street beside a walk is raised as far as its neighbours stand
 * over the slope of the whole, up to STEP: straight from the lawn down to the street the sheet would pass under the walk. `low`: which corners may be raised, those on hard ground; on a hill the sheet would
 * hang in the air.
 */
export function draped(ground, low = ground.map(() => true)) {
  const corners = sheet(), at = ground.flatMap((y, i) => (y === null ? [] : [[...corners[i], y]])), mean = f => at.reduce((n, c) => n + f(c), 0) / (at.length || 1), y0 = mean(c => c[3]), x0 = mean(c => c[0]), z0 = mean(c => c[1]);
  const [xx, zz, xz, xy, zy] = [c => (c[0] - x0) ** 2, c => (c[1] - z0) ** 2, c => (c[0] - x0) * (c[1] - z0), c => (c[0] - x0) * (c[3] - y0), c => (c[1] - z0) * (c[3] - y0)].map(mean), det = xx * zz - xz * xz;
  const dx = det > 1e-6 ? (xy * zz - zy * xz) / det : 0, dz = det > 1e-6 ? (zy * xx - xy * xz) / det : 0, slope = ([x, z]) => y0 + dx * (x - x0) + dz * (z - z0), over = ground.map((y, i) => (y === null ? null : y - slope(corners[i])));
  const beside = corners.map(() => new Set()), all = triangles(); for (let i = 0; i < all.length; i += 3) for (const a of [0, 1, 2]) for (const b of [0, 1, 2]) beside[all[i + a]].add(all[i + b]);
  return ground.map((y, i) => (y === null ? [slope(corners[i]), 0] : [y + (low[i] ? 1 : 0) * Math.min(STEP, Math.max(0, ...[...beside[i]].map(j => (over[j] ?? -9) - over[i]))), 1]));
}
function triangles() {
  const out = []; for (let i = 0; i < SIDES; i++) { const j = (i + 1) % SIDES; out.push(0, 1 + j, 1 + i); for (let r = 1; r < RINGS.length; r++) { const a = 1 + (r - 1) * SIDES, b = a + SIDES; out.push(a + i, a + j, b + i, b + i, a + j, b + j); } } return out;
}

function material() {
  const m = new THREE.MeshStandardMaterial({ name: 'fallen_leaves', transparent: true, depthWrite: false, roughness: 0.95, metalness: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });
  m.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 fall; attribute float rim; varying vec4 vFall; varying vec3 vFallAt;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vFall = fall; vFallAt = vec3((modelMatrix * vec4(position, 1.0)).xz, rim);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vFall; varying vec3 vFallAt;
vec3 fallHash(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
float fallNoise(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(fallHash(i).x, fallHash(i + vec2(1.0, 0.0)).x, f.x), mix(fallHash(i + vec2(0.0, 1.0)).x, fallHash(i + vec2(1.0)).x, f.x), f.y); }
/** How far the edge of a leaf is from its middle, \`t\` radians from its tip: a long lobe, one on each side, and two small ones by the stem, pointed, with notches between them. */
float fallEdge(float t) { vec3 lobe = vec3(1.0, 0.9, 0.62) - vec3(1.05, 1.15, 0.8) * abs(vec3(t) - vec3(0.0, 0.98, 2.0)); return max(max(lobe.x, lobe.y), max(lobe.z, 0.4)); }
/** One more layer over \`u\` (light and cover, the light times the cover): single leaves, each of its own place, size, turn, tone and curl, with the shade it throws on what lies under it. */
vec4 fallLay(vec4 u, vec2 p, float dense, float wide, vec3 tone) {
  vec2 id = floor(p); vec3 h = fallHash(id), k = fallHash(id + 57.0); float big = mix(${(LEAF[0] / CELL / 2).toFixed(3)}, ${(LEAF[1] / CELL / 2).toFixed(3)}, k.x), here = step(h.x, dense);
  vec2 q = p - id - 0.5 - (vec2(h.z, k.z) - 0.5) * 2.0 * (0.5 - big); float a = h.y * 6.2832, c = cos(a), s = sin(a); q = vec2(c * q.x + s * q.y, c * q.y - s * q.x) / big;
  q.x *= 1.0 + 0.9 * k.z * k.z; q.x += 0.25 * (k.x - 0.5) * q.y * q.y; // some lie on their side or have rolled up, and none is quite straight
  float r = length(q), edge = fallEdge(abs(atan(q.x, q.y))), stem = (1.0 - smoothstep(0.03, 0.03 + wide, abs(q.x))) * step(q.y, 0.0) * step(-0.95, q.y), on = here * max(1.0 - smoothstep(edge - wide, edge + wide, r), stem * (1.0 - 0.5 * wide)), shade = 0.45 * here * (1.0 - smoothstep(0.45, 1.05, r));
  float old = fract(h.y * 7.0 + k.y * 3.0), light = (0.55 + 0.7 * k.y) * (1.0 + 0.45 * (k.x - 0.4) * sign(q.x) * min(1.0, 3.0 * abs(q.x)) - 0.3 * r * k.z); // the blade is folded along its rib, and its rim curls
  vec3 leaf = mix(mix(tone, vec3(0.15, 0.075, 0.032), 0.15 + 0.75 * old * old), vec3(0.27, 0.19, 0.095), 0.55 * step(0.88, k.z)) * light; // the older have gone brown, some show their pale side
  u = u * (1.0 - shade) + vec4(0.0, 0.0, 0.0, shade); return u * (1.0 - on) + vec4(leaf * on, on);
}`).replace('#include <color_fragment>', `
  {
    vec2 at = mod(vFallAt.xy, 512.0); float drift = fallNoise(at * 0.9) * 0.6 + fallNoise(at * 2.7) * 0.4, dense = clamp(vFall.a * mix(1.6, 0.0, smoothstep(0.2, 1.5, vFallAt.z + 0.6 * (drift - 0.5))) * mix(0.6, 1.3, drift), 0.0, 1.0);
    float pixel = length(fwidth(at)) / ${CELL.toFixed(3)}, far = smoothstep(0.5, 1.6, pixel), wide = clamp(0.9 * pixel, 0.04, 0.5), deep = 0.9 * smoothstep(0.35, 0.95, dense);
    vec4 u = vec4(mix(vec3(0.055, 0.032, 0.016), vFall.rgb * 0.4, 0.5) * deep, deep); // where they lie thick: the leaves under the leaves
    u = fallLay(u, mat2(0.91, 0.41, -0.41, 0.91) * at / ${CELL.toFixed(3)}, dense, wide, vFall.rgb); u = fallLay(u, mat2(0.54, -0.84, 0.84, 0.54) * at / ${CELL.toFixed(3)} + 31.7, dense, wide, vFall.rgb);
    u = fallLay(u, mat2(-0.2, 0.98, -0.98, -0.2) * at / ${CELL.toFixed(3)} + 7.3, dense, wide, vFall.rgb); u = fallLay(u, mat2(0.77, 0.64, -0.64, 0.77) * at / ${CELL.toFixed(3)} + 77.1, dense, wide, vFall.rgb);
    float all = min(0.95, 1.1 * dense); u = mix(u, vec4(mix(vFall.rgb, vec3(0.15, 0.075, 0.032), 0.4) * 0.8 * all, all), far);
    if (u.a < 0.01) discard;
    diffuseColor = vec4(u.rgb / u.a, u.a);
  }`);
  };
  return m;
}

/** `world()`: what knows the ground (world.js warm, groundAt). `changed`: the ground under one more tree is known. */
export function createFallenLeaves(scene, world, changed) {
  const corners = sheet(); let mesh = null, shown = [], line = [], asking = false, wanted = new Set();
  function build() {
    const g = new THREE.BufferGeometry(), n = POINTS * FALLEN_MOST, list = size => new THREE.BufferAttribute(new Float32Array(n * size), size).setUsage(THREE.DynamicDrawUsage), one = triangles(), I = new Uint16Array(one.length * FALLEN_MOST), up = new Float32Array(n * 3);
    for (let t = 0; t < FALLEN_MOST; t++) I.set(one.map(i => i + t * POINTS), t * one.length); for (let i = 0; i < n; i++) up[i * 3 + 1] = 1;
    g.setAttribute('position', list(3)); g.setAttribute('fall', list(4)); g.setAttribute('rim', list(1)); g.setAttribute('normal', new THREE.BufferAttribute(up, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.setDrawRange(0, 0);
    mesh = new THREE.Mesh(g, material()); mesh.name = 'grown_fallen_leaves'; mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.renderOrder = 1; mesh.userData.treeLod = mesh.userData.treeCard = true; scene.add(mesh);
  }
  const DOWN = new THREE.Vector3(0, -1, 0), at = new THREE.Vector3();
  /** How much of its leaves the surface at (x, y, z) keeps: a lawn all of them, a walk few. */
  function keeps(x, y, z) { const hit = world().raycast(at.set(x, y + 0.2, z), DOWN, 0.5), cat = hit && [].concat(hit.object.material)[0]?.userData.cat; return !cat || SOFT.test(cat) ? 1 : HARD; }
  /** The ground under a tree, once: for each corner its height, and the share of its leaves that lies there, 0 where the sheet may not lie (a wall, a drop). */
  function measure(t) {
    const R = wideOf(t), { x, z } = t.base, foot = t.base.y + t.h * habitOf(t.name, t.age).ground, ground = corners.map(([a, b, r]) => world().groundAt(x + a * R, z + b * R, foot + 2 + 0.3 * r * R));
    const lies = ground.map((y, i) => (y !== null && Math.abs(y - foot) < 0.6 + 0.25 * corners[i][2] * R ? y : null)), share = lies.map((y, i) => (y === null ? 0 : keeps(x + corners[i][0] * R, y, z + corners[i][1] * R)));
    return { R, out: draped(lies, share.map(v => v < 1)).map(([y], i) => [y, share[i]]) };
  }
  /** One tree of `line` after the other, the nearest first: what stands there gets its collision a little in each frame, and then the ground is read. */
  async function ask() {
    if (asking) return; asking = true;
    try { for (let t; (t = line.shift());) { await world().warm(t.base.x, t.base.z, wideOf(t) * RINGS.at(-1)); if (!wanted.has(t)) continue; /* the other town by now */ t.lie = measure(t); changed(); } } finally { asking = false; }
  }
  /** Lay the leaves of `trees` (trees.js admit) on `day`. */
  function lay(trees, day) {
    const want = []; for (const t of trees) { if (t.d > FALLEN_FAR || !t.sheds) continue; const cover = coverOf(day, t.down); if (cover > 0.02) want.push([t, cover]); }
    want.sort((a, b) => a[0].d - b[0].d); want.length = Math.min(want.length, FALLEN_MOST); wanted = new Set(want.map(([t]) => t));
    line = want.filter(([t]) => !t.lie || t.lie.again).map(([t]) => t); if (line.length && world()) ask(); const now = want.filter(([t]) => t.lie).map(([t, cover]) => [t, cover, t.lie]);
    if (!now.length) { if (mesh) mesh.visible = false; shown = []; return; }
    if (!mesh) build(); mesh.visible = true; if (now.length === shown.length && now.every(([t, c], i) => shown[i][0] === t && shown[i][1] === c && shown[i][2] === t.lie)) return;
    shown = now; const { position, fall, rim } = mesh.geometry.attributes; let n = 0;
    for (const [t, cover, { R, out }] of now) for (const [i, [a, b]] of corners.entries()) {
      position.setXYZ(n, t.base.x + a * R, out[i][0] + LIFT, t.base.z + b * R); fall.setXYZW(n, ...(t.turn ?? t.colour).slice(0, 3), cover * out[i][1]); rim.setX(n++, Math.hypot(a - LEE * DOWNWIND[0], b - LEE * DOWNWIND[1]));
    }
    position.needsUpdate = fall.needsUpdate = rim.needsUpdate = true; mesh.geometry.setDrawRange(0, now.length * triangles().length);
  }
  /** More ground is there, `roots`: the sheets of `trees` over it are measured again (it may be a walk on what was a lawn), and stay as they are until then. */
  function again(trees, roots) {
    const box = new THREE.Box3(); for (const root of roots) box.expandByObject(root);
    for (const t of trees) { if (!t.lie) continue; const r = t.lie.R * RINGS.at(-1), { x, z } = t.base; if (x + r > box.min.x && x - r < box.max.x && z + r > box.min.z && z - r < box.max.z) t.lie.again = true; }
  }
  return { lay, again, clear() { wanted = new Set(); if (mesh) mesh.visible = false; shown = []; } };
}
