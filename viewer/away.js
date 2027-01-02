// Another place in the campus's scene: Bloomfield (viewer/bloomfield.js). Its roots stand in the same Three.js scene; the
// campus's groups stay in it but hidden, and the campus's per-frame work pauses.

import { aside } from './aside.js';
import { drawFar, freeLists } from './far-lists.js';
import { ceilingOver } from './flight-math.js';
import { stillGroup, freeze } from './still.js';
import { createMaterialShare, freeMaterials, shareMaterials } from './texshare.js';

// what stays in the scene while the campus is hidden (three's Sky says isSky, its type is 'Mesh'); the trees (trees.js) show those of the place that is shown
const KEEP = o => o.isLight || o.isSky || /^(horizon|night_sky|avatar|wx_|tree_impostors|grown_|far_trees|grass_tufts|lamp_glow)/.test(o.name || '');
const PICTURES = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap'];

/** `trees`: the trees of the page (trees.js); `props`: the street kit's (props.js). */
export function createAway(app, { trees, props }) {
  const ground = stillGroup('away'); // the roots hang here: they stand still, as the campus's tiles do (still.js)
  const materials = createMaterialShare(), pictures = new WeakMap(); // one material for all the roots that wear an equal one, until the last of them goes; root -> the pictures of its own file
  let held = [], saved = null, roots = [], bare = []; const planted = new Set(); // held: the campus's groups; saved: its bounds, limit, spawn, labels, map; bare: roots whose trees and lamps do not stand yet; planted: the names of those whose trees do: a root that comes again (remove) brings no second ones

  /** A loaded root as the campus's own tiles are: from the file comes only where each tree stands, how large it is and of what kind; and its materials are the campus's (textures, wet and snow, the windows' lights). What only counts is done beside the page (aside.js), and the rest in pieces: `turn(job)` does one when its turn comes, and throws to end the work. */
  async function dress(root, turn = async job => job()) {
    note(root);
    root.updateMatrixWorld(true); const list = root.userData.treeList, [listed] = await Promise.all([list ? aside('trees', { list }) : null, app.look.roundApart(root)]);
    await turn(() => trees.prepare(root, listed)); await turn(() => props.dress(root)); await app.look.decorateApart(root, turn);
    await turn(() => shareMaterials(root, materials));
  }

  /** The campus goes, and `place` is there: { id, bounds, limit, spawn, places } (`places`: what its labels and the search name; `arrival`: its start, for who arrives, the button of the place and a walk from above; without one `spawn`) with the `list` of its dressed roots; more can come later (add). `placed` runs before the visitor stands there, or where `stand` puts them; `level(x, z)`: the height of its land, and `usual` the one of most of it; `land`: its rectangle in the far country (horizon.js); `squares`: which of it is in (town-squares.js). */
  async function enter({ id, bounds, usual, limit, spawn, arrival = spawn, placed, places, level = null, squares = null, land = null, stand = null, beforeLanding = null, modelDate = null }, list) {
    saved = { bounds: app.bounds.clone(), limit: app.limit, spawn: app.spawn, home: app.home, land: app.land, places: app.places, rooms: app.roomPlaces };
    held = app.scene.children.filter(o => !KEEP(o) && !list.includes(o)).map(o => { const was = o.visible; o.visible = false; return [o, was]; });
    app.scene.add(ground); app.world.holdCampus(true); app.world.useGuest({ level, squares, land });
    app.away = id; app.land = usual; app.modelDate = modelDate; document.body.classList.add('away'); app.emit('away', { place: id }); roots = [];
    for (const root of list) take(root);
    placed?.(); show();
    app.bounds.min.set(...bounds.min); app.bounds.max.set(...bounds.max);
    app.limit = { ...limit, y1: ceilingOver(bounds.min[1], Math.max(bounds.max[0] - bounds.min[0], bounds.max[2] - bounds.min[2])) }; app.home = { x: arrival.x, y: arrival.y, z: arrival.z }; // is in from the first moment; the start can still be on its way
    app.spawn = () => ({ ...arrival, face: arrival.lookAt });
    name(places, []);
    app.emit('ground', { fresh: true }); // the map is of this place now
    equip();
    if (stand) { await stand(); return; }
    if (beforeLanding) await beforeLanding();
    const { x, y, z, lookAt } = arrival; // the floor by its height: from above, a platform's roof is the ground
    await app.setMode('walk', { at: { x, y, z } });
    app.player.faceToward(lookAt.x, lookAt.z);
    app.player.pitch = Math.atan2(lookAt.y - y - 1.65, Math.hypot(lookAt.x - x, lookAt.z - z));
    app.player.refresh();
  }
  /** What they know of the campus: at once, or when the visitor is back there. */
  function nameCampus(places, rooms) { if (saved) Object.assign(saved, { places, rooms }); else name(places, rooms); }
  /** What the labels and the search know. */
  function name(places, rooms) { app.places = places; app.roomPlaces = rooms; app.emit('places'); }
  function take(root) {
    root.visible = true; if (!root.parent) ground.add(root);
    freeze(root); drawFar(root); app.world.addGuest(root); app.clocks.add(root); app.doors.add(root, { shut: true }); roots.push(root);
  }
  /** The trees and the lamps of all the roots, and a new shadow map. */
  function show() { app.look.visit(roots); trees.visit(roots); for (const r of roots) planted.add(r.name); props.visit(roots); app.look.invalidateShadows(); app.invalidate(); }
  /** One more root of the place that is shown; its trees, lamps and props stand with the next `plant()`, which several roots can share. */
  function add(root) { take(root); bare.push(root); app.look.invalidateShadows(); app.invalidate(); app.emit('ground', { fresh: false }); }
  async function plant(turn = async job => job()) { // `turn(job)`: as for dress
    if (!bare.length) return; const come = bare.filter(r => !planted.has(r.name)); for (const r of bare) planted.add(r.name); bare = [];
    await turn(() => app.look.visit(roots)); await trees.join(come, turn); await turn(() => props.visit(roots));
    await turn(() => { app.look.invalidateShadows(); app.invalidate(); app.emit('ground', { fresh: false }); }); equip();
  }
  /** The street kit came after squares that are shown: its props come in beside them. */
  async function equip() {
    const late = roots.map(root => [root, props.missed(root)]).filter(([, own]) => own); if (!late.length) return;
    await props.ready();
    for (const [root, own] of late) { await dress(own); if (roots.includes(root)) add(own); else dispose(own); }
    await plant();
  }
  app.on('kit', equip);

  /** One root goes, with the props that came after it (equip), and its trees stay: the same comes again (add). */
  function remove(root) { const gone = roots.filter(r => r === root || r.name === `${root.name}_props`); roots = roots.filter(r => !gone.includes(r)); bare = bare.filter(r => !gone.includes(r)); for (const r of gone) { app.world.dropGuest(r); dispose(r); } app.look.visit(roots); props.visit(roots); app.look.invalidateShadows(); app.invalidate(); }

  /** What only a near eye sees of a root that is here (gutters): drawn, but nobody walks into it, and it has no lamps, trees or clocks. */
  function trim(root) { note(root); root.updateMatrixWorld(true); app.look.decorate(root); shareMaterials(root, materials); ground.add(root); freeze(root); roots.push(root); }

  /** The other place goes for good, and the campus comes back with the eye at `stop`. */
  function leave(stop) {
    app.look.visit(null); app.world.clearGuest(); for (const root of roots) dispose(root);
    app.scene.remove(ground); roots = []; bare = []; planted.clear(); app.away = null; app.modelDate = null; if (saved) app.land = saved.land; document.body.classList.remove('away'); app.emit('away', { place: null });
    if (saved) {
      app.bounds.copy(saved.bounds); app.limit = saved.limit; app.spawn = saved.spawn; app.home = saved.home;
      name(saved.places, saved.rooms); saved = null; // with what came while the campus was away (nameCampus)
    }
    look(stop); for (const [o, v] of held) o.visible = v;
    held = []; app.world.holdCampus(false); trees.leave(); props.visit(null); app.emit('ground', { fresh: true });
    app.look.invalidateShadows(); app.invalidate();
  }
  /** The eye of a visitor who stands at `stop`, looking along the platform. */
  function look({ x, y, z, face }) {
    const eye = y + 1.65;
    app.camera.position.set(x, eye, z); app.camera.lookAt(face.x, eye, face.z);
  }
  /**
   * The visitor stands at `stop` of the campus. The platform's floor is known by its height, not asked for from above, where the canopy lies over it. A phone does not hold the
   * platform yet, only the squares near the visitor: the walk waits for it (player.js teleport), and the eye is there before that, as the other place lies under the campus's ground.
   */
  async function land(stop) {
    const { name, x, y, z } = stop;
    app.cancelFly(); look(stop); await app.setMode('walk', { at: { x, y, z } }); // the walker looks where the camera does
    const p = app.player.position; // where the campus begins, if the platform's files did not come
    if (app.player.placed && Math.hypot(p.x - x, p.z - z) < 2) app.say(`${name} station.`);
  }

  /** The pictures that came with the file of `root`: they go with it. All others are look.js's, and the campus wears them too. */
  function note(root) {
    const own = new Set(); root.traverse(o => { for (const m of [].concat(o.material ?? [])) for (const k of PICTURES) if (m?.[k]) own.add(m[k]); });
    pictures.set(root, own);
  }
  function dispose(root) {
    app.clocks.forget(root); app.doors.forget(root); app.look.forget(root);
    const mats = new Set(), own = pictures.get(root);
    root.traverse(o => { if (!o.isMesh) return; freeLists(o.geometry); o.geometry.dispose(); for (const m of [].concat(o.material)) if (m) mats.add(m); });
    freeMaterials(new Set([...mats, ...materials.release(root)]), PICTURES, { has: t => !own?.has(t) }); // a common material goes with the last root that wears it
    root.removeFromParent();
  }
  /** The trees of the land round the place (trees.js addFar); they show while it does. */
  const wood = rows => trees.addFar(rows, 'guest');

  return { props, wood, dress, enter, add, remove, plant, trim, leave, land, nameCampus, drop: dispose }; // drop: a dressed root that did not come into the scene
}
