import { test } from 'node:test';
import assert from 'node:assert/strict';
import { dirOf, resolveUri, imageUri, textureKey, createTextureShare, sharedBytes, newBytes, freeMaterials, materialKey, createMaterialShare, shareMaterials } from '../viewer/texshare.js';
import { Texture, SRGBColorSpace, MirroredRepeatWrapping, MeshStandardMaterial, Mesh, InstancedMesh, Group, BufferGeometry, Float32BufferAttribute } from '../vendor/three.module.js';

test('a tile resolves image URIs against its own folder, as the glTF spec says', () => {
  assert.equal(dirOf('t_0_0.glb'), '');
  assert.equal(dirOf('levels/1_0_0.glb'), 'levels/');
  assert.equal(resolveUri('./models/main/', 'tex/a.webp'), './models/main/tex/a.webp');
  assert.equal(resolveUri('./models/main/levels/', '../tex/a.webp'), './models/main/tex/a.webp');
  assert.equal(resolveUri('./models/main/' + dirOf('levels/t.glb'), '../tex/a.webp'), './models/main/tex/a.webp');
});

test('imageUri finds the image of a texture, through EXT_texture_webp, or null when it is embedded', () => {
  const json = {
    textures: [{ extensions: { EXT_texture_webp: { source: 1 } } }, { source: 0 }, { source: 2 }],
    images: [{ bufferView: 3, mimeType: 'image/png' }, { uri: '../tex/a.webp' }, { uri: 'data:image/png;base64,AA' }],
  };
  assert.equal(imageUri(json, 0), '../tex/a.webp');
  assert.equal(imageUri(json, 1), null);
  assert.equal(imageUri(json, 2), null);
  assert.equal(imageUri(json, 9), null);
});

test('one texture key per image and way of sampling it', () => {
  const a = new Texture(), b = new Texture();
  a.colorSpace = b.colorSpace = SRGBColorSpace;
  assert.equal(textureKey('u', a), textureKey('u', b));
  assert.notEqual(textureKey('u', a), textureKey('v', a));
  b.wrapS = MirroredRepeatWrapping; assert.notEqual(textureKey('u', a), textureKey('u', b));
  const c = new Texture(); c.colorSpace = SRGBColorSpace; c.repeat.set(2, 2); assert.notEqual(textureKey('u', a), textureKey('u', c));
  const d = new Texture(); assert.notEqual(textureKey('u', a), textureKey('u', d)); // a normal map is not sRGB
});

test('a shared texture is disposed with its last tile, not its first', () => {
  const share = createTextureShare(), disposed = [];
  const tex = n => ({ n, dispose() { disposed.push(n); } });
  const t1 = tex(1), t2 = tex(2);
  assert.equal(share.acquire('tileA', 'k', t1), t1);
  assert.equal(share.acquire('tileB', 'k', t2), t1); // the second tile gets the first one's texture
  assert.equal(share.acquire('tileA', 'k', t1), t1); // twice from one tile counts once
  assert.ok(share.has(t1)); assert.ok(!share.has(t2));
  share.release('tileA'); assert.deepEqual(disposed, []);
  share.release('tileB'); assert.deepEqual(disposed, [1]);
  assert.equal(share.size, 0);
  share.acquire('tileC', 'k', t2); share.acquire('tileC', 'j', t1); share.clear();
  assert.deepEqual(disposed.sort(), [1, 1, 2]);
  assert.equal(share.size, 0);
});

test('a tile that leaves frees its own materials and maps, not the material that all tiles share', () => {
  const freed = [], thing = (name, more = {}) => ({ name, userData: {}, ...more, dispose() { freed.push(name); } });
  const share = createTextureShare(), common = thing('common map'); share.acquire('another tile', 'k', common);
  freeMaterials([
    thing('wall', { map: thing('its own map'), normalMap: common }),
    thing('crown', { map: thing('crown map'), userData: { shared: true } }), // freed, its shader would go, and compile again in the next frame
  ], ['map', 'normalMap', 'alphaMap'], share);
  assert.deepEqual(freed, ['its own map', 'wall']);
});

test('shared image bytes count once in the total, and once when they arrive', () => {
  const sizes = { 'tex/a.webp': 100, 'tex/b.webp': 7 };
  const tiles = [{ tex: ['tex/a.webp', 'tex/b.webp'] }, { tex: ['tex/a.webp'] }, {}];
  assert.equal(sharedBytes(tiles, sizes), 107);
  assert.equal(sharedBytes([tiles[1]], sizes), 100);
  const seen = new Set();
  assert.equal(newBytes(tiles[1], seen, sizes), 100);
  assert.equal(newBytes(tiles[0], seen, sizes), 7);
  assert.equal(newBytes(tiles[0], seen, sizes), 0);
  assert.equal(newBytes({ tex: ['tex/missing.webp'] }, seen, sizes), 0); // an older manifest without sizes
});

const brick = (more = {}) => Object.assign(new MeshStandardMaterial({ name: 'Brick', color: '#884433', roughness: 0.8 }), { userData: { cat: 'brick', tp: 'brick' }, onBeforeCompile() {}, customProgramCacheKey: () => 'tp_n' }, more);

test('two materials are one when all that they say of their look, their shader and their pictures is the same', () => {
  const map = new Texture(), same = materialKey(brick({ map })); assert.equal(materialKey(brick({ map })), same);
  const drawn = brick({ map }); drawn.addEventListener('dispose', () => {}); drawn.needsUpdate = true; assert.equal(materialKey(drawn), same, 'one that the renderer has drawn is still the same');
  for (const [what, m] of Object.entries({
    name: brick({ map, name: 'Brick_old' }), number: brick({ map, roughness: 0.81 }), side: brick({ map, side: 2 }), picture: brick({ map: new Texture() }), 'no picture': brick(),
    category: brick({ map, userData: { cat: 'brick', tp: 'stone' } }), shader: brick({ map, customProgramCacheKey: () => 'tp_n_in' }), offset: brick({ map, polygonOffset: true, polygonOffsetUnits: -4 }),
  })) assert.notEqual(materialKey(m), same, what);
  const red = brick({ map }); red.color.r += 1e-4; assert.notEqual(materialKey(red), same, 'colour'); const pushed = brick({ map }); pushed.normalScale.y = -1; assert.notEqual(materialKey(pushed), same, 'relief');
});

test('a material that look.js changes later, or whose shader holds a number of its tile, stays on its own', () => {
  assert.equal(materialKey(brick({ userData: { lampDay: 0 } })), null, 'the glass of a lamp: look.js lights those of the tiles it knows');
  assert.equal(materialKey(brick({ userData: { sway: true } })), null, 'leaves: the foot they sway from is in the shader');
  assert.equal(materialKey(brick({ userData: { shared: true } })), null, 'one for all tiles already');
  assert.equal(materialKey(brick({ onBeforeRender() {} })), null, 'a hook that the key of the program does not tell');
});

test('tiles wear one material where theirs are equal, and it goes with the last of them', () => {
  const freed = [], share = createMaterialShare(), tile = (...mats) => { const g = new Group(); for (const m of mats) { m.addEventListener('dispose', () => freed.push(m)); g.add(new Mesh(new BufferGeometry(), m)); } return g; };
  const [a, b, c] = [tile(brick(), brick()), tile(brick(), brick({ roughness: 0.5 })), tile(brick())], worn = g => g.children.map(o => o.material), first = worn(a)[0];
  for (const g of [a, b]) shareMaterials(g, share);
  assert.deepEqual(worn(a), [first, first]); assert.equal(worn(b)[0], first); assert.notEqual(worn(b)[1], first); assert.equal(share.size, 2); assert.equal(first.userData.common, true);
  assert.deepEqual(share.release(a), [], 'the other tile wears it still'); shareMaterials(c, share); assert.equal(worn(c)[0], first);
  assert.deepEqual(share.release(b), [worn(b)[1]]); assert.deepEqual(share.release(c), [first]); assert.equal(share.size, 0); assert.deepEqual(share.release(c), []); assert.equal(first.userData.common, undefined, 'its own again: freeMaterials frees it');
  shareMaterials(a, share); assert.deepEqual(share.clear(), [first]); assert.equal(share.size, 0); assert.deepEqual(freed, [], 'who asks frees them');
});

test('a mesh that needs another program does not wear the same material: it would be compiled anew at each change', () => {
  const share = createMaterialShare(), geo = (size = 0) => { const g = new BufferGeometry(); if (size) g.setAttribute('color', new Float32BufferAttribute(new Float32Array(size), size)); return g; };
  const all = [new Mesh(geo(), brick()), new InstancedMesh(geo(), brick(), 1), new Mesh(geo(3), brick({ vertexColors: true })), new Mesh(geo(4), brick({ vertexColors: true })), new Mesh(geo(4), brick())], root = new Group().add(...all);
  shareMaterials(root, share); assert.equal(new Set(all.map(o => o.material)).size, 4); assert.equal(all[4].material, all[0].material, 'colours that it does not read are no difference');
  const other = new Group().add(new Mesh(geo(), brick())); shareMaterials(other, share, 'sw_'); assert.notEqual(other.children[0].material, all[0].material, 'nor do tiles of another kind (look.js seeThrough)');
  const both = brick(), one = new Group().add(new Mesh(geo(), both), new InstancedMesh(geo(), both, 1)), two = new Group().add(new InstancedMesh(geo(), brick(), 1)), again = createMaterialShare();
  shareMaterials(one, again); shareMaterials(two, again); assert.equal(two.children[0].material, both); assert.deepEqual(again.release(one), [], 'worn in two ways, it goes with the last of either'); assert.deepEqual(again.release(two), [both]);
});

test('a copy that look.js made of a common material stays when a tile leaves', () => {
  const share = createMaterialShare(), a = new Group().add(new Mesh(new BufferGeometry(), brick())), b = new Group().add(new Mesh(new BufferGeometry(), brick())), freed = [];
  shareMaterials(a, share); shareMaterials(b, share); const lit = a.children[0].material.clone(); assert.equal(lit.userData.common, true); lit.dispose = () => freed.push('lit');
  a.children[0].material = b.children[0].material = lit; freeMaterials([lit, ...share.release(a)], ['map'], createTextureShare()); assert.deepEqual(freed, []);
});
