import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { THREE } from './world-rig.mjs';
import { BUILT, readFlags, polesIn, hang, folds, waves, layAt, airOf, flagRate, FLAG_GLSL } from '../viewer/flags-math.js';
const { createFlags } = await import('../viewer/flags.js');

const { columns, pole, run, wave, turns, sag, ratio } = BUILT;
/** A flag as the build lays it (furniture.py flag_cloth, _flag): its cloth on both sides, and one patch sewn on; `angle` in degrees, viewer axes. */
function built(x, top, z, length, angle) {
  const c = Math.cos(angle * Math.PI / 180), s = Math.sin(angle * Math.PI / 180), drop = length / ratio, at = i => { const t = i / columns; return [pole + length * t * run, wave * length * t * Math.sin(2 * Math.PI * turns * t), sag * drop * t * t]; };
  const on = (u, v, off) => { const k = Math.min(Math.floor(u * columns), columns - 1), [a, b] = [at(k), at(k + 1)], [p, q, d] = a.map((n, i) => n + (b[i] - n) * (u * columns - k)); return [x + p * c + (q + off) * s, top - d - drop * v, z + p * s - (q + off) * c]; };
  const P = [], N = [], I = [], want = [], patch = (u0, u1, v0, v1, off) => { for (const side of [1, -1]) { const n = P.length / 3; for (const [u, v] of [[u0, v1], [u1, v1], [u1, v0], [u0, v0]]) { P.push(...on(u, v, off * side)); N.push(side * s, 0, -side * c); want.push([u, v, off, side * length]); } I.push(...(side > 0 ? [n + 3, n + 2, n + 1, n + 3, n + 1, n] : [n, n + 1, n + 2, n, n + 2, n + 3])); } };
  for (let k = 0; k < columns; k++) patch(k / columns, (k + 1) / columns, 0, 1, 0); patch(0.41, 0.45, 0.3, 0.4, 0.005); return { P, N, I, want };
}
const mast = (x, z) => [0, 1, 2, 3].flatMap(k => [x + 0.08 * Math.cos(k * Math.PI / 2), 130, z + 0.08 * Math.sin(k * Math.PI / 2)]);

const furniture = new URL('../blender/scripted/furniture.py', import.meta.url);
test('the numbers are those of the build', { skip: !existsSync(furniture) && 'a checkout without the build' }, () => {
  const py = readFileSync(furniture, 'utf8'), cloth = py.slice(py.indexOf('def flag_cloth'), py.indexOf('# what stands on a plain flag'));
  assert.match(cloth, new RegExp(`columns=${columns}\\b`)); assert.match(cloth, new RegExp(`${wave} \\* length \\* t \\* math\\.sin\\(${2 * turns} \\* math\\.pi \\* t\\)`)); assert.match(cloth, new RegExp(`length \\* t \\* ${run}, wave, ${sag} \\* drop`));
  assert.match(py, new RegExp(`drop = length / ${ratio}`)); assert.match(py, new RegExp(`return P\\(${pole} \\+ x`));
});
test('each point of a tile\'s flags finds its place on its own cloth', () => {
  const a = built(10, 140, 5, 2.9, 20), b = built(17, 138, 5, 1.6, 250), got = readFlags(polesIn([...mast(10, 5), ...mast(17, 5), ...mast(40, 40)]), [...a.P, ...b.P], [...a.N, ...b.N]);
  const [f, g, none] = got.flags; assert.equal(none, null); for (const [is, x, top, z, l] of [[f, 10, 140, 5, 2.9], [g, 17, 138, 5, 1.6]]) assert.ok([is.x - x, is.top - top, is.z - z, is.length - l].every(d => Math.abs(d) < 1e-6), JSON.stringify(is));
  [...a.want, ...b.want].forEach((w, i) => w.forEach((v, k) => assert.ok(Math.abs(got.cloth[4 * i + k] - v) < 1e-4, `point ${i}: ${k}`)));
});
test('a shape that is no such flag stays as it is', () => {
  const a = built(10, 140, 5, 2.9, 20); a.P[3 * 20 + 2] += 0.05; assert.equal(readFlags([[10, 5]], a.P, a.N), null); assert.equal(readFlags([[60, 5]], a.P, a.N), null); assert.deepEqual(polesIn([]), []);
});
test('limp in still air, half way up in a breeze, nearly level in a storm', () => {
  const deg = v => hang(v) * 180 / Math.PI; assert.ok(deg(0) > 89 && deg(1) > 75); assert.ok(deg(3.5) > 35 && deg(3.5) < 55, `${deg(3.5)}`); assert.ok(deg(13) < 15 && deg(20) < 10);
  for (let v = 0; v < 25; v += 0.25) { assert.ok(hang(v + 0.25) < hang(v)); assert.ok(waves(v) > 0.03 && waves(v) <= 0.1); assert.ok(folds(v + 0.25) <= folds(v)); }
  const { out } = airOf(0, 0); assert.ok(out > 0.2 && out < 0.3, 'with no wind in it the cloth hangs in folds, and is no line down the pole'); assert.equal(folds(3), 0);
});
test('the cloth keeps its length and its hoist, and beats faster in more wind', () => {
  for (const speed of [0, 1, 1.5, 2, 3, 6, 15]) {
    const air = airOf(speed, 12.3), at = [...Array(columns + 1).keys()].map(k => layAt(k / columns, 0, 2.9, air)); let l = 0; for (let k = 0; k < columns; k++) l += Math.hypot(...at[k + 1].map((v, i) => v - at[k][i]));
    assert.ok(l > 0.93 * 2.9 && l < 1.12 * 2.9, `${speed} m/s: ${l}`); assert.deepEqual(at[0].map(v => +v.toFixed(9) + 0), [pole, 0, 0]); assert.ok(Math.abs(layAt(0, 1, 2.9, air)[1] + 2.9 / ratio) < 1e-9);
  }
  const once = 2.9 / 0.5; layAt(1, 0, 2.9, airOf(6, 3)).forEach((v, i) => assert.ok(Math.abs(v - layAt(1, 0, 2.9, airOf(6, 3 + once))[i]) < 1e-9, 'a wave for each two lengths of air'));
});
test('a still view draws for a flag only when it is large enough to see it wave', () => {
  assert.deepEqual([5, 10, 40].map(px => flagRate(px, true)), [0, 8, 15]); assert.deepEqual([5, 10, 40].map(px => flagRate(px, false)), [0, 8, 24]);
});

function tile(...flags) {
  const root = new THREE.Group(), add = (name, P, N, I) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name })); root.add(o); return o; };
  const metal = flags.flatMap(([x, , z]) => mast(x, z)); add('SW_metal_flagpole_bronze', metal, metal.map(() => 0), [0, 1, 2]); const parts = flags.map((f, i) => { const b = built(...f), o = add(`SW_coat_flag_${i ? 'red' : 'white'}`, b.P, b.N, b.I); o.material.color.setRGB(i ? 0.4 : 0.9, 0.1, 0.1); return o; }); return { root, parts };
}
const steady = (speed, way = [1, 0]) => ({ speed, way, gone: 7, steady: { speed, way } });
test('the flags of a tile become one mesh, in their colours, that the wind lays', () => {
  const flags = createFlags(), { root, parts } = tile([10, 140, 5, 2.9, 20], [20, 138, 5, 1.6, 250]); flags.dress(root); assert.equal(flags.count, 2);
  assert.ok(parts.every(o => !o.parent)); const mesh = root.getObjectByName('flags'), { position, color, cloth } = mesh.geometry.attributes; assert.equal(position.count, 2 * parts[0].geometry.attributes.position.count); assert.equal(mesh.geometry.index.count, 2 * parts[0].geometry.index.count);
  assert.deepEqual([position.getX(0), position.getY(0), position.getZ(0)].map(v => +v.toFixed(4)), [10, 140, 5]); assert.ok(Math.abs(color.getX(0) - 0.9) < 1e-6 && Math.abs(color.getX(position.count - 1) - 0.4) < 1e-6); assert.equal(cloth.itemSize, 4);
  assert.ok(mesh.material.userData.sway && mesh.userData.waves && mesh.customDepthMaterial); for (const p of [[13, 140, 5], [10, 139, 8], [20, 135, 3.5]]) assert.ok(mesh.geometry.boundingSphere.containsPoint(new THREE.Vector3(...p)));
  const sh = { uniforms: {}, vertexShader: '#include <common>\n#include <beginnormal_vertex>\n#include <begin_vertex>', fragmentShader: '' }; mesh.material.onBeforeCompile(sh); assert.ok(sh.vertexShader.includes(FLAG_GLSL) && /objectNormal = flFace/.test(sh.vertexShader) && /transformed \+= flLay/.test(sh.vertexShader));
  assert.equal(flags.blow(steady(3)), true); assert.equal(flags.blow(steady(3)), false, 'the same wind, the same shadow'); assert.equal(flags.blow(steady(3, [0, 1])), true); assert.deepEqual(sh.uniforms.flWay.value.toArray().slice(0, 2), [0, 1]); assert.equal(sh.uniforms.flAir.value.x, 7);
  let maps = 0; for (let k = 1; k <= 90; k++) maps += flags.blow(steady(3, [Math.sin(k * Math.PI / 90), Math.cos(k * Math.PI / 90)])); assert.ok(maps >= 15 && maps < 90, `half a turn in small steps asks for ${maps} shadow maps`);
  flags.blow({ ...steady(3), speed: 9, way: [0, 1] }, true); assert.equal(sh.uniforms.flAir.value.x, 0, 'reduced motion: the steady wind, and no beat'); assert.ok(Math.abs(sh.uniforms.flWay.value.z - Math.cos(hang(3))) < 1e-9);
  flags.forget(root); assert.equal(flags.count, 0);
});
test('a still view asks for pictures for the flags it sees, and for none behind a wall or its back', () => {
  const flags = createFlags(), { root } = tile([10, 140, 5, 2.9, 20]), cam = new THREE.PerspectiveCamera(50, 1.5, 0.5, 5000), look = (x, z) => { cam.position.set(x, 139, z); cam.updateMatrixWorld(); return cam; }; assert.equal(flags.rate(look(10, 25), 800, false), 0); flags.dress(root);
  let now = 5000; const rate = (...a) => flags.rate(...a, now += 2000); assert.equal(rate(look(10, 25), 800, false, undefined), 24); assert.equal(rate(look(10, 25), 800, true, undefined), 15); assert.equal(rate(look(10, 160), 800, false, undefined), 8); assert.equal(rate(look(10, 600), 800, false, undefined), 0);
  assert.equal(rate(look(10, -20), 800, false, undefined), 0); assert.equal(rate(look(10, 25), 800, false, () => true), 0);
  root.visible = false; assert.equal(rate(look(10, 25), 800, false, undefined), 0, 'a detail level shows in place of the tile'); root.visible = true; assert.equal(rate(look(10, 25), 800, false, undefined), 24);
});
