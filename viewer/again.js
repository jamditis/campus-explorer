// The picture that was just drawn, drawn again with one material for all: the pass that draws the normals, for the soft shadows in corners on High (look.js). three.js has
// just listed what stands in the view. To hide what this pass leaves out, and to list the rest, were two walks over every object of the scene for each picture:
// a sixth of the script time of a picture on High (measured at the plaza). Its list holds the few hundred that count.
import * as THREE from 'three';

/** `list(leave)`: `scene` holds what the last picture of `from` showed that is solid, but for what `leave` says; after the draw `done()` puts all back. */
export function createAgain(renderer, from) {
  const scene = new THREE.Scene(), seen = new Set(), back = []; scene.name = 'again'; scene.matrixAutoUpdate = scene.matrixWorldAutoUpdate = false;
  return {
    scene,
    list(leave) {
      const { opaque, transmissive } = renderer.renderLists.get(from, 0);
      for (const items of [opaque, transmissive]) for (const { object: o } of items) if (o.isMesh && !leave(o)) seen.add(o); // one of several materials stands in the list once for each
      for (const o of seen) if (o.children.length || !o.visible) { back.push([o, o.children, o.visible]); o.children = []; o.visible = true; } // its children stand in the list themselves. Hidden since: a page, by the shadow map (parts.js)
      scene.children = [...seen]; seen.clear();
    },
    done() { for (const [o, children, visible] of back) { o.children = children; o.visible = visible; } back.length = 0; scene.children = []; },
  };
}
