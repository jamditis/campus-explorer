// The leaves that lie under the trees in fall: a thin sheet over the ground round each tree near the eye, and on it the leaves, drawn in the shader, in the colour
// of the crown they came from. One mesh for all of them. trees.js says which trees and when.
import * as THREE from 'three';
import { habitOf } from './tree-grow-math.js';

const SIDES = 12, RINGS = [0.4, 0.75, 1.1, 1.5], LIFT = 0.03, STEP = 0.2; // the sheet: its corners round about, its rings in crown radii, metres over the ground, and the height of a curb and a little
export const FALLEN_FAR = 90, FALLEN_MOST = 48; // metres from the eye, and trees at a time
const DAYS = [330, 362]; // on which the leaves are raked up or gone to pieces. UNVERIFIED
const POINTS = 1 + SIDES * RINGS.length, LEAF = 0.13; // the side of the cell that a leaf lies in, metres

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** How much of the ground under a crown its leaves cover on `day`, when the share `down` of them has fallen: the first ones already show. */
export const coverOf = (day, down) => (day < 200 ? 0 : 0.9 * Math.min(1, down * 1.6) ** 0.4 * (1 - smooth(DAYS[0], DAYS[1], day)));
/** The corners of the sheet for a crown of the radius 1: [x, z, distance from the trunk]. */
export const sheet = () => [[0, 0, 0], ...RINGS.flatMap(r => Array.from({ length: SIDES }, (_, i) => { const a = i / SIDES * 2 * Math.PI; return [r * Math.cos(a), r * Math.sin(a), r]; }))];
/** Half as wide as the crown that is drawn, metres. */
const wideOf = t => t.h * t.wide * habitOf(t.name, t.age).box / 2;
/**
 * The heights of the corners of a sheet over `ground`, their heights there (null: it may not lie there): [height, 1 or 0]. A corner on a street beside a walk is raised as far as its neighbours stand
 * over the slope of the whole, up to STEP: straight from the lawn down to the street the sheet would pass under the walk.
 */
export function draped(ground) {
  const corners = sheet(), at = ground.flatMap((y, i) => (y === null ? [] : [[...corners[i], y]])), mean = f => at.reduce((n, c) => n + f(c), 0) / (at.length || 1), y0 = mean(c => c[3]), x0 = mean(c => c[0]), z0 = mean(c => c[1]);
  const [xx, zz, xz, xy, zy] = [c => (c[0] - x0) ** 2, c => (c[1] - z0) ** 2, c => (c[0] - x0) * (c[1] - z0), c => (c[0] - x0) * (c[3] - y0), c => (c[1] - z0) * (c[3] - y0)].map(mean), det = xx * zz - xz * xz;
  const dx = det > 1e-6 ? (xy * zz - zy * xz) / det : 0, dz = det > 1e-6 ? (zy * xx - xy * xz) / det : 0, slope = ([x, z]) => y0 + dx * (x - x0) + dz * (z - z0), over = ground.map((y, i) => (y === null ? null : y - slope(corners[i])));
  const beside = corners.map(() => new Set()), all = triangles(); for (let i = 0; i < all.length; i += 3) for (const a of [0, 1, 2]) for (const b of [0, 1, 2]) beside[all[i + a]].add(all[i + b]);
  return ground.map((y, i) => (y === null ? [slope(corners[i]), 0] : [y + Math.min(STEP, Math.max(0, ...[...beside[i]].map(j => (over[j] ?? -9) - over[i]))), 1]));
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
/** One layer of leaves, each of its own size and turn: how much of the pixel they cover, and how light they are. */
vec2 fallLeaves(vec2 p, float dense, float wide) {
  vec2 id = floor(p), q = p - id - 0.5; vec3 h = fallHash(id); float a = h.y * 6.2832, c = cos(a), s = sin(a);
  q = (q - (h.zx - 0.5) * 0.5) * (0.85 + 0.55 * fract(h.y * 13.0)); q = vec2(c * q.x + s * q.y, 1.3 * (c * q.y - s * q.x));
  float r = length(q) * (1.0 + 0.22 * cos(5.0 * atan(q.y, q.x))), on = step(h.x, dense) * (1.0 - smoothstep(0.52 - wide, 0.52 + wide, r));
  return vec2(on, clamp(fract(h.y * 7.0 + h.z * 3.0) + 0.35 * q.x, 0.0, 1.0)); // one half of a leaf lies higher than the other
}`).replace('#include <color_fragment>', `
  {
    vec2 at = mod(vFallAt.xy, 512.0); float drift = fallNoise(at * 0.9) * 0.6 + fallNoise(at * 2.7) * 0.4, dense = vFall.a * (1.0 - smoothstep(0.75, 1.5, vFallAt.z + 0.7 * (drift - 0.5))) * mix(0.55, 1.35, drift);
    float pixel = length(fwidth(at)) / ${LEAF.toFixed(2)}, far = smoothstep(0.5, 1.6, pixel), wide = clamp(0.5 * pixel, 0.03, 0.3);
    vec2 one = fallLeaves(mat2(0.91, 0.41, -0.41, 0.91) * at / ${LEAF.toFixed(2)}, dense, wide), three = fallLeaves(mat2(-0.2, 0.98, -0.98, -0.2) * at / ${(LEAF * 1.15).toFixed(4)} + 7.3, 0.8 * dense, wide), two = fallLeaves(mat2(0.54, -0.84, 0.84, 0.54) * at / ${(LEAF * 0.83).toFixed(4)} + 31.7, dense, wide);
    if (two.x > one.x) one = two; if (three.x > one.x) one = three;
    float on = mix(one.x, clamp(0.9 * dense, 0.0, 0.92), far), own = mix(one.y, 0.5, far);
    if (on < 0.01) discard;
    diffuseColor = vec4(mix(vFall.rgb, vec3(0.20, 0.11, 0.045), 0.1 + 0.4 * own * own) * (0.65 + 0.9 * own), on);
  }`);
  };
  return m;
}

/** `world()`: what knows the ground (world.js warm, groundAt). `changed`: the ground under one more tree is known. */
export function createFallenLeaves(scene, world, changed) {
  const corners = sheet(); let mesh = null, shown = [], line = [], asking = false;
  function build() {
    const g = new THREE.BufferGeometry(), n = POINTS * FALLEN_MOST, list = size => new THREE.BufferAttribute(new Float32Array(n * size), size).setUsage(THREE.DynamicDrawUsage), one = triangles(), I = new Uint16Array(one.length * FALLEN_MOST), up = new Float32Array(n * 3);
    for (let t = 0; t < FALLEN_MOST; t++) I.set(one.map(i => i + t * POINTS), t * one.length); for (let i = 0; i < n; i++) up[i * 3 + 1] = 1;
    g.setAttribute('position', list(3)); g.setAttribute('fall', list(4)); g.setAttribute('rim', list(1)); g.setAttribute('normal', new THREE.BufferAttribute(up, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.setDrawRange(0, 0);
    mesh = new THREE.Mesh(g, material()); mesh.name = 'grown_fallen_leaves'; mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.renderOrder = 1; mesh.userData.treeLod = mesh.userData.treeCard = true; scene.add(mesh);
  }
  /** The ground under a tree, once: for each corner its height, and 0 where the sheet may not lie (a wall, a drop). */
  function measure(t) {
    const R = wideOf(t), { x, z } = t.base, foot = t.base.y + t.h * habitOf(t.name, t.age).ground, ground = corners.map(([a, b, r]) => world().groundAt(x + a * R, z + b * R, foot + 2 + 0.3 * r * R));
    return { R, out: draped(ground.map((y, i) => (y !== null && Math.abs(y - foot) < 0.6 + 0.25 * corners[i][2] * R ? y : null))) };
  }
  /** One tree of `line` after the other, the nearest first: what stands there gets its collision a little in each frame, and then the ground is read. */
  async function ask() {
    if (asking) return; asking = true;
    try { for (let t; (t = line.shift());) { await world().warm(t.base.x, t.base.z, wideOf(t) * RINGS.at(-1)); t.lie = measure(t); changed(); } } finally { asking = false; }
  }
  /** Lay the leaves of `trees` (trees.js admit) on `day`. */
  function lay(trees, day) {
    const want = []; for (const t of trees) { if (t.d > FALLEN_FAR || !t.sheds) continue; const cover = coverOf(day, t.down); if (cover > 0.02) want.push([t, cover]); }
    want.sort((a, b) => a[0].d - b[0].d); want.length = Math.min(want.length, FALLEN_MOST);
    line = want.filter(([t]) => !t.lie).map(([t]) => t); if (line.length && world()) ask(); const now = want.filter(([t]) => t.lie).map(([t, cover]) => [t, cover, t.lie]);
    if (!now.length) { if (mesh) mesh.visible = false; shown = []; return; }
    if (!mesh) build(); mesh.visible = true; if (now.length === shown.length && now.every(([t, c], i) => shown[i][0] === t && shown[i][1] === c)) return;
    shown = now; const { position, fall, rim } = mesh.geometry.attributes; let n = 0;
    for (const [t, cover, { R, out }] of now) for (const [i, [a, b, r]] of corners.entries()) {
      position.setXYZ(n, t.base.x + a * R, out[i][0] + LIFT, t.base.z + b * R); fall.setXYZW(n, ...(t.turn ?? t.colour).slice(0, 3), cover * out[i][1]); rim.setX(n++, r);
    }
    position.needsUpdate = fall.needsUpdate = rim.needsUpdate = true; mesh.geometry.setDrawRange(0, now.length * triangles().length);
  }
  return { lay, clear() { if (mesh) mesh.visible = false; shown = []; } };
}
