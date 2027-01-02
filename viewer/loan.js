// The points of a town square lie in the page a second time beside those on the graphics chip: rays, walls and heights read them there. Far
// from the visitor nobody does, so a phone lets them go (town-squares.js says when). The lists of corners stay, as a mesh changes them with its distance.

import * as THREE from 'three';

const holderOf = a => a.data ?? a; // several attributes can lie in one array
/** The arrays with the places of the points of a file that was just read, in its order. */
export function placesIn(root) { const out = new Set(); root.traverse(o => { if (o.isMesh && !o.isInstancedMesh) out.add(holderOf(o.geometry.attributes.position)); }); return [...out]; }
/** What a ray meets of a mesh that has only its places in the page: a mesh of those, where it stands. */
export function rayMesh(mesh) {
  const { index, attributes: { position }, boundingBox } = mesh.geometry, g = new THREE.BufferGeometry().setAttribute('position', position).setIndex(index); g.boundingBox = boundingBox;
  const out = new THREE.Mesh(g, mesh.material); out.matrixWorld = mesh.matrixWorld; return out;
}

/**
 * The points of a dressed `root`; `places`: placesIn of it, asked before it was dressed. `lend()` lets an array go as soon as the chip has it; `back(places)` puts those of the
 * same file, read again, where they were: a ray needs no more, and the chip keeps the rest. What the dressing made itself (the slopes of a roof) is in no file, so its places stay in the page.
 */
export function createLoan(root, places) {
  let out = false, there = 0; const own = new Set(places), all = new Map(); // array holder -> whether the chip has it
  root.traverse(o => {
    if (!o.isMesh || o.isInstancedMesh) return; const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); if (!g.boundingBox) g.computeBoundingBox();
    for (const [name, a] of Object.entries(g.attributes)) { const h = holderOf(a); if (all.has(h) || (name === 'position' && !own.has(h))) continue; all.set(h, false); h.onUpload(function () { if (!all.get(h)) there++; all.set(h, true); if (out) this.array = null; }); }
  });
  return {
    /** The chip has some of it: there is something to let go. */
    get drawn() { return there > 0; },
    lend() { out = true; for (const [h, up] of all) if (up) h.array = null; },
    back(fresh) { if (fresh.length !== places.length) throw new Error('another file'); out = false; places.forEach((h, i) => { h.array ??= fresh[i].array; }); },
    /** The page has all of it, for a chip that has nothing: not so any more once it was lent, as only places come back. */
    get whole() { return [...all.keys()].every(h => h.array); },
    /** The graphics context was lost: the chip has none of them. */
    lost() { there = 0; for (const h of all.keys()) all.set(h, false); },
    /** Bytes that the page has of them now. */
    get bytes() { let n = 0; for (const h of all.keys()) n += h.array?.byteLength ?? 0; return n; },
  };
}
