// The far country that Montclair and Bloomfield share: the land out to 29 km, the plain before New York and the city's
// towers (models/main/context.glb, plain.glb, skyline.glb). They come with the campus's tiles and hang in a group of their
// own, which neither place hides. A place with land of its own (away.js) leaves its box out of them, so that nothing stands
// twice; for the campus the lists of corners are as they came. docs/viewer/far-field.md
import * as THREE from 'three';
import { stillGroup } from './still.js';
import { netOf, outside, SKIRT } from './horizon-math.js';

const FILES = /(^|\/)(context|plain|skyline)\.glb$/, WHOLE = /^(skyline|plain)$/, LAND = /^(BD|TS)_farfield_/; // the tiles that are of the far country altogether, and the land's meshes in another (the full file has it in two parts, which three.js names after the shape, TS_; the light one in squares named BD_)

export function createHorizon(scene) {
  const full = new Map(), _p = new THREE.Vector3(); let group, hole = null, net = null, fill = null; // full: shape -> the corners that the file gave it, while a place is left out; net: heights of the land that the campus's far land leaves open (netOf), fill: its mesh
  /** Take `hole` out of all under `root`, or put back what was out. The land goes on under the edge of the place's own ground, which lies 1 to 8 m higher there, so that no gap opens between them. */
  function cut(root) {
    root.traverse(o => {
      const g = o.geometry; if (!g) return; const was = full.has(g) ? full.get(g) : g.index, all = was ?? { count: g.attributes.position.count, array: Uint32Array.from({ length: g.attributes.position.count }, (_, i) => i) }; // lamps are points without a list
      const at = g.attributes.position, left = hole && outside(all.array, o.isPoints ? 1 : 3, i => { _p.fromBufferAttribute(at, i).applyMatrix4(o.matrixWorld); return _p; }, hole, { over: LAND.test(o.name) }), now = left && left.length < all.count ? new THREE.BufferAttribute(left, 1) : was;
      if (g.index === now) return;
      g.dispose(); g.setIndex(now); if (now === was) full.delete(g); else full.set(g, was);
    });
  }
  /** The land west and north of the far land, and for a place also where the campus stands. It wears what the far land wears, so it waits for that. */
  function lay() {
    if (fill) { fill.removeFromParent(); fill.geometry.dispose(); fill = null; }
    let land = null; if (net) group.traverse(o => { if (o.isMesh && LAND.test(o.name)) land = o; }); if (!land) return;
    const { position, index } = netOf(net, hole ?? SKIRT), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setIndex(new THREE.BufferAttribute(index, 1)); g.computeVertexNormals();
    fill = new THREE.Mesh(g, land.material); fill.name = 'far_net'; fill.userData.filler = true; group.add(fill);
  }
  const open = () => { group = stillGroup('horizon'); scene.add(group); hole = fill = null; full.clear(); }; open();
  return {
    get group() { return group; },
    /** Whether the tile `file` holds some of it. */
    in: file => FILES.test(file),
    /** The part of a tile that is of the far country, apart from the rest: the tile itself, a group of its meshes, or null. Its meshes are drawn by themselves, for the pages of the parts (parts.js) go with the campus. */
    from(root) {
      if (WHOLE.test(root.name)) return root;
      const own = []; root.traverse(o => { if (o.isMesh && LAND.test(o.name)) own.push(o); }); if (!own.length) return null;
      const land = new THREE.Group(); land.name = 'far_land'; root.updateMatrixWorld(true);
      for (const o of own) { o.removeFromParent(); o.matrix.copy(o.matrixWorld); o.matrix.decompose(o.position, o.quaternion, o.scale); land.add(o); }
      return land;
    },
    add(root) { group.add(root); if (hole) cut(root); lay(); },
    /** Whether the net is wanted: the far land is in, and the net is not. */
    get open() { let land = false; if (!net) group.traverse(o => { if (LAND.test(o.name)) land = true; }); return land; },
    /** Close with `heights` (netOf) what the far land leaves open. They stay for the whole visit. */
    close(heights) { net = heights; lay(); },
    /** A tile goes, and `root`, its part of this (from), with it: a light version whose full one is in, or one let go of. */
    remove(root) { group.remove(root); root.traverse(o => { if (o.geometry) full.delete(o.geometry); }); lay(); },
    /** Leave the land of a place, `box` (horizon-math.js within), out of it, or nothing (null). */
    leaveOut(box) { hole = box; lay(); for (const root of group.children) if (root !== fill) cut(root); },
    /** Empty it: what was in it. */
    clear() { const old = group; scene.remove(old); open(); return old; },
  };
}
