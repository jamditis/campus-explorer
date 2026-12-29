// The cloth of the campus's flags: where a point of it hangs or flies, for a wind (viewer/flags.js draws them). Pure.
import { smooth } from './weather-math.js';

/** How the build lays a flag (blender/scripted/furniture.py flag_cloth, flagpole): from `pole` metres off the pole's axis, `run` of its length along, `wave` of it to the side, in `columns` flat pieces; its end hangs by `sag` of its drop, which is the length by `ratio`. */
export const BUILT = { columns: 15, pole: 0.05, run: 0.96, wave: 0.1, turns: 1.2, sag: 0.16, ratio: 1.7 };
const { columns, pole, run, wave, turns, sag, ratio } = BUILT, TAU = 2 * Math.PI;
const wound = t => wave * Math.sin(TAU * turns * t) * t, HOIST = 0.09, FIT = 0.004; // metres: what is on the hoist's edge, and how far from the build's own cloth a point may lie

/**
 * The flags in the points of a tile's cloth. `poles`: [[x, z]], the axes; `xyz`, `normals`: viewer axes, all colours together.
 * Returns { flags: [{ x, top, z, length }], cloth }, `cloth` four numbers a point: the share along the flag, the share down it, metres before the cloth (what is
 * sewn on), and the flag's length, under 0 on its back. Null when the points are not such flags: then they stay as they stand.
 */
export function readFlags(poles, xyz, normals) {
  const n = xyz.length / 3, of = new Int32Array(n), cloth = new Float32Array(4 * n), flags = [];
  for (let i = 0; i < n; i++) { let best = Infinity; poles.forEach(([x, z], k) => { const d = Math.hypot(xyz[3 * i] - x, xyz[3 * i + 2] - z); if (d < best) { best = d; of[i] = k; } }); }
  for (const [k, [x, z]] of poles.entries()) {
    let top = -Infinity, foot = Infinity, far = 0, tip = 0; const mine = [];
    for (let i = 0; i < n; i++) {
      if (of[i] !== k) continue; mine.push(i); const d = Math.hypot(xyz[3 * i] - x, xyz[3 * i + 2] - z), y = xyz[3 * i + 1];
      if (d < HOIST) { top = Math.max(top, y); foot = Math.min(foot, y); } if (d > far) { far = d; tip = i; }
    }
    if (!mine.length) continue; if (!(top > foot)) return null;
    const drop = top - foot, length = drop * ratio, end = [pole + run * length, wound(1) * length], turn = Math.atan2(xyz[3 * tip + 2] - z, xyz[3 * tip] - x) + Math.atan2(end[1], end[0]);
    const c = Math.cos(turn), s = Math.sin(turn); // along the flag in viewer x and z; its left side is (s, -c)
    for (const i of mine) {
      const dx = xyz[3 * i] - x, dz = xyz[3 * i + 2] - z, t = (dx * c + dz * s - pole) / (run * length), at = Math.min(Math.max(t, 0), 1), q = Math.min(Math.floor(at * columns), columns - 1), f = at * columns - q;
      const lay = g => g(q / columns) + (g((q + 1) / columns) - g(q / columns)) * f, off = dx * s - dz * c - length * lay(wound), v = (top - xyz[3 * i + 1]) / drop - lay(u => sag * u * u);
      if (Math.abs(off) > 0.005 + FIT || t < -0.01 || t > 1.01 || v < -0.01 || v > 1.01) return null;
      const back = normals[3 * i] * s - normals[3 * i + 2] * c < 0; cloth.set([at, Math.min(Math.max(v, 0), 1), Math.abs(off) > 0.0025 ? 0.005 : 0, back ? -length : length], 4 * i);
    }
    flags[k] = { x, top, z, length };
  }
  return flags.length ? { flags: poles.map((_, k) => flags[k] ?? null), of, cloth } : null;
}

/** The axes of the poles in the points of their metal: those that stand within 0.5 m of each other are one pole. */
export function polesIn(xyz) {
  const all = [];
  for (let i = 0; i < xyz.length; i += 3) { const x = xyz[i], z = xyz[i + 2]; let p = all.find(b => x > b[0] - 0.5 && x < b[1] + 0.5 && z > b[2] - 0.5 && z < b[3] + 0.5); if (!p) all.push(p = [x, x, z, z]); p[0] = Math.min(p[0], x); p[1] = Math.max(p[1], x); p[2] = Math.min(p[2], z); p[3] = Math.max(p[3], z); }
  return all.map(([a, b, c, d]) => [(a + b) / 2, (c + d) / 2]);
}

/** How far a flag hangs below level (radians) in air of `speed` m/s: each thread of cloth of 0.15 kg/m² leans where its weight and the push of the air are in balance, so all of it leans alike. UNVERIFIED: the cloth's weight and its drag. */
export function hang(speed) {
  const k = 0.12 * speed * speed; return Math.acos(k > 1e-3 ? (Math.sqrt(1 + 4 * k * k) - 1) / (2 * k) : k);
}
/** How much of the cloth is gathered in folds beside the pole: all in still air, none from 3 m/s on. A flag with no wind in it is no line down the pole. */
export const folds = speed => 1 - smooth(0.5, 3, speed);
const WIDE = 0.24, SHORT = 0.25, PLEATS = 2; // gathered: a quarter as wide as it is long, its end a quarter less far down, and so many waves more along it. UNVERIFIED
/** How high the waves in the cloth are, as a share of its length: deep folds in still air, the widest waves in a fresh wind, tight ones in a storm. */
export const waves = speed => 0.045 + 0.05 * folds(speed) + 0.055 * smooth(1, 5, speed) - 0.03 * smooth(8, 16, speed);
const FLAPS = 0.5; // waves that leave the flag for each length of it that the air goes by

/**
 * Where a point of a flag is, from the top of its hoist: [along the wind, up, to the left of it] in metres. `t`, `v`: shares along and down; `air`: { gone (metres), out, down (its
 * reach along the wind and downward), high, turns (its waves) } as `airOf` gives them; `seed`: its place in the wave. The same as in the shader below (tests/flags.test.mjs).
 */
export function layAt(t, v, length, { gone, out, down, high, turns: n }, seed = 0) {
  const at = u => { const a = TAU * (n * u - FLAPS * gone / length) + seed, side = w => length * high * u * Math.sin(a - w);
    return [pole + run * length * u * out, -run * length * u * down - v * length / ratio, side(0) + (side(SLANT) - side(0)) * v]; };
  const q = Math.min(Math.floor(t * columns), columns - 1), f = t * columns - q, a = at(q / columns), b = at((q + 1) / columns); return a.map((p, i) => p + (b[i] - p) * f);
}
const SLANT = 0.7; // the foot's waves come so much later (radians)
export function airOf(speed, gone) {
  const lean = hang(speed), g = folds(speed); return { gone, out: Math.hypot(Math.cos(lean), WIDE * g), down: Math.sin(lean) * (1 - SHORT * g), high: waves(speed), turns: turns + PLEATS * g };
}

const f = n => n.toFixed(6);
/** The shader's part: `flLay` gives the place, `flFace` the side that a point looks to. `cloth`: readFlags; `flWay`: the way the air goes (x, z), the cloth's reach along it and down; `flAir`: metres gone by, height of the waves, waves along the flag. */
export const FLAG_GLSL = `
attribute vec4 cloth; uniform vec4 flWay; uniform vec3 flAir;
float flPhase(float t, float L) { return ${f(TAU)} * (flAir.z * t - ${f(FLAPS)} * flAir.x / L) + dot(position.xz, vec2(1.7, 2.3)); }
vec3 flAt(float t, float v, float L) {
  float a = flPhase(t, L);
  return vec3(${f(pole)} + ${f(run)} * L * t * flWay.z, -${f(run)} * L * t * flWay.w - v * L / ${f(ratio)}, L * flAir.y * t * mix(sin(a), sin(a - ${f(SLANT)}), v));
}
vec3 flTurn(vec3 p) { return vec3(flWay.x * p.x + flWay.y * p.z, p.y, flWay.y * p.x - flWay.x * p.z); }
vec3 flFace() {
  float t = cloth.x, v = cloth.y, L = abs(cloth.w), a = flPhase(t, L), b = a - ${f(SLANT)}, k = ${f(TAU)} * flAir.z * t;
  vec3 along = vec3(${f(run)} * flWay.z, -${f(run)} * flWay.w, flAir.y * mix(sin(a) + k * cos(a), sin(b) + k * cos(b), v));
  vec3 down = vec3(0.0, -1.0 / ${f(ratio)}, flAir.y * t * (sin(b) - sin(a)));
  return flTurn(normalize(cross(down, along))) * sign(cloth.w);
}
vec3 flLay() { // flat between the columns, as the build cut the picture on it
  float q = min(floor(cloth.x * ${f(columns)}), ${f(columns - 1)}), L = abs(cloth.w);
  return flTurn(mix(flAt(q / ${f(columns)}, cloth.y, L), flAt((q + 1.0) / ${f(columns)}, cloth.y, L), cloth.x * ${f(columns)} - q)) + flFace() * cloth.z;
}`;

/** How often to draw a still view for a flag `px` pixels long in it (0: not at all). */
export const flagRate = (px, lite) => (px < 8 ? 0 : px < 24 ? 8 : lite ? 15 : 24);
