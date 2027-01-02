// The grid of windows (viewer/house-math.js) laid on a mesh of bare walls, for the wall's shader (look.js cityLights): the
// campus's far houses (viewer/scenery.js) and the land past Bloomfield (tools/town/outskirts.py, category `farwall`).
import * as THREE from 'three';
import { houseCells } from './house-math.js';

/** Single triangles in place of `o`'s geometry, each corner with its place in the grid of its wall. `o.matrixWorld` is up to date. */
export function layWindows(o) {
  const g = o.geometry.toNonIndexed(), p = g.attributes.position, at = new THREE.Vector3(), P = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) at.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray(P, i * 3); // the file's numbers are packed
  if (!g.attributes.normal) g.computeVertexNormals();
  g.setAttribute('pane', new THREE.BufferAttribute(houseCells(P), 2)); o.material.userData.panes = true;
  o.geometry.dispose(); o.geometry = g;
}
