// Fewer triangles for what is far away: a mesh of Bloomfield's squares brings lighter triangle lists over the same points
// (tools/web-export/town_levels.mjs). It is drawn with the lightest whose error is under a pixel. Only the draw sees that list: the
// walker, a pick, the windows and the lamps always have the full one. From high up a mesh of thin parts alone (kerbs, trim, wires) is not drawn:
// the file says in `gone` how many metres a pixel is wide where nobody misses it, and look.js (cull) asks.
import * as THREE from 'three';

/** Metres that a list may be off, by level (LISTS in town_levels.mjs). */
export const ERRORS = [0.12, 0.25, 0.5];
/** The level for a mesh `away` metres off, -1 for the full list. `sharp`: pixels that a metre fills at a distance of a metre. */
export function levelAt(away, sharp) { let k = -1; while (k + 1 < ERRORS.length && ERRORS[k + 1] * sharp < away) k++; return k; }

/** Pixels that a metre fills at a distance of a metre: `high` pixels from top to bottom, through a lens of `fov` degrees. */
export const sharpness = (fov, high) => high / 2 / Math.tan(fov * Math.PI / 360);

const NOTHING = new THREE.BufferAttribute(new Uint16Array(0), 1);
/** The lists of a file that was just read (GLTFLoader's `parser`) go to their geometries. */
export async function readLists(scene, parser) {
  const jobs = new Set(); scene.traverse(o => { if (o.isMesh && o.geometry.userData.far) jobs.add(o.geometry); });
  await Promise.all([...jobs].map(async g => { const { far, ...rest } = g.userData; g.userData = { ...rest, lists: await Promise.all(far.map(i => (i === null ? null : i < 0 ? NOTHING : parser.getDependency('accessor', i)))) }; }));
}

const _size = new THREE.Vector2(), _box = new THREE.Box3();
/** The meshes of a dressed `root` that stands still are drawn with their lists. */
export function drawFar(root) {
  root.traverse(o => {
    const lists = o.isMesh && !o.isInstancedMesh && !Array.isArray(o.material) && o.geometry.userData.lists; if (!lists) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    const box = _box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld).clone(), before = o.onBeforeRender, after = o.onAfterRender; let full = null;
    o.onBeforeRender = function (renderer, scene, camera, geometry, ...rest) {
      before.call(this, renderer, scene, camera, geometry, ...rest); if (!camera.isPerspectiveCamera) return; // the map is drawn with all
      const target = renderer.getRenderTarget(), high = target ? target.height : renderer.getDrawingBufferSize(_size).y, k = levelAt(box.distanceToPoint(camera.position), camera.projectionMatrix.elements[5] * high / 2), list = k < 0 ? null : lists[k];
      if (list) { full = geometry.index; geometry.index = list; }
    };
    o.onAfterRender = function (renderer, scene, camera, geometry, ...rest) { if (full) { geometry.index = full; full = null; } after.call(this, renderer, scene, camera, geometry, ...rest); };
  });
}
/** Before the geometry goes: three.js frees the buffers of its attributes, so its lists go as such. */
export function freeLists(geometry) { geometry.userData.lists?.forEach((list, k) => { if (list && list !== NOTHING) geometry.attributes[`far${k}`] = list; }); }
