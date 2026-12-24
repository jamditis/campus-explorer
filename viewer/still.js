// The campus stands still. three.js brings the matrix of every object up in each picture and asks every object whether it
// shows: 18,000 objects, both versions of every square with them. Here the tiles are left out of the first, and the version
// that is not shown out of the second. What moves inside a tile (a door's leaf, a clock's hand) writes its own `matrix` and
// calls its own updateMatrixWorld(true): no picture does it for it. What moves outside the tiles is as it was.
import * as THREE from 'three';

/** Keep the matrix of `scene` as it is: one that is made again in each picture makes three.js do the same for all under it. */
export function stillScene(scene) { scene.updateMatrix(); scene.matrixAutoUpdate = false; }

/** A group for what stands still: a picture does not walk it. updateMatrixWorld(true) does. */
export function stillGroup(name) {
  const g = new THREE.Group(); g.name = name; g.matrixAutoUpdate = false;
  g.updateMatrixWorld = force => { if (force) THREE.Group.prototype.updateMatrixWorld.call(g, true); };
  return g;
}

/** Bring the matrices under `root` up once more, and leave them so. */
export function freeze(root) {
  root.updateMatrixWorld(true);
  root.traverse(o => { o.matrixAutoUpdate = false; });
}

/**
 * Put the parts of a full tile that hold no instances under one node, so that one `visible` takes them all out of the
 * walk while the far version is shown. The instanced plants stay beside it: trees.js shows and hides them by themselves.
 */
export function plainOf(root) {
  const plain = new THREE.Group(); plain.name = 'plain_meshes';
  const many = o => { let is = false; o.traverse(p => { is ||= !!p.isInstancedMesh; }); return is; };
  for (const o of root.children.filter(o => !many(o))) plain.add(o);
  root.add(plain); return plain;
}
