// Scenery the export leaves to the viewer: the trees (trees.js), far-field trees and land
// cover on the 4 km ground (full or light), trees lowered onto the ground, grass tufts near the camera, and the swap
// between full tiles and their far versions. Everything here runs only when the camera moved, so a still
// view costs nothing.
import * as THREE from 'three';
import { createTrees } from '../trees.js';
import { isSkirt } from './schedule.js';
import { zonedParts } from './sun.js';

const REFRESH_MS = 250;            // tree and far-version updates while the camera moves
const GRASS_N = 6000, GRASS_R = 15; // tufts, and the radius they cover around the camera (m); they shrink away from 9 m
const GRASS_MAX_HEIGHT = 14;       // no tufts when the camera is higher than this above the ground
const GRASS_RETRIES = 30, GRASS_RETRY_MS = 1000; // asking again while the ground under the camera has no collision yet
const DOWN = new THREE.Vector3(0, -1, 0);

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ prepare(root, tile, opts): void, release(root): void, trees: object, followSeason(): Promise<void>, readonly farTreesIn: boolean, readonly grass: number }}
 */
export function createScenery(app) {
  const { scene, camera } = app;
  // trees that have just grown come in over their cards: the view draws again, and the shadows with it
  const trees = createTrees(app, fresh => { if (fresh) app.look.invalidateShadows(); app.invalidate(); });
  let manifest = null, base = '', moved = true, last = 0, run = 0, settled = 0; // settled: the run whose trees were settled on scene:complete
  let farWant = '', farIn = false; // the run and the file of the town's trees asked for; their list is in, or its load failed

  // ---- land cover (from OpenStreetMap, tools/web-export/landcover.py) on the 4 km skirt: look.js draws it by
  // position, the same on the skirt and the model's own ground (look.lawnGround) ----
  function applyLandcover(root) {
    root.traverse(o => {
      if (!o.isMesh || !/skirt/i.test(o.name + (o.parent?.name || ''))) return;
      // the same material as the main model's ground (look.js LAWN, lawn texture, land shader), so
      // where that ground ends and the skirt takes over the two are one surface at any distance
      o.material = app.look.lawnGround(new THREE.MeshStandardMaterial({ roughness: 0.95, envMapIntensity: 0.3 }));
    });
  }

  /** The far houses come without normals (tools/web-export/ground_far.mjs): each face gets its own. */
  function flatNormals(root) {
    root.traverse(o => {
      if (!o.isMesh || o.geometry.attributes.normal) return;
      const g = o.geometry.toNonIndexed(); g.computeVertexNormals(); o.geometry.dispose(); o.geometry = g;
      o.material.flatShading = false; // the loader sets it for geometry without normals
    });
  }

  /** Called by the world for every tile, and for every far version, before it joins the scene. */
  function prepare(root, tile, { far = false } = {}) {
    if (tile.file === 'far_houses.glb') flatNormals(root);
    trees.prepare(root); // before it is decorated: the file's own trees leave the scene, and the viewer's stand in their places
    app.look.decorate(root);
    // a far version carries the places of its tile's instanced trees (tools/web-export/tree_points.mjs): they stand
    // while the full tile is not in memory
    if (far) { trees.addFarVersion(tile.file, root); return; }
    if (tile.file === 'far_houses.glb') root.traverse(o => { if (o.material) { o.material.envMapIntensity = 0.25; o.material.roughness = 0.95; } });
    if (isSkirt(tile) && manifest?.landcover) applyLandcover(root);
  }
  function release(root) { trees.remove(root); }

  // ---- trees ----
  // Trees whose trunk base hangs over the ground are lowered onto it. Only ever lowers. It needs the ground under every
  // tree, so it runs once the full campus is in, a few trees per idle slice. Two kinds:
  // - instanced ones (edge street trees placed for the Blender far-field geometry), gaps of 0.8 to 25 m;
  // - those whose place is a guess, about thirty: the file has the leaves of two trees and the trunk of one, whose height
  //   the other got. Any gap; on the lite profile too, each as soon as the ground under it is in memory.
  const _o = new THREE.Vector3(), SUNK = 0.25; // m that a guessed trunk stands in the ground, as those of the tiles do
  function settleTrees(my) {
    const pending = [], taken = new Set(), lite = app.world.profile === 'lite'; // `from`: the set of instances in a tile's file that the tree is one of
    trees.settle((b, from) => { if (from && !from.settled && (from.guess || (!lite && /\b(Tree_|T_)/.test(from.name)))) { pending.push([b, from]); taken.add(from); } return 0; });
    for (const from of taken) from.settled = true; // taken by this pass: a pass that starts before it ends leaves them alone
    const gaps = new Map(); let i = 0;
    const slice = deadline => {
      if (my !== run) return;
      while (i < pending.length && deadline.timeRemaining() > 3) {
        const [b, from] = pending[i++];
        if (from.guess) { const g = app.world.groundAt(b.x, b.z, b.y + 1); if (g === null) from.settled = false; else if (b.y > g - SUNK) gaps.set(b, b.y - g + SUNK); continue; }
        const hit = app.world.raycast(_o.set(b.x, b.y + 40, b.z), DOWN, 800, { bigOnly: true });
        const gap = hit ? b.y - hit.point.y : 0;
        if (gap > 0.8 && gap < 25) gaps.set(b, gap);
      }
      if (i < pending.length) { idle(slice); return; }
      const n = trees.settle(b => gaps.get(b) ?? 0);
      if (n) { app.look.invalidateShadows(); app.invalidate(); }
      window.__campusSnapped = n;
    };
    if (pending.length) idle(slice);
  }
  const idle = fn => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 500 }) : setTimeout(() => fn({ timeRemaining: () => 8 }), 30));

  // ---- grass tufts near the camera on lawn surfaces (Medium and High), scattered again as you move ----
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
    const mesh = new THREE.InstancedMesh(g, app.look.lawnGround(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, envMapIntensity: 0.3 })), GRASS_N);
    mesh.count = 0; mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.name = 'grass_tufts'; scene.add(mesh); return mesh;
  })();
  let grassAt = null, grassJob = null, grassRetry = 0, grassTries = 0;
  const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _col = new THREE.Color(), _from = new THREE.Vector3();
  const hideGrass = () => { if (grass.visible) { grass.visible = false; app.invalidate(); } };
  // Decide whether to scatter again. Only ground whose collision is already built is asked, so this never stalls.
  function checkGrass() {
    if (app.world.profile === 'lite' || app.look.quality === 'low' || !app.state.ready) { hideGrass(); return; }
    const c = camera.position;
    const under = app.world.raycast(_from.set(c.x, c.y + 2, c.z), DOWN, 800, { builtOnly: true });
    if (!under) {
      // The collision under a still camera is built in idle time. Look again shortly, a few times, when the
      // camera is low enough for tufts to matter.
      hideGrass();
      const low = isFinite(app.bounds.max.y) && c.y < app.bounds.max.y + GRASS_MAX_HEIGHT;
      grassRetry = low && grassTries++ < GRASS_RETRIES ? performance.now() + GRASS_RETRY_MS : 0;
      return;
    }
    grassRetry = 0; grassTries = 0;
    if (c.y - under.point.y > GRASS_MAX_HEIGHT) { hideGrass(); return; }
    if (!grass.visible) { grass.visible = true; app.invalidate(); }
    if (grassAt && Math.hypot(c.x - grassAt.x, c.z - grassAt.z) < 5) return;
    grassAt = c.clone();
    grassJob = { c: c.clone(), top: under.point.y + 25, i: 0, n: 0 };
  }
  // Scattering is spread over frames, up to 7 ms each.
  function grassStep() {
    const j = grassJob, t0 = performance.now();
    while (j.i < GRASS_N * 1.6 && j.n < GRASS_N && performance.now() - t0 < 7) {
      j.i++;
      const r = GRASS_R * Math.sqrt(Math.random()), a = Math.random() * Math.PI * 2;
      const hit = app.world.raycast(_from.set(j.c.x + Math.cos(a) * r, j.top, j.c.z + Math.sin(a) * r), DOWN, 800, { builtOnly: true });
      const m = hit && [].concat(hit.object.material)[0];
      if (!m || m.userData.tp !== 'grass' || hit.normal.y < 0.7) continue;
      // the ray passes meshes whose collision is not built yet, so the lawn it found may lie under a plaza's paving
      // (the site build lowers lawn there, #295): no tuft until that collision is built
      if (app.world.unbuiltOver(hit.point)) { j.unbuilt = true; continue; }
      // full size to 9 m, none by GRASS_R: the tufts thin out into the lawn texture, no ring where they stop
      const fade = 1 - THREE.MathUtils.smoothstep(r, 9, GRASS_R);
      _q.setFromAxisAngle(DOWN, Math.random() * Math.PI * 2); const k = (0.8 + Math.random() * 0.4) * fade; _s.set(k, k * (0.8 + Math.random() * 0.5), k);
      _m4.compose(hit.point, _q, _s); grass.setMatrixAt(j.n, _m4);
      _col.setScalar(0.9 + Math.random() * 0.2); grass.setColorAt(j.n, _col); j.n++;
    }
    grass.count = Math.max(grass.count, j.n); grass.instanceMatrix.needsUpdate = true; if (grass.instanceColor) grass.instanceColor.needsUpdate = true;
    if (j.i >= GRASS_N * 1.6 || j.n >= GRASS_N) {
      grass.count = j.n; grassJob = null;
      // some ground was skipped under meshes with no collision yet: build it near the camera, then scatter again
      if (j.unbuilt) { const at = grassAt; app.world.warm(j.c.x, j.c.z, GRASS_R + 2).then(() => { if (grassAt === at) { grassAt = null; grassRetry = performance.now(); app.invalidate(); } }); }
    }
    app.invalidate();
  }

  // ---- the season (viewer/season-math.js), while app.season is on: by the day that the Explorer shows ----
  let day = null; // the day the trees are dressed for; null: their summer green
  async function followSeason() {
    const p = app.season ? zonedParts(app.time.date) : null, want = p && `${p.month}-${p.day}`; if (want === day) return; day = want;
    const { seasonAt, dayOf } = p ? await import('./season-math.js') : {}; if (want === day) await trees.setSeason(p && seasonAt(dayOf(p.month, p.day)));
  }
  app.on('sun', () => { if (app.season || day) followSeason().catch(e => { day = null; console.warn('season:', e); }); });

  // ---- wiring ----
  app.on('scene:start', e => {
    manifest = e.manifest; base = e.base; run++; farIn = false;
    if (manifest?.landcover) app.look.setLand(base + manifest.landcover.file, manifest.landcover.half, manifest.landcover.streets && base + manifest.landcover.streets);
    trees.reset(); trees.setLite(app.world.profile === 'lite'); trees.load(); grass.count = 0; grassAt = null; grassJob = null; grassRetry = 0; grassTries = 0; moved = true;
  });
  // trees.add refreshes the tree instances itself. No redraw is asked for here: the world asks for a lazy one,
  // and an immediate redraw (with a fresh shadow map) for every arriving tile holds up loading on a slow GPU.
  app.on('tile', ({ tile }) => {
    trees.add(tile.root, tile.file);
    if (app.world.townIn) loadFarTrees();
    if (settled === run) settleTrees(run); // a tile that came after the campus was in (a retry): its trees only
    // the new tile may be the ground under the camera: let the grass check ask again (one cheap ray, no redraw)
    grassTries = 0; grassRetry = performance.now() + GRASS_RETRY_MS;
  });
  /** The town's trees (manifest `far_trees`), once a run, when the town is in. On lite one in four of them (`far_trees_lite`), after the first view; Load everything brings the rest. */
  function loadFarTrees() {
    const lite = app.world.profile === 'lite', file = lite ? manifest?.far_trees_lite : manifest?.far_trees, want = `${run} ${file ?? ''}`;
    if (farWant === want) return;
    farWant = want;
    if (!file) { farIn = true; return; }
    const load = () => fetch(base + file).then(r => r.arrayBuffer())
      .then(b => { if (farWant === want) { trees.addFar(new Float32Array(b)); farIn = true; app.invalidate(); } })
      .catch(e => { if (farWant === want) { farIn = true; app.invalidate(); } console.warn('far trees did not load', e); });
    if (lite) app.hold.run(load); else load();
  }
  app.on('tile:error', () => { if (app.world.townIn) loadFarTrees(); }); // the town's last tile settled after its retries
  app.on('tile:gone', () => { app.look.invalidateShadows(); app.invalidate(); });
  app.on('scene:ready', () => app.hold.run(() => trees.grow().catch(e => console.warn('grown trees:', e)))); // nothing in the first view waits for it: the trees are cards till then
  app.on('scene:complete', () => {
    const my = run;
    // lite profile: the ground under the trees is not all in memory; Load everything (world.loadAll) brings it in
    // and sends scene:complete again
    settled = my; settleTrees(my); if (app.world.profile !== 'lite') loadFarTrees();
  });
  app.on('quality', ({ name }) => { trees.setQuality(name); moved = true; grassAt = null; });
  app.on('profile', ({ profile }) => trees.setLite(profile === 'lite')); // Load everything: lite to full
  // Refresh in the same frame as the camera change (the `camera` event comes before the draw), at most every
  // REFRESH_MS; a change that came too soon after the last refresh is picked up on a later frame.
  function refresh(time) {
    moved = false; last = time;
    trees.update(true);
    if (app.world.updateLods(true)) app.look.mapChanged();
    grassTries = 0;
    if (!grassJob) checkGrass();
    // trees entering the view need their shadows; the shadow map is only redrawn on request
    app.look.invalidateShadows(); app.invalidate();
  }
  app.on('camera', () => { const now = performance.now(); if (now - last >= REFRESH_MS) refresh(now); else moved = true; });
  app.on('frame', ({ time }) => {
    trees.tick();
    if (grassJob) grassStep();
    else if (grassRetry && time >= grassRetry) { grassRetry = 0; checkGrass(); }
    if (moved && time - last >= REFRESH_MS) refresh(time);
  });

  return { prepare, release, trees, refresh, followSeason, get farTreesIn() { return farIn && trees.cardsSettled; }, get grass() { return grass.count; } };
}
