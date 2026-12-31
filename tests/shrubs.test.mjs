import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { shrubLeaf, shrubBody, roundOff } = await import('../viewer/shrubs.js');
const { leafGreen } = await import('../viewer/farview-math.js'), { SURFACE } = await import('../viewer/weather-math.js'), { joinChunks } = await import('../viewer/weather-glsl.js');

const dressed = m => { const { vertexShader, fragmentShader } = THREE.ShaderLib.standard, sh = { uniforms: {}, vertexShader, fragmentShader }; m.onBeforeCompile(sh, null); return sh; };
const mat = (name, more) => Object.assign(new THREE.MeshStandardMaterial(more), { name });

test('a card of a shrub is one leaf, or a twig of needles, in shaders alone', () => {
  const leaf = dressed(shrubLeaf(mat('Leaf_Shrub_Azalea.002', { alphaTest: 0.5 }))), yew = shrubLeaf(mat('Leaf_Shrub_Yew', { alphaTest: 0.5 })), twig = dressed(yew);
  for (const sh of [leaf, twig]) {
    for (const s of ['vShUv = uv;', 'flat varying float vShN;']) assert.ok(sh.vertexShader.includes(s), s);
    // its shape before three asks whether the pixel is to be drawn, how far up it looks before the snow asks
    assert.ok(sh.fragmentShader.indexOf('max(a, small)') > 0 && sh.fragmentShader.indexOf('max(a, small)') < sh.fragmentShader.indexOf('#include <alphatest_fragment>')); assert.ok(sh.fragmentShader.includes('wxUp = 0.62'));
    assert.deepEqual(sh.uniforms.wxMat.value.toArray(), SURFACE.needle, 'the snow lies on it as on an evergreen');
  }
  assert.ok(twig.fragmentShader.includes('needles to both sides') && !leaf.fragmentShader.includes('needles to both sides')); assert.notEqual(yew.customProgramCacheKey(), shrubLeaf(mat('Leaf_Shrub_Azalea', { alphaTest: 0.5 })).customProgramCacheKey());
});

test('the body of a shrub wears leaves of the green of those on it', () => {
  const m = shrubBody(mat('ShrubCore_Boxwood', { color: 0x443322 })), sh = dressed(m); assert.deepEqual(m.color.toArray(), [1, 1, 1], 'its own brown is gone');
  assert.deepEqual(sh.uniforms.shOwn.value.toArray(), leafGreen(0.18)); const red = dressed(shrubBody(mat('BF_shrub_mass_own_5b3a3c', { color: 0x5b3a3c }))).uniforms.shOwn.value; assert.ok(red.r > 1.5 * red.g, 'a red bush of a town keeps its red');
  for (const s of ['shLeaf(', 'diffuseColor.rgb = shOwn *', 'mat3(viewMatrix) * shLean']) assert.ok(sh.fragmentShader.includes(s), s);
  assert.ok(sh.vertexShader.includes('vShP = (shM * vec4(transformed, 1.0)).xyz')); assert.deepEqual(sh.uniforms.wxMat.value.toArray(), SURFACE.needle);
});

test('a body with a normal to each face is made round, once', () => {
  const g = new THREE.BoxGeometry(2, 2, 2), n = roundOff(g).attributes.normal, p = g.attributes.position;
  for (let i = 0; i < p.count; i++) for (let k = 0; k < 3; k++) assert.ok(Math.abs(n.array[i * 3 + k] - p.array[i * 3 + k] / Math.sqrt(3)) < 1e-6, 'at a corner it looks away from the middle');
  assert.equal(roundOff(g).attributes.normal, n);
});

test('no function of the shrubs or the weather is called before it is there', () => {
  // three draws nothing of a mesh whose shader does not compile: a hedge that used the weather's noise before its place was gone from the picture
  const chunk = { ...THREE.ShaderChunk }; joinChunks(chunk); const whole = s => s.replace(/^[ \t]*#include +<([\w\d./]+)>/gm, (_, n) => whole(chunk[n]));
  for (const m of [shrubBody(mat('ShrubCore_Yew')), shrubLeaf(mat('Leaf_Shrub_Yew')), shrubLeaf(mat('Leaf_Shrub_Boxwood'))]) {
    const text = whole(dressed(m).fragmentShader).replace(/\/\/.*$/gm, '').replace(/\/\*[^]*?\*\//g, ''), seen = new Set();
    for (const [, type, name] of text.matchAll(/(?:\b(float|vec[234]|void) +)?\b((?:wx|sh)[A-Z]\w*) *\((?! *\))/g)) { if (!seen.has(name)) assert.ok(type, `${m.name}: ${name} is called before it is declared`); seen.add(name); }
    assert.ok(seen.has('wxOpen'), 'the weather is in it'); if (/Core/.test(m.name)) assert.ok(seen.has('shLeaf'));
  }
});
