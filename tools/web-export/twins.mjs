// Joins the meshes of a town square that are one thing in two: what was measured, and the guesses beside it (`_UNVERIFIED` in the name, tools/town/mesh.py).
// Same material, same kinds of points, same place: one mesh, which the viewer tests and draws once. It keeps the name that says UNVERIFIED, for a part of it is a
// guess; the raw model has the two apart.
import { joinPrimitives } from '@gltf-transform/functions';

const MOST = 65535; // points of a mesh that the viewer can draw from a page (viewer/parts.js)
/** The viewer picks a mesh's lighter triangle lists by the distance to its box (viewer/far-lists.js). A mesh whose box gets wider than ROOM metres on a side by the
 * joining comes in full from further off: twins with more than FEW triangles in such meshes stay apart. Counted for the town at three places of the timing:
 * the triangles drawn stay at those of the meshes apart, and 371 of 723 meshes go. */
const ROOM = 1, FEW = 500;
function early(prims) {
  const boxes = prims.map(p => { const a = p.getAttribute('POSITION'); return [a.getMin([]), a.getMax([])]; }), lo = [0, 1, 2].map(k => Math.min(...boxes.map(b => b[0][k]))), hi = [0, 1, 2].map(k => Math.max(...boxes.map(b => b[1][k])));
  return prims.reduce((n, p, i) => n + ([0, 2].some(k => boxes[i][0][k] - lo[k] > ROOM || hi[k] - boxes[i][1][k] > ROOM) ? p.getIndices().getCount() / 3 : 0), 0);
}
const plain = name => name.replace('_UNVERIFIED', '');

/** Joins the twins of a document whose equal materials are one already (dedup). Returns how many meshes went. */
export function joinTwins(doc) {
  const sets = new Map(); let gone = 0;
  for (const node of doc.getRoot().listNodes()) {
    const prims = node.getMesh()?.listPrimitives() ?? [], p = prims[0], m = p?.getMaterial();
    if (prims.length !== 1 || !p.getIndices() || p.getMode() !== 4 || node.listChildren().length || Object.keys(node.getExtras()).length) continue;
    const key = JSON.stringify([plain(node.getName()), doc.getRoot().listMaterials().indexOf(m), node.getWorldMatrix(), ...p.listSemantics().sort().map(s => [s, p.getAttribute(s).getElementSize(), p.getAttribute(s).getComponentType(), p.getAttribute(s).getNormalized()])]);
    if (!sets.has(key)) sets.set(key, []); sets.get(key).push(node);
  }
  for (const nodes of sets.values()) {
    const all = nodes.map(n => n.getMesh().listPrimitives()[0]);
    if (nodes.length < 2 || all.reduce((n, p) => n + p.getAttribute('POSITION').getCount(), 0) > MOST || early(all) > FEW) continue;
    const [first, ...rest] = nodes, one = joinPrimitives(all), name = nodes.map(n => n.getName()).find(n => n !== plain(n)) ?? first.getName();
    first.setName(name).setMesh(doc.createMesh(name).addPrimitive(one)); for (const n of rest) n.dispose();
    gone += rest.length;
  }
  return gone;
}
