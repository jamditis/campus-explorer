// viewer/house-windows.js: the grid of windows on a mesh of bare walls. No browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three'), { layWindows } = await import('../viewer/house-windows.js');

test('a wall gets its grid of windows by its size in metres, whatever scale the file packs it in', () => {
  const at = scale => {
    const g = new THREE.BufferGeometry(), P = [0, 0, 0, 12, 0, 0, 12, 6, 0, 0, 6, 0].map(v => v / scale); // a wall 12 m long and 6 m high
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    let freed = 0; g.addEventListener('dispose', () => freed++);
    const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial()); o.scale.setScalar(scale); o.updateMatrixWorld(true);
    layWindows(o); assert.equal(freed, 1); assert.equal(o.geometry.index, null); assert.ok(o.geometry.attributes.normal); assert.equal(o.material.userData.panes, true);
    return o.geometry.attributes.pane;
  };
  const pane = at(1), packed = at(0.01);
  assert.equal(pane.count, 6); assert.equal(pane.itemSize, 2); assert.ok(pane.array.every(v => v >= 0));
  packed.array.forEach((v, i) => assert.ok(Math.abs(v - pane.array[i]) < 1e-3));
});
