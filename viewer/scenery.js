// Scenery the export leaves to the viewer: the trees (trees.js), far-field trees and land
// cover on the 4 km ground (full or light), trees lowered onto the ground, grass tufts near the camera, and the swap
// between full tiles and their lighter levels. Everything here runs only when the camera moved, so a still
// view costs nothing, and nothing goes to the GPU, nor is a shadow map asked for, that is as it was.
import * as THREE from 'three';
import { createTrees } from '../trees.js';
import { aside } from './aside.js';
import { upload } from './treecards.js';
import { isSkirt } from './schedule.js';
import { zonedParts } from './sun.js';
import { dayOf, seasonAt } from './season-math.js';
import { TENDER, frosted } from './winter-props.js';
import { farRows } from './trees-math.js';
import { evenGround } from './shadow-math.js';
import { layWindows } from './house-windows.js';
import { createTufts, MOST, REACH, STEP } from './tuft-math.js';
import { bring, bringOr, fetchBytes } from './fetching.js';

const REFRESH_MS = 250;            // levels, grass and the ground under the eye while the camera moves
const JUMP = 100;                  // m between two looks down: another place, not the way there
const GRASS_FAST = 4;              // no new tufts while the camera goes farther than this between two looks (m): 16 m/s
const GRASS_MS = 7, GRASS_STEP_MS = 3, GRASS_SHOW_MS = 250; // a frame's time for the first tufts of a place, for those of a step on, and how often the first ones show
const GRASS_MAX_HEIGHT = 14;       // no tufts when the camera is higher than this above the ground
const GRASS_RETRIES = 30, GRASS_RETRY_MS = 1000; // asking again while the ground under the camera has no collision yet
const DOWN = new THREE.Vector3(0, -1, 0);

/**
 * Give the skirt's meshes the material `make` returns, the same as the main model's ground (ground-look.js LAWN, lawn texture,
 * land shader), so where that ground ends and the skirt takes over the two are one surface at any distance. One material
 * for all pieces of the skirt: they are drawn one after the other without a change.
 */
export function coverSkirt(root, make) {
  let ground = null;
  root.traverse(o => { if (o.isMesh && /skirt/i.test(o.name + (o.parent?.name || ''))) o.material = ground ??= make(); });
}

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ prepare(root, tile, turn, opts): Promise<void>, release(root): void, trees: object, followSeason(): Promise<void>, readonly farTreesIn: boolean, readonly grass: number }}
 */
export function createScenery(app) {
  const { scene, camera } = app;
  // trees that have just grown come in over their cards: the view draws again, and the shadows with it
  const trees = createTrees(app, fresh => { if (fresh) app.look.invalidateShadows(); app.invalidate(); });
  let manifest = null, base = '', moved = true, fresh = true, last = 0, run = 0, scale = 1; // scale: the resolution that the levels were last looked at for
  let farWant = '', farIn = false; // the run and the file of the town's trees asked for; their list is in, or its load failed

  // ---- land cover (from OpenStreetMap, tools/web-export/landcover.py) on the 4 km skirt: look.js draws it by
  // position, the same on the skirt and the model's own ground (look.lawnGround) ----
  const applyLandcover = root => coverSkirt(root, () => app.look.lawnGround(new THREE.MeshStandardMaterial({ roughness: 0.95, envMapIntensity: 0.3 })));

  /** The far houses come without normals (tools/web-export/ground_far.mjs): each face gets its own, and each wall its grid of windows (house-math.js). */
  function flatNormals(root) {
    root.updateWorldMatrix(true, true); root.traverse(o => {
      if (!o.isMesh || o.geometry.attributes.normal) return;
      layWindows(o);
      o.material.flatShading = false; // the loader sets it for geometry without normals
    });
  }

  /** Called by the world for every tile, for each `level` of a square or of the land (`tile`: the square, the land's tile), and for what stands in for a tile (`standIn`: the light town), before it joins the scene: in pieces, each in a `turn(job)` of its own; what only counts is done beside the page (aside.js). */
  async function prepare(root, tile, turn, { level = 0, standIn = false } = {}) {
    // each level brings the list of its square's trees (tools/web-export/levels.mjs), whichever comes first: they stand without the full tiles
    if (level) {
      await turn(() => { root.updateMatrixWorld(true); root.traverse(o => { const g = o.geometry, room = g?.attributes._room; if (room) { g.setAttribute('room', room); g.deleteAttribute('_room'); } }); }); // the light behind a pane (window-math.js), by the loader's name for it
      if (app.covered) await turn(() => app.look.decorate(root, level)); else await app.look.decorateApart(root, turn, { level, here: true }); // under the cover nobody sees a halt, and beside the page a tile would stand in line behind pictures
      await turn(() => { if (drawBeds(root)) beds.add(root); trees.addLists(root.userData.treeLists); if (isSkirt(tile) && manifest?.landcover) applyLandcover(root); }); return;
    }
    await turn(() => { if (tile.file === 'far_houses.glb') flatNormals(root); root.updateMatrixWorld(true); });
    const list = !app.covered && root.userData.treeList, listed = list ? await aside('trees', { list }) : null;
    await turn(() => trees.prepare(root, listed)); // before it is decorated: the file's own trees leave the scene, and the viewer's stand in their places
    if (app.covered) await turn(() => app.look.decorate(root)); else await app.look.decorateApart(root, turn, { here: true });
    if (standIn) return;
    await turn(() => {
      if (drawBeds(root)) beds.add(root);
      if (tile.file === 'far_houses.glb') root.traverse(o => { if (o.material) { o.material.envMapIntensity = 0.25; o.material.roughness = 0.95; } });
      if (isSkirt(tile) && manifest?.landcover) applyLandcover(root);
    });
  }
  function release(root) { trees.remove(root); beds.delete(root); }

  // ---- the campus's flower beds: their tender plants are not drawn in winter (viewer/winter-props.js) ----
  const beds = new Set(); let bare = false; // the roots of the tiles that have such plants; tiles share equal materials (texshare.js), so they are asked each time
  function drawBeds(root) {
    let any = false; root.traverse(o => { for (const m of [].concat(o.material ?? [])) if (TENDER.test(m.name)) { any = m.userData.tender = true; m.visible = !bare; } });
    return any;
  }
  function dateBeds(day) {
    if (frosted(day) === bare) return; bare = !bare;
    beds.forEach(drawBeds);
    if (beds.size) { app.look.invalidateShadows(); app.invalidate(); }
  }

  const idle = fn => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 500 }) : setTimeout(() => fn({ timeRemaining: () => 8 }), 30));

  // ---- grass tufts near the camera on lawn surfaces (Medium and High): each at its place in the world (viewer/tuft-math.js), so a step on asks only for the ground that is new ----
  const grass = (() => {
    const pos = [], col = [], nrm = [];
    for (let i = 0; i < 7; i++) {
      const a = Math.random() * Math.PI * 2, r = Math.random() * 0.12, x = Math.cos(a) * r, z = Math.sin(a) * r;
      // mown lawn: blades 3 to 7 cm high and 5 to 9 mm wide (UNVERIFIED, set by eye)
      const w = 0.0025 + Math.random() * 0.002, h = 0.03 + Math.random() * 0.04, lean = (Math.random() - 0.5) * 0.03, d = Math.random() * Math.PI;
      const dx = Math.cos(d) * w, dz = Math.sin(d) * w;
      // each blade twice, once per winding, both lit as the lawn under it (normal up): a double-sided material
      // turns the normal down on the back face, which drew half the blades black (#295)
      pos.push(x - dx, 0, z - dz, x + dx, 0, z + dz, x + lean, h, z + lean * 0.5, x + dx, 0, z + dz, x - dx, 0, z - dz, x + lean, h, z + lean * 0.5);
      // the lawn's own tone (the land shader below) a little darker at the root and lighter at the tip
      for (let k = 0; k < 2; k++) { col.push(0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 1.15, 1.15, 1.05); nrm.push(0, 1, 0, 0, 1, 0, 0, 1, 0); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    // drawn by the same land shader as the lawn under it, so a blade has the ground's tone wherever it stands
    const mesh = new THREE.InstancedMesh(g, app.look.lawnGround(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, envMapIntensity: 0.3 })), MOST);
    mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 3), 3); // from the start, or the first tuft would ask for a new shader
    mesh.count = 0; mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.name = 'grass_tufts'; mesh.userData.blades = true; scene.add(mesh); return mesh;
  })();
  let grassAt = null, grassJob = null, grassRetry = 0, grassTries = 0, groundY = null; const groundAt = new THREE.Vector3(Infinity, 0, 0); // of the last look down in flight
  const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _from = new THREE.Vector3(), eye = new THREE.Vector3(Infinity, 0, 0);
  let hidden = false; // some lawn lies under a mesh whose collision is not built yet
  // Only ground whose collision is already built is asked, so this never stalls. The ray passes the other meshes, so the lawn that it finds may lie under a plaza's paving (the site
  // build lowers lawn there, #295), and what it finds instead of lawn may have lawn over it: nobody knows until they are built.
  const tufts = createTufts((x, z, top) => {
    if (app.look.onStreet?.(x, z)) return null; // a street past campus is drawn on the lawn itself
    const hit = app.world.raycast(_from.set(x, top, z), DOWN, 800, { builtOnly: true }), m = hit && [].concat(hit.object.material)[0], lawn = m?.userData.tp === 'grass' && hit.normal.y >= 0.7;
    if (app.world.unbuiltOver(hit?.point ?? _p.set(x, -Infinity, z))) { hidden ||= lawn; return undefined; }
    return lawn ? hit.point.y : null;
  });
  /** The ground has changed: the tufts are laid anew, also for a visitor who stands still. */
  const layAnew = () => { tufts.forget(); grassAt = grassJob = null; grassTries = 0; grassRetry = performance.now() + GRASS_RETRY_MS; };
  const hideGrass = () => { if (grass.visible) { grass.visible = false; app.invalidate(); } };
  /** The height of the built ground straight under the camera, or null. In flight the shadows stand round it (look.js), evened out over the roofs on the way. */
  function lookDown() {
    const c = camera.position, fly = app.state.mode === 'fly', jump = !(Math.hypot(c.x - groundAt.x, c.z - groundAt.z) < JUMP); let under = null;
    if (app.state.ready && app.world.profile !== 'lite' && app.look.quality !== 'low' && (fly || c.y < app.bounds.max.y + GRASS_MAX_HEIGHT)) under = app.world.raycast(_from.set(c.x, c.y + 2, c.z), DOWN, 800, { builtOnly: true })?.point.y ?? null;
    if (fly) { groundAt.copy(c); if (under !== null) groundY = evenGround(jump ? null : groundY, under); }
    app.look.setShadowGround?.(!fly ? null : groundY ?? (isFinite(app.bounds.min.y) ? Math.min(c.y, app.bounds.min.y + 20) : c.y)); return under;
  }
  // Decide whether to lay the tufts anew.
  function checkGrass(under) {
    const c = camera.position, gone = eye.distanceTo(c); eye.copy(c);
    if (app.world.profile === 'lite' || app.look.quality === 'low' || !app.state.ready) { hideGrass(); return; }
    if (under === null) {
      // The collision under a still camera is built in idle time. Look again shortly, a few times, when the
      // camera is low enough for tufts to matter.
      hideGrass();
      const low = isFinite(app.bounds.max.y) && c.y < app.bounds.max.y + GRASS_MAX_HEIGHT;
      grassRetry = low && grassTries++ < GRASS_RETRIES ? performance.now() + GRASS_RETRY_MS : 0;
      return;
    }
    grassRetry = 0; grassTries = 0;
    if (c.y - under > GRASS_MAX_HEIGHT) { hideGrass(); return; }
    if (!grass.visible) { grass.visible = true; app.invalidate(); }
    const way = grassAt ? Math.hypot(c.x - grassAt.x, c.z - grassAt.z) : Infinity; if (way < STEP) return;
    if (gone > GRASS_FAST && isFinite(gone) && way < Infinity) { grassRetry = performance.now() + REFRESH_MS; return; }
    app.look.readStreets?.(layAnew); grassAt = c.clone(); hidden = false; tufts.start(c.x, c.z, under + 25);
    grassJob = { at: grassAt, first: way > 2 * STEP, shown: performance.now() };
  }
  /** The tufts whose ground is known go to the GPU, all in one. */
  function layGrass() {
    let n = 0; const tone = grass.instanceColor.array;
    tufts.each((t, y, size) => {
      const k = t.wide * size; _q.setFromAxisAngle(DOWN, t.turn); _m4.compose(_p.set(t.x, y, t.z), _q, _s.set(k, k * t.tall, k)).toArray(grass.instanceMatrix.array, n * 16);
      tone[n * 3] = tone[n * 3 + 1] = tone[n * 3 + 2] = t.tone; n++;
    });
    if (n || grass.count) app.invalidate(); grass.count = n; if (n) upload(app.renderer, [grass.instanceMatrix, grass.instanceColor], n);
  }
  // Asking the ground is spread over frames.
  function grassStep() {
    const j = grassJob, t0 = performance.now(), end = t0 + (j.first ? GRASS_MS : GRASS_STEP_MS), done = tufts.step(() => performance.now() < end);
    if (!done && !(j.first && t0 - j.shown > GRASS_SHOW_MS)) return;
    layGrass(); j.shown = t0; if (!done) return;
    grassJob = null;
    // some ground was skipped under meshes with no collision yet: build it near the camera, then ask for that again
    if (hidden) { const { at } = j; /* `grassAt` is another by now when the quality changed meanwhile */ app.world.warm(at.x, at.z, REACH + 2).then(() => { if (grassAt === at) { grassAt = null; grassRetry = performance.now(); } }); }
  }

  /** The trees and the woods beyond on the day that the Explorer shows (viewer/season-math.js), or in summer when `app.season` is off. */
  async function followSeason() {
    const p = app.season ? zonedParts(app.time.date) : null, day = p && dayOf(p.month, p.day); dateBeds(day); if (day !== trees.day) await trees.setSeason(p && seasonAt(day));
  }
  app.on('sun', followSeason);

  // ---- wiring ----
  app.on('scene:start', e => {
    manifest = e.manifest; base = e.base; run++; farIn = false;
    beds.clear(); trees.reset(); trees.setLite(app.world.profile === 'lite'); trees.load(); grass.count = 0; tufts.forget(); grassAt = null; grassJob = null; grassRetry = 0; grassTries = 0; groundY = null; moved = fresh = true;
  });
  app.on('campus:start', () => { const l = manifest?.landcover; if (l) app.look.setLand(base + l.file, l.half, l.streets && base + l.streets); });
  // trees.add refreshes the tree instances itself. No redraw is asked for here: the world asks for a lazy one,
  // and an immediate redraw (with a fresh shadow map) for every arriving tile holds up loading on a slow GPU.
  app.on('tile', ({ tile }) => {
    trees.add(tile.root, tile.file);
    if (app.world.townIn) loadFarTrees();
    // the new tile may be the ground under the camera: let the grass check ask again (one cheap ray, no redraw), and the next tufts all of theirs
    tufts.forget(); grassTries = 0; grassRetry = performance.now() + GRASS_RETRY_MS;
  });
  /** The town's trees (manifest `far_trees`), once a run, when the town is in. On lite a share of them (`far_trees_lite`, farlite.mjs), after the first view; Load full campus brings the rest. */
  function loadFarTrees() {
    const lite = app.world.profile === 'lite', file = lite ? manifest?.far_trees_lite : manifest?.far_trees, want = `${run} ${file ?? ''}`;
    if (farWant === want) return;
    farWant = want;
    if (!file) { farIn = true; return; }
    const wanted = () => farWant === want, settled = () => { if (wanted()) { farIn = true; app.invalidate(); } };
    const load = () => bringOr(() => fetchBytes(base + file), b => { if (wanted()) { trees.addFar(farRows(b)); app.invalidate(); } }, { wanted }).then(settled);
    if (lite) app.hold.run(load); else load();
  }
  // another place puts a square in the place of the plain ground that stood there first (away.js add): the tufts on the old ground go
  app.on('ground', ({ fresh }) => { if (!fresh) layAnew(); });
  app.on('tile:error', () => { if (app.world.townIn) loadFarTrees(); }); // the town's last tile settled after its retries
  app.on('tile:gone', () => { tufts.forget(); app.invalidate(); }); // look.js forget() knows whether it threw a shadow
  // from the first picture on: nothing in it waits for the grown trees (they are cards till then), and their work would hold it up
  const offGrow = app.on('drawn', () => { if (!app.state.ready) return; offGrow(); app.hold.run(() => bring(() => trees.grow()).then(() => app.invalidate())); });
  app.on('scene:complete', () => {
    if (app.world.profile !== 'lite') loadFarTrees(); // Load full campus (world.loadAll) sends this again
  });
  // the blades' shader, once for each quality, before a visitor comes down to a lawn: no picture from above asks for it
  let campus = false; const warmGrass = () => { if (campus && app.world.profile !== 'lite' && app.look.quality !== 'low') app.look.warm([grass]); };
  app.on('scene:ready', () => { campus = true; warmGrass(); }); // app.js sets state.ready after this
  app.on('quality', ({ name }) => { trees.setQuality(name); moved = fresh = true; grassAt = null; warmGrass(); });
  app.on('profile', ({ profile }) => { trees.setLite(profile === 'lite'); warmGrass(); }); // Load full campus: lite to full
  // another place, another ground: its tufts are found anew
  app.on('away', () => { grass.count = 0; tufts.forget(); grassAt = grassJob = null; grassRetry = grassTries = 0; });
  /** What waits for no picture: the grass and the ground under the eye, of the place that is shown, and the levels of the campus (another place, viewer/away.js, sees to its own). */
  function lookRound(time) {
    last = time; scale = app.look.scale; if (!app.away && app.world.updateLevels()) { app.look.mapChanged(true); app.invalidate(); }
    grassTries = 0; const under = lookDown(); if (!grassJob) checkGrass(under);
  }
  /** Trees, levels, grass and shadows for the camera as it is now, whatever they were for (a cut in the film, a tool). */
  function refresh(time) { moved = fresh = false; trees.update(true); lookRound(time); app.look.invalidateShadows(); app.invalidate(); }
  // The `camera` event comes before the draw, so the trees of a picture are picked for that picture. The rest follows every REFRESH_MS; a change that came too soon after the last
  // look round is picked up on a later frame.
  app.on('camera', () => { const now = performance.now(); trees.follow(); if (now - last >= REFRESH_MS) lookRound(now); moved = true; });
  app.on('mode', () => { groundY = null; lookDown(); moved = true; });
  app.on('frame', ({ time }) => {
    trees.tick();
    if (grassJob) grassStep();
    else if (grassRetry && time >= grassRetry) { grassRetry = 0; checkGrass(lookDown()); }
    // a view that comes to rest gets its full resolution back (pace.js), and the levels that go with it
    if ((moved || scale !== app.look.scale) && time - last >= REFRESH_MS) { if (fresh) refresh(time); else { moved = false; if (trees.follow()) app.invalidate(); lookRound(time); } }
  });

  return { prepare, release, trees, refresh, followSeason, get farTreesIn() { return farIn && trees.cardsSettled; }, get grass() { return grass.count; } };
}
