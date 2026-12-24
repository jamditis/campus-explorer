// Streams the GLB tiles of the campus (models/main/manifest.json) and owns the collision index.
// The view is usable after the far-field ground and the nearest tiles; the rest load nearest-first
// around whatever the user is looking at. BVHs are built per mesh the first time a ray needs them.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { MeshBVH, CENTER, acceleratedRaycast } from 'three-mesh-bvh';
import { TILE_SIZE, LITE_TILES, orderTiles, nearestTiles, firstBatch, tileAt, boundsOf, squareDistance, inFrame, tilesInView, missingSquares, waitingTiles, shownInView, clearOf } from './schedule.js';
import { dirOf, resolveUri, imageUri, textureKey, createTextureShare, sharedBytes, newBytes, freeMaterials } from './texshare.js';
import { inCampusBox } from './pose-math.js';
import { withFullRange } from './treelod-math.js';
import { fetchBytes, retryWait, SETTLE_FAILS } from './fetching.js';
import { scanDown, surfacesDown } from './ground-math.js';
import { compileReady } from './compile.js';
import { inVolume } from './rooms-math.js';
import { fitImage, LITE_TEX } from './fit.js';
import { clockPart } from './clocks-math.js';
import { zoomOf } from './shot-math.js';

THREE.Mesh.prototype.raycast = acceleratedRaycast;

const FIRST_TILES = 4;       // centred tiles that must be in before the view is shown
const PARALLEL = 3;          // tile downloads at once while streaming
const SPLIT_TRIS = 200000;   // bigger meshes are split into ground cells, so one BVH build never freezes the page
const CELL = 96;             // metres per collision cell
const MATERIAL_MAPS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap'];
const idle = fn => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 500 }) : setTimeout(() => fn({ timeRemaining: () => 8 }), 60));

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @param prepare called with (root, tile) once per tile before it is added: materials, textures, culling
 * @param release called with (root) when a tile is dropped from memory
 */
export function createWorld(app, prepare, release = () => {}) {
  const { renderer, scene, camera } = app;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  // geometry decoding off the main thread keeps orbiting smooth while tiles stream in
  MeshoptDecoder.useWorkers?.(Math.max(1, Math.min(3, (navigator.hardwareConcurrency || 4) - 1)));

  let group = new THREE.Group(); group.name = 'campus'; scene.add(group);
  // land-coloured ground under the campus, 2 m below its lowest ground, so a square not in yet (the view opens on the
  // first batch) and the town round it (it loads later, with its own ground) show land, never the sky; not a collider,
  // not in the campus group. The town lies lower than the floor, so once the town is in the floor is cut to the squares
  // still missing (trimFloor); removed once every far version is in
  let floor = null, floorWanted = false; // wanted from the first batch until every far version is in
  // FLOOR_HSL: look.js LAWN; FLOOR_DROP: m under the lowest ground (a far version's ground may sit up to 0.5 m low, lod.mjs ERR_M)
  const FLOOR_HSL = [0.22, 0.4, 0.27], FLOOR_DROP = 2;
  function addFloor() {
    const b = app.bounds; if (b.isEmpty() || !isFinite(b.min.y)) return;
    // the skirt's own material (look.lawnGround: the lawn, the land map by position, the haze), so the floor reads as
    // the land round the campus, never as a flat colour
    const mat = app.look?.lawnGround ? app.look.lawnGround(new THREE.MeshStandardMaterial({ roughness: 0.95, envMapIntensity: 0.3 }))
      : new THREE.MeshLambertMaterial({ color: new THREE.Color().setHSL(...FLOOR_HSL) });
    floor = new THREE.Mesh(floorGeometry([[b.min.x, b.min.z, b.max.x, b.max.z]]), mat);
    floor.position.y = b.min.y - FLOOR_DROP;
    floor.name = 'floor'; floor.matrixAutoUpdate = false; floor.updateMatrix();
    scene.add(floor); trimFloor();
  }
  /** Level quads, one per rectangle [x0, z0, x1, z1], facing up. */
  function floorGeometry(rects) {
    const g = new THREE.BufferGeometry(), flat = f => new THREE.Float32BufferAttribute(rects.flatMap(f), 3);
    g.setAttribute('position', flat(([x0, z0, x1, z1]) => [x0, 0, z0, x0, 0, z1, x1, 0, z1, x1, 0, z0]));
    g.setAttribute('normal', flat(() => [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(rects.flatMap(() => [0, 1, 0, 0, 1, 0, 1, 1]), 2));
    g.setIndex(rects.flatMap((_, i) => [0, 1, 2, 0, 2, 3].map(k => i * 4 + k)));
    return g;
  }
  function trimFloor() {
    if (!floor || !townIn()) return;
    const H = TILE_SIZE / 2, left = missingSquares(tiles, t => t.state === 'ready' || !!t.far);
    const key = left.join(';'); if (floor.userData.left === key) return;
    floor.userData.left = key; floor.geometry.dispose();
    floor.geometry = floorGeometry(left.map(([x, z]) => [x - H, z - H, x + H, z + H])); floor.visible = left.length > 0;
  }
  const nameOf = file => file.replace('.glb', '').split('/').pop();
  let tiles = [], colliders = [], token = 0, abort = null, base = '', paused = false, resume = null;
  let campusHeld = false, campusColliders = null, guest = null; // hidden NJ Transit ride: Newark uses guest collision
  let budget = Infinity, pumping = false, watch = 0, complete = false; // complete: this run sent scene:complete
  let profile = 'full'; // 'lite' (the tiles near the view, light versions) or 'full'; loadAll moves lite to full
  let small = false; // this run started lite: textures within LITE_TEX for the whole run, after loadAll too (fitTextures)

  // a square's shrub leaves (late), and what is not seen from the start (clearOf) for a walker there, are not ground to
  // wait for: the walker stands in the square before they arrive
  const tilesAt = (x, z) => tiles.filter(t => t.center && !t.late && !clearOf(t, x, z) && squareDistance(t, x, z) === 0);
  // a late tile's square is in (or settled): until then the square's far version draws its shrubs
  const squareIn = t => tilesAt(t.center[0], t.center[1]).every(o => o.state === 'ready' || o.fails >= SETTLE_FAILS);
  // a tile in view holds the first view no longer: it or its far version is in or settled after its retries; shrub
  // leaves (late) never hold it (shownInView)
  const shown = t => shownInView(t, SETTLE_FAILS);
  // the tiles round the campus with no square (the town, the far houses, the skirt) are in or settled after their retries
  // (on lite the light stand-in of the town's ground counts for the tiles it stands for: loadTown)
  const townIn = () => tiles.every(t => t.center || t.stand || t.state === 'ready' || t.fails >= SETTLE_FAILS);
  const urgent = new Set();
  const progress = { loaded: 0, total: 1, tiles: 0, count: 0 };
  // images several tiles share (models/main/tex/): one texture for all of them, and their bytes counted once
  const textures = createTextureShare();
  let texSizes = {}, texSeen = new Set();

  function free(root) {
    const mats = new Set();
    root.traverse(o => {
      if (!o.isMesh) return;
      o.geometry.boundsTree = null; o.geometry.dispose();
      for (const m of [].concat(o.material)) if (m) mats.add(m);
    });
    freeMaterials(mats, MATERIAL_MAPS, textures);
    textures.release(root); // a shared texture goes with the last tile that uses it
  }
  function dispose() {
    abort?.abort(); abort = null; clearInterval(watch); clearTimeout(retryTimer); retryTimer = 0; retryTimerAt = Infinity;
    free(group); textures.clear(); texSeen = new Set();
    scene.remove(group); group = new THREE.Group(); group.name = 'campus'; scene.add(group);
    if (floor) { scene.remove(floor); floor.geometry.dispose(); floor.material.dispose(); floor = null; }
    floorWanted = false;
    tiles = []; colliders = []; lods = []; urgent.clear(); paused = false; resume = null; budget = Infinity; profile = 'full'; small = false; pumping = false; complete = false;
    Object.assign(progress, { loaded: 0, total: 1, tiles: 0, count: 0 });
  }

  function addColliders(root, tile) {
    // a tile that finishes while Newark is shown belongs on the saved campus index, not the guest's
    const into = guest && campusColliders ? campusColliders : colliders;
    const from = into.length;
    collect(root, into);
    for (let i = from; i < into.length; i++) into[i].tile = tile;
  }
  function collect(root, into = colliders) {
    root.traverse(o => {
      // not `visible`: screen-size culling flips that every frame
      if (!o.isMesh || o.isInstancedMesh || o.userData.filler || clockPart(o.name) === 'hand') return; // a clock's hands turn (clocks.js), high on a wall
      const m = Array.isArray(o.material) ? o.material[0] : o.material;
      if (m?.userData.leaf) return; // you walk through foliage
      // glass: rays and picks look through it, but it holds the walker out of a building, except near a building
      // with an interior (pushOut): a shell has nothing inside to walk into (#295)
      const glass = !!m?.userData.glass;
      const g = o.geometry; if (!g.boundingBox) g.computeBoundingBox();
      const tris = (g.index ? g.index.count : g.attributes.position.count) / 3;
      const box = g.boundingBox.clone().applyMatrix4(o.matrixWorld);
      // `big`: wide and not tall, so ground, paving or a roof rather than a post or a bench (see raycast's bigOnly)
      const big = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) > 15 && box.max.y - box.min.y < 150;
      if (tris > SPLIT_TRIS && g.index) for (const part of splitByCell(o)) { part.big = big; part.glass = glass; into.push(part); }
      else into.push({ mesh: o, box, tris, big, glass });
    });
  }

  // A terrain mesh can hold millions of triangles. Bucket them by ground cell into stand-in meshes that
  // share the vertex buffer; each cell gets its own small BVH, built only if a ray goes there.
  function splitByCell(mesh) {
    const g = mesh.geometry, pos = g.attributes.position, index = g.index.array, e = mesh.matrixWorld.elements;
    const v = new THREE.Vector3(), cells = new Map(), n = index.length / 3, keys = new Int32Array(n);
    for (let t = 0; t < n; t++) {
      v.fromBufferAttribute(pos, index[t * 3]);
      // world x and z of the triangle's first corner are enough to pick a cell
      const x = e[0] * v.x + e[4] * v.y + e[8] * v.z + e[12], z = e[2] * v.x + e[6] * v.y + e[10] * v.z + e[14];
      const key = (Math.floor(x / CELL) + 2048) * 4096 + Math.floor(z / CELL) + 2048;
      keys[t] = key; cells.set(key, (cells.get(key) ?? 0) + 1);
    }
    const parts = new Map();
    for (const [key, count] of cells) parts.set(key, { array: new Uint32Array(count * 3), at: 0 });
    for (let t = 0; t < n; t++) {
      const part = parts.get(keys[t]);
      part.array[part.at++] = index[t * 3]; part.array[part.at++] = index[t * 3 + 1]; part.array[part.at++] = index[t * 3 + 2];
    }
    const out = [];
    for (const { array } of parts.values()) {
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', pos); geo.setIndex(new THREE.BufferAttribute(array, 1));
      const box = new THREE.Box3();
      for (let i = 0; i < array.length; i++) box.expandByPoint(v.fromBufferAttribute(pos, array[i]));
      geo.boundingBox = box.clone(); geo.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
      const stand = new THREE.Mesh(geo, mesh.material); stand.matrixAutoUpdate = false; stand.matrixWorld.copy(mesh.matrixWorld); stand.name = mesh.name;
      out.push({ mesh: stand, box: box.applyMatrix4(mesh.matrixWorld), tris: array.length / 3 });
    }
    return out;
  }

  /** Bytes of a far version or the light town: not in `progress`, but the line is alive (the overlay's stall rule, ui.js). */
  const arrived = () => app.emit('bytes');

  async function loadTile(tile, my) {
    tile.state = 'loading'; tile.got = 0;
    try {
      const buf = await fetchBytes(base + tile.file, {
        signal: abort.signal,
        onBytes: n => { tile.got += n; progress.loaded += n; app.emit('progress', progress); },
      });
      const path = base + dirOf(tile.file); // image URIs are relative to the tile's own folder
      const gltf = await loader.parseAsync(buf, path);
      if (my !== token) return;
      const root = gltf.scene; root.name = nameOf(tile.file);
      shareTextures(gltf, root, path);
      strip(root); dropUnmaterialled(gltf);
      await fitTextures(root, LITE_TEX.tile);
      if (my !== token) return;
      prepare(root, tile, { far: false });
      root.updateMatrixWorld(true);
      // compile this tile's shaders before it joins the scene, so adding it does not stall a frame
      await compileReady(renderer, root, camera, scene, { into: app.look?.drawTarget }); // what it cannot compile is compiled on first draw
      if (my !== token || tile.state === 'dropped') { free(root); release(root); return; }
      group.add(root); tile.root = root; tile.state = 'ready'; tile.fails = 0; // still asked for: see rebalance
      replaced(tile);
      if (tile.far) updateLods(true); // hide the far version that stood in for it
      if (tile.stand) dropStand(tile);
      if (inFrame(tile)) expandBounds(root);
      // the first centred tile in makes the floor if the first batch had none (only the skirt came); a lower one lowers it
      if (floorWanted && !floor) addFloor();
      else if (floor && app.bounds.min.y - FLOOR_DROP < floor.position.y) { floor.position.y = app.bounds.min.y - FLOOR_DROP; floor.updateMatrix(); }
      trimFloor();
      addColliders(root, tile);
      warmIdle(); // collision near the view gets ready in idle time, so picks and the elevation readout do not wait
      progress.tiles++; progress.loaded += newBytes(tile, texSeen, texSizes);
      app.emit('tile', { tile }); app.emit('progress', progress); app.invalidate(true); // lazy: see app.invalidate
    } catch (e) {
      if (my !== token || e.name === 'AbortError') return;
      progress.loaded += tile.bytes - tile.got + newBytes(tile, texSeen, texSizes); // keep the bar honest when a tile fails
      tile.state = 'error'; tile.error = e; tile.fails = (tile.fails ?? 0) + 1;
      tile.retryAt = performance.now() + retryWait(tile.fails);
      console.error(e);
      trimFloor(); // the town counts as in once its last tile has settled
      app.emit('tile:error', { tile, error: e });
      retryLater(my);
    }
  }

  // The campus box (app.bounds) grows by the meshes of a centred tile, but not by far-field ground
  // (n_t_0_0.glb holds BD_farfield_3DEP_ortho, 2.3 km wide and down to y -54): its floor is the fallback
  // ground height of place moves and the base of the overview, and that mesh put both 150 m underground.
  const _mb = new THREE.Box3(), _ms = new THREE.Vector3();
  function expandBounds(root) {
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if (!o.isMesh) return;
      _mb.setFromObject(o);
      if (!_mb.isEmpty() && inCampusBox(_mb.getSize(_ms))) app.bounds.union(_mb);
    });
  }

  // Ground of one source model that the other model's merge superseded (the manifest's `hide` list, written by
  // tools/web-export/make_chunks.py), e.g. a terrain feather lying across a north sports field.
  let hide = new Set();
  // The source model parks two trains at the campus station (an ALP-46 and Comet V cars, all in `NJT_` materials that
  // nothing else uses); the viewer runs its own by the timetable (viewer/trains.js), and both would stand in one place.
  const PARKED = /^NJT_/;
  function strip(root) {
    const drop = [];
    root.traverse(o => { if (o.isMesh && (hide.has(o.name) || PARKED.test(o.material?.name))) drop.push(o); });
    for (const o of drop) { o.removeFromParent(); o.geometry.dispose(); }
  }

  // Geometry exported with no material at all gets three's plain white default. In practice that is a
  // geometry-nodes source left behind next to its own output (Curbs_granite_OSM: the curb curve's mesh lies
  // exactly on the CurbSweep granite curbs and z-fights into a white speckle) or a stray leaf card, so drop it.
  // A cloned default material carries an empty association, hence the `materials` index check.
  function dropUnmaterialled(gltf) {
    const drop = [];
    gltf.scene.traverse(o => { if (o.isMesh && ![].concat(o.material).some(m => gltf.parser.associations.get(m)?.materials !== undefined)) drop.push(o); });
    for (const o of drop) { o.removeFromParent(); o.geometry.dispose(); }
  }

  // A shared image (tex/, tools/web-export/share_tex.mjs) arrives as a new texture in every tile that names it.
  // Swap it for the texture an earlier tile already has, so the GPU holds one copy; the browser's cache serves
  // the file itself. Materials stay per tile; look.js sets only anisotropy on a texture, the same for every user.
  function shareTextures(gltf, root, path) {
    const { json, associations } = gltf.parser;
    root.traverse(o => {
      if (!o.isMesh) return;
      for (const m of [].concat(o.material)) {
        if (!m) continue;
        for (const k of MATERIAL_MAPS) {
          const t = m[k], i = t ? associations.get(t)?.textures : undefined, uri = i === undefined ? null : imageUri(json, i);
          if (uri) m[k] = textures.acquire(root, textureKey(resolveUri(path, uri), t), t);
        }
      }
    });
  }

  // A run that starts lite (phones): every texture within LITE_TEX (viewer/fit.js) before its first upload. Far
  // versions are drawn from 260 m or in place of a tile outside the nearest 9, so they get the smaller limit. A far
  // version and a full tile share no image files. The limits follow the device, so they stay after Load everything
  // (loadAll), which needs them most; a run that starts full keeps every pixel.
  async function fitTextures(root, max) {
    if (!small) return;
    const textures = new Set();
    root.traverse(o => {
      if (!o.isMesh) return;
      for (const m of [].concat(o.material)) if (m) for (const v of Object.values(m)) if (v?.isTexture) textures.add(v);
    });
    for (const t of textures) {
      const im = await fitImage(t.image, max);
      if (im !== t.image) { t.image = im; t.needsUpdate = true; }
    }
  }

  // ---- far versions of tiles (LOD) ----
  // A tile can ship a far version (lod/<tile>.glb from tools/web-export/lod.mjs: no instances, small parts or
  // interiors, about 0.5 m error; the windows come as one plain mesh of dark panes, 0.3 m in front of the full tile's). Past a distance set by the quality level, the full tile's plain meshes move
  // to layer 2 (not drawn, no shadows) and the far version takes layer 0. A far version also stands in for its
  // tile while the tile is not in memory: under a memory budget (phones) the evicted tiles stay in view that way.
  // Instanced trees stay with the full tile: trees.js culls and swaps those per instance. Collision and picks
  // always use the full tiles. Far versions load once the first round of tiles is in (those in view first), and stay.
  // A far version has no instanced trees; it carries a list of them instead (scene extras `treeList`, trees-find.js).
  const LOD_DIST = { low: 260, medium: 420, high: 650 };
  // ---- retries: one timer and one rule (fetching.js) for failed full tiles and far versions ----
  // A failed full tile waits in 'error' until its retryAt, then goes back to 'queued' and the pump takes it again.
  // A failed far version waits until its farWait, then the next far-version pass tries it again. A dropped
  // connection makes many downloads fail at once: the waits double, so they do not all come back at once.
  let retryTimer = 0, retryTimerAt = Infinity, lodRetrying = 0; // lodRetrying: the scene token of the far-version pass that runs
  const farFailed = t => t.lod && !t.far && !t.farLoading && t.farFails;
  function retryLater(my) {
    if (my !== token) return;
    let at = Infinity;
    for (const t of tiles) {
      if (t.state === 'error') at = Math.min(at, t.retryAt);
      if (farFailed(t) && lodRetrying !== my) at = Math.min(at, t.farWait); // a running pass calls retryLater when it ends
    }
    if (at === Infinity || (retryTimer && at >= retryTimerAt)) return; // the timer set already comes first
    clearTimeout(retryTimer); retryTimerAt = at;
    retryTimer = setTimeout(async () => {
      retryTimer = 0; retryTimerAt = Infinity;
      if (my !== token) return;
      const now = performance.now();
      for (const t of tiles) {
        if (t.state === 'error' && t.retryAt <= now) { t.state = 'queued'; progress.loaded -= t.bytes; }
      }
      // before scene:complete the load's own pump takes them (paused: only asked-for tiles, so pump for those);
      // a pump that runs calls retryLater when it ends
      if (complete || paused) pump(my);
      if (lodRetrying !== my && tiles.some(t => farFailed(t) && t.farWait <= now)) {
        lodRetrying = my;
        try { await loadLods(my); } finally { if (lodRetrying === my) lodRetrying = 0; }
      }
      retryLater(my);
    }, Math.max(0, at - performance.now()));
  }
  let lods = [], lodLast = 0;
  /** The far versions still to load: the tiles in view first (the loading overlay waits for them), each part nearest first. */
  async function loadLods(my, { viewOnly = false } = {}) {
    app.focus(_focus);
    const seen = new Set(inView()), near = orderTiles(tiles.filter(t => t.lod), { x: _focus.x, z: _focus.z });
    const queue = [...near.filter(t => seen.has(t)), ...(viewOnly ? [] : near.filter(t => !seen.has(t)))].values();
    await Promise.all(Array.from({ length: PARALLEL }, () => loadFars(queue, my))); // the workers share the one iterator
  }
  async function loadFars(queue, my) {
    for (const tile of queue) {
      if (my !== token) return;
      if (tile.far || tile.farLoading || tile.farWait > performance.now()) continue; // loadAll can start a second pass while this one runs
      tile.farLoading = true;
      let root;
      try {
        const buf = await fetchBytes(base + tile.lod, { signal: abort.signal, onBytes: arrived });
        const path = base + dirOf(tile.lod);
        const g = await loader.parseAsync(buf, path); dropUnmaterialled(g); root = g.scene;
        shareTextures(g, root, path);
        await fitTextures(root, LITE_TEX.far);
      } catch (e) {
        tile.farLoading = false; tile.farFails = (tile.farFails ?? 0) + 1;
        tile.farWait = performance.now() + retryWait(tile.farFails);
        retryLater(my);
        app.emit('far', { tile }); // viewState counts a tile whose far version has settled
        if (e.name !== 'AbortError') console.warn('far version did not load', tile.lod, e);
        continue;
      }
      if (my !== token) { free(root); return; }
      root.name = `lod_${nameOf(tile.file)}`;
      strip(root); // the far version carries the same objects as the full tile
      prepare(root, tile, { far: true });
      root.updateMatrixWorld(true);
      await compileReady(renderer, root, camera, scene, { into: app.look?.drawTarget }); // as for a full tile: adding it does not stall a frame
      if (my !== token) { free(root); release(root); return; }
      root.traverse(o => { if (o.isMesh) { o.userData.hidden = o.userData.lod = true; o.layers.set(2); } });
      group.add(root); tile.far = root;
      lods.push({ tile, lo: root, box: new THREE.Box3().setFromObject(root), root: null, hi: [], far: null });
      // lazy as for a tile, so on a slow GPU drawing each far version does not hold up the ones behind it
      if (updateLods(true)) app.invalidate(true);
      trimFloor();
      app.emit('far', { tile });
    }
  }
  /**
   * On lite, the town's ground as one light file (tools/web-export/town_lite.mjs: a node per tile it stands for), so
   * the town lies round the campus long before those tiles come. Each part goes when its tile is in.
   */
  async function loadTown(file, my) {
    try {
      const g = await loader.parseAsync(await fetchBytes(base + file, { signal: abort.signal, onBytes: arrived }), base + dirOf(file));
      if (my !== token) return;
      for (const part of [...g.scene.children]) {
        const tile = tiles.find(t => !t.center && nameOf(t.file) === part.name);
        if (!tile || tile.state === 'ready') { free(part); continue; }
        strip(part); prepare(part, tile, { far: true });
        part.traverse(o => { if (o.isMesh) o.userData.hidden = true; }); // not picked, as a far version
        part.updateMatrixWorld(true);
        await compileReady(renderer, part, camera, scene, { into: app.look?.drawTarget });
        // in meanwhile, or replaced by its full version (loadAll)
        if (my !== token || tile.state === 'ready' || !tiles.includes(tile)) { free(part); release(part); continue; }
        group.add(part); tile.stand = part;
      }
      trimFloor(); app.invalidate(true);
    } catch (e) {
      if (e.name !== 'AbortError') console.warn('the light town did not load', e); // its tiles come first then (nextTile)
    }
  }
  function dropStand(tile) { group.remove(tile.stand); free(tile.stand); release(tile.stand); tile.stand = null; }
  /** Swap full tiles and far versions for the camera position and what is in memory. Returns true when something changed. */
  function updateLods(force = false) {
    const now = performance.now(); if (!force && now - lodLast < 250) return false; lodLast = now;
    const reach = LOD_DIST[app.look.quality] ?? LOD_DIST.medium; let changed = false;
    // a long lens (the film) brings what it looks at nearer: full tiles that many times farther out, but only in the frame
    const zoom = profile === 'lite' ? 1 : Math.min(3, zoomOf(camera.fov));
    if (zoom > 1) { camera.updateMatrixWorld(); _frustum.setFromProjectionMatrix(_viewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); }
    for (const l of lods) {
      const root = l.tile.state === 'ready' ? l.tile.root : null;
      if (root !== l.root) { // the full tile came into memory or left it
        l.root = root; l.hi = []; l.far = null;
        root?.traverse(o => { if (o.isMesh && !o.isInstancedMesh && !o.userData.treeLod) l.hi.push(o); });
      }
      const far = !root || l.box.distanceToPoint(camera.position) > (zoom > 1 && _frustum.intersectsBox(l.box) ? reach * zoom : reach);
      if (far === l.far) continue;
      l.far = far; changed = true;
      for (const o of l.hi) o.layers.set(far ? 2 : 0);
      l.lo.traverse(o => { if (o.isMesh) o.layers.set(far ? 0 : 2); });
    }
    return changed;
  }

  // ---- memory budget (phones): keep only the tiles nearest the view ----
  const _focus = new THREE.Vector3(), _dir = new THREE.Vector3(), _last = new THREE.Vector3(Infinity, 0, 0);
  /** The centred tiles that should be in memory now, or null when there is no budget. `slack` widens the set. */
  function wanted(slack = 0) {
    if (budget === Infinity) return null;
    app.focus(_focus);
    const set = new Set(nearestTiles(tiles, { x: _focus.x, z: _focus.z }, budget + slack));
    // a tile with no far version has nothing to stand in for it, so it stays. The export leaves a far version out
    // where it would be empty or keep 80 % or more of the tile's plain triangles and draw calls (farWorthIt in
    // pack.mjs), and for a tile with a tower clock (hasClock); instanced trees are not counted there. The 15 such tiles
    // today hold 2.0 MB. An interior tile needs no stand-in: its shell hides it from afar, and shrub leaves (late) have
    // their square's far version.
    for (const t of tiles) if (t.center && !t.lod && !t.interior && !t.late) set.add(t);
    for (const t of urgent) set.add(t);
    return set;
  }
  function evict(tile) {
    group.remove(tile.root); free(tile.root); release(tile.root);
    colliders = colliders.filter(c => c.tile !== tile);
    tile.root = null; tile.state = 'queued'; progress.tiles--; progress.loaded -= tile.bytes;
    if (tile.far) updateLods(true); // its far version stands in
    else trimFloor(); // or the floor, until that is in
    app.emit('tile:gone', { tile });
  }
  async function pump(my) {
    if (campusHeld || pumping) return; pumping = true;
    const worker = async () => { for (let t; my === token && (t = nextTile());) await loadTile(t, my); };
    await Promise.all(Array.from({ length: PARALLEL }, worker));
    pumping = false;
    // tiles that arrived after the view stopped (the end of a long flight, which rebalance skips while loading) can
    // leave more than the budget in memory with no camera move left to trim them: trim once now
    if (my === token && budget !== Infinity) trim();
    retryLater(my); // a tile that came due while the last workers finished
  }
  /** Drop the tiles in memory that no one wants (two tiles of slack stop flip-flopping). */
  function trim() {
    const keep = wanted(2); let gone = false;
    for (const t of tiles) if (t.center && t.state === 'ready' && !keep.has(t)) { evict(t); gone = true; }
    if (gone) { app.emit('progress', progress); app.invalidate(); }
  }
  // As the view moves, drop the tiles that fell out of range and fetch the new ones. A tile asked for by name
  // (prioritize: a walk teleport, a flight, a shot's ground) is wanted until it is in and the view has moved on, or
  // until the asked tiles that are in hold twice the budget (asks no one waits on any more, such as cancelled
  // teleports, cannot pile up).
  function rebalance(my) {
    if (campusHeld || my !== token || budget === Infinity || pumping) return;
    app.focus(_focus);
    const moved = _focus.distanceTo(_last) >= 30, held = [...urgent].filter(t => t.state === 'ready');
    const release = moved || held.length > 2 * budget;
    if (!release && held.length === urgent.size) return;
    _last.copy(_focus);
    if (release) for (const t of held) urgent.delete(t);
    trim();
    pump(my);
  }

  function nextTile() {
    const want = wanted();
    // while paused (data saver) only tiles someone asked for by name load
    const pending = tiles.filter(t => t.state === 'queued' && (paused ? urgent.has(t) : !want || !t.center || want.has(t)));
    if (!pending.length) return null;
    for (const t of pending) if (urgent.has(t)) return t; // it stays urgent through failures and retries (see rebalance)
    app.focus(_focus); camera.getWorldDirection(_dir); _dir.y = 0;
    const dir = _dir.lengthSq() > 1e-6 ? _dir.normalize() : null;
    const order = orderTiles(pending, { x: _focus.x, z: _focus.z }, dir && { x: dir.x, z: dir.z });
    // from above, what the view still misses comes first: the tiles round the campus with no square of their own (the
    // town, the far houses: 9 MB; the skirt, the ground, came in the first batch) and the squares in view, with nothing
    // standing in for them. For a walker the town comes last
    if (app.state.mode === 'orbit') {
      const seen = new Set(inView()), missing = order.find(t => t.center ? seen.has(t) && !shown(t) : !t.stand);
      if (missing) return missing;
    }
    // a square's shrub leaves (`late`, tools/web-export/leaves.mjs) wait for the rest of their square, so a walker
    // stands in it before its hedges fill in, and the leaves of a near square still come before a farther square
    return order.find(t => t.center && (!t.late || squareIn(t))) ?? order.find(t => t.center) ?? order[0];
  }

  /**
   * Load the campus. Resolves when every tile is in (or failed). `limit` keeps only the N nearest centred tiles (testing).
   * `stream: false` stops after the first batch until `world.resume()` is called (data-saver connections).
   * `profile` 'lite' (phones) keeps only the LITE_TILES centred tiles nearest the view in memory and loads the light
   * version of each tile that has one (the manifest's `lite`: the 4 km skirt, tools/web-export/skirt_lite.mjs);
   * `loadAll` moves it to 'full'.
   */
  async function load({ limit = Infinity, stream = true, focus = null, begin = null, profile: start = 'full' } = {}) {
    dispose();
    const my = ++token; abort = new AbortController();
    base = './models/main/';
    const man = await (await fetch(base + 'manifest.json', { cache: 'no-cache', signal: abort.signal })).json();
    if (my !== token) return;
    const lite = start === 'lite';
    let list = man.tiles.map(t => ({ ...(lite && t.lite ? lightOf(t) : t), state: 'queued', root: null, got: 0 }));
    const b = boundsOf(list);
    const at = focus ?? (b ? { x: (b.minX + b.maxX) / 2, z: (b.minZ + b.maxZ) / 2 } : { x: 0, z: 0 });
    if (limit < Infinity) {
      const keep = new Set(nearestTiles(list, at, limit));
      list = list.filter(t => !t.center || keep.has(t));
    }
    tiles = list; profile = start; small = lite; budget = lite ? LITE_TILES : Infinity; hide = new Set(man.hide || []); texSizes = man.tex || {};
    app.bounds.makeEmpty();
    if (b) app.bounds.set(new THREE.Vector3(b.minX, Infinity, b.minZ), new THREE.Vector3(b.maxX, -Infinity, b.maxZ));
    Object.assign(progress, { loaded: 0, total: tiles.reduce((s, t) => s + t.bytes, 0) + sharedBytes(tiles, texSizes), tiles: 0, count: tiles.length });
    app.emit('scene:start', { manifest: man, focus: at, base });

    // the squares round where the visitor begins (the walk's start, unless a shared view names a place) come first
    // (a shared view can look down on that square, so nothing is left out for one)
    const first = firstBatch(tiles, begin ?? at, FIRST_TILES, { stay: !stream || !begin });
    progress.first = first.reduce((s, t) => s + t.bytes, 0) + sharedBytes(first, texSizes);
    await Promise.all(first.map(t => loadTile(t, my)));
    if (my !== token) return;
    if (first.length && !first.some(t => t.state === 'ready')) throw first[0].error; // the retry timer may have queued them again
    home(at);
    floorWanted = true; addFloor();
    app.emit('scene:ready');
    if (stream) {
      // the far versions of the squares in view first, so the land under the missing ones is soon covered
      await Promise.all([lite && man.town && loadTown(man.town, my), loadLods(my, { viewOnly: true })]); // data saver: only the first batch
    }
    if (my !== token) return;

    if (!stream && tiles.some(t => t.state === 'queued')) {
      paused = true; app.emit('progress', progress);
      await new Promise(r => { resume = r; });
      if (my !== token) return;
      paused = false; app.emit('progress', progress);
      while (pumping) await new Promise(r => setTimeout(r, 100)); // a tile asked for during the pause is still arriving
      if (my !== token) return;
    }
    await pump(my);
    if (my !== token) return;
    complete = true; app.emit('scene:complete');
    if (budget !== Infinity) watch = setInterval(() => rebalance(my), 600);
    // every square has its far version or its full tile now: the floor under them has done its work
    loadLods(my).then(() => {
      if (my !== token) return;
      floorWanted = false;
      if (floor) { scene.remove(floor); floor.geometry.dispose(); floor.material.dispose(); floor = null; app.invalidate(); }
    });
  }
  /** A tile's light version: its own entry with the light file, the full entry kept for `loadAll`. */
  const lightOf = t => ({ ...t, file: t.lite, bytes: t.lite_bytes, tex: undefined, full: t });
  /**
   * The one profile change, lite to full: drop the memory budget and load every tile, and the full version of each
   * light one (each light version stays until its full version is in). Sends `profile`, then `scene:complete` when
   * all of them are in: again if it came already.
   */
  async function loadAll() {
    if (profile !== 'lite') return;
    profile = 'full'; budget = Infinity; clearInterval(watch);
    app.emit('profile', { profile });
    for (const t of tiles.filter(t => t.full)) {
      const full = { ...t.full, state: 'queued', root: null, got: 0, replaces: t };
      tiles.push(full); progress.total += full.bytes + sharedBytes([full], texSizes); progress.count++;
    }
    app.emit('progress', progress);
    // still streaming the first round (or paused): that run's pump takes the new tiles and sends scene:complete
    if (!complete) return;
    const my = token;
    while (pumping) await new Promise(r => setTimeout(r, 100)); // a rebalance pump: pump() would return at once
    if (my !== token) return;
    await pump(my);
    if (my !== token) return;
    app.emit('scene:complete');
    loadLods(my);
  }
  /** A full version is in: drop the light version it replaces. */
  function replaced(tile) {
    const old = tile.replaces; tile.replaces = null;
    if (!old) return;
    tiles = tiles.filter(t => t !== old); progress.count--; progress.total -= old.bytes; urgent.delete(old);
    if (old.stand) dropStand(old);
    if (old.root) evict(old);
    else if (old.state === 'loading') old.state = 'dropped'; // loadTile frees it when it lands
    else if (old.state === 'error') progress.loaded -= old.bytes; // a failed tile counted as loaded
  }

  // The proxy stand-ins are not in the scene graph: drop their BVHs with the scene.
  function home(at) { app.home ??= new THREE.Vector3(at.x, 0, at.z); }

  // ---- collision ----
  /** Bring the collision boxes of the meshes under `obj` to where they are now (doors.js, after a leaf moved). */
  function refit(obj) {
    obj.updateMatrixWorld(true);
    for (const c of colliders) {
      for (let p = c.mesh; p; p = p.parent) if (p === obj) { c.box.copy(c.mesh.geometry.boundingBox).applyMatrix4(c.mesh.matrixWorld); break; }
    }
  }
  function ensureBVH(c) {
    const g = c.mesh.geometry;
    if (!g.boundsTree) g.boundsTree = withFullRange(g, () => new MeshBVH(g, { strategy: CENTER, maxLeafTris: 12, indirect: true }));
    return g.boundsTree;
  }
  const ray = new THREE.Raycaster(); ray.firstHitOnly = true;
  const _p = new THREE.Vector3(), _hits = [], _n = new THREE.Vector3(), _cand = [];

  /**
   * First solid surface along a ray, in world space.
   * `builtOnly` skips meshes whose BVH is not built yet (never stalls; may miss).
   * `bigOnly` keeps to wide surfaces (ground, paving, roofs) and ignores small objects.
   */
  function raycast(origin, dir, far = Infinity, { builtOnly = false, bigOnly = false } = {}) {
    ray.set(origin, dir); ray.near = 0;
    _cand.length = 0;
    for (const c of colliders) {
      if (c.glass || (builtOnly && !c.mesh.geometry.boundsTree) || (bigOnly && !c.big) || c.mesh.userData.doorOpen) continue;
      let enter = 0;
      if (!c.box.containsPoint(origin)) {
        if (!ray.ray.intersectBox(c.box, _p)) continue;
        enter = origin.distanceTo(_p);
      }
      if (enter <= far) _cand.push({ c, enter });
    }
    _cand.sort((a, b) => a.enter - b.enter);
    let best = null;
    for (const { c, enter } of _cand) {
      if (best && enter > best.distance) break;
      ensureBVH(c);
      ray.far = best ? best.distance : far; _hits.length = 0;
      c.mesh.raycast(ray, _hits); // straight to the mesh: layers do not apply, so far-swapped full tiles still collide
      const h = _hits[0];
      if (h && (!best || h.distance < best.distance)) best = h;
    }
    if (!best) return null;
    const normal = best.face ? _n.copy(best.face.normal).transformDirection(best.object.matrixWorld).clone() : new THREE.Vector3(0, 1, 0);
    if (normal.dot(dir) > 0) normal.negate(); // double-sided surfaces: face the ray
    return { point: best.point, normal, distance: best.distance, object: best.object };
  }

  const DOWN = new THREE.Vector3(0, -1, 0), _o = new THREE.Vector3();
  /**
   * Height of the walkable ground at (x, z): the first surface down from `fromY` (default: over the whole
   * campus) a person can stand on (ground-math.js: not a wall, not a tree). Every ground-height lookup goes through it.
   * Read from just over a nearby walker's height (`CLIMB`), so roofs and canopies above are not reached.
   */
  function groundAt(x, z, fromY = null, opts) {
    return scanDown(top => castDown(x, z, top, opts), fromY ?? skyTop());
  }
  /** Every walkable surface at (x, z), highest first: the ground, deck levels, floors, stair landings, a flat roof. */
  function groundsAt(x, z, opts) {
    return surfacesDown(top => castDown(x, z, top, opts), skyTop());
  }
  /** The first surface from the sky down at (x, z): { y, ny, name (the object), mat (its material), cat } or null. */
  function topAt(x, z, opts) { return castDown(x, z, skyTop(), opts); }
  const skyTop = () => (isFinite(app.bounds.max.y) ? app.bounds.max.y + 50 : 1000);
  const throughGlass = p => {
    if (guest) return false;
    const vols = app.rooms?.volumes ?? [];
    return !vols.length || vols.some(v => inVolume(v, p.x, p.y, p.z, GLASS_DOOR_REACH));
  };
  function castDown(x, z, top, opts) {
    const h = raycast(_o.set(x, top, z), DOWN, top + 500, opts); // down to 500 m below sea level
    if (!h) return null;
    const m = [].concat(h.object.material)[0];
    return { y: h.point.y, ny: h.normal.y, name: h.object.name, mat: m?.name ?? '', cat: m?.userData.cat ?? '' };
  }

  const _mouse = new THREE.Vector2(), _pickRay = new THREE.Raycaster();
  function pick(clientX, clientY) {
    const r = app.canvas.getBoundingClientRect();
    _mouse.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    _pickRay.setFromCamera(_mouse, camera);
    return raycast(_pickRay.ray.origin, _pickRay.ray.direction, 8000);
  }

  // ---- capsule against walls (walk mode) ----
  const _seg = new THREE.Line3(), _box = new THREE.Box3(), _lbox = new THREE.Box3(), _inv = new THREE.Matrix4();
  const _frustum = new THREE.Frustum(), _viewProj = new THREE.Matrix4(), _viewBox = new THREE.Box3(), _lo = new THREE.Vector3(), _hi = new THREE.Vector3();
  const _tp = new THREE.Vector3(), _cp = new THREE.Vector3(), _tn = new THREE.Vector3(), _gp = new THREE.Vector3();
  // metres round an interior volume within which its glass (entrance doors, storefronts) stays open to the walker
  const GLASS_DOOR_REACH = 2;
  // with no volumes (?interiors=0, a failed rooms.json, or before it arrives) no building is known to be a shell, so
  // glass stays open everywhere
  /**
   * Push a vertical capsule (world space, `a` bottom sphere centre, `b` top) out of steep surfaces.
   * Adds the horizontal correction to `out` and returns true if it touched a wall. Floors are left to the ground ray.
   */
  function pushOut(a, b, radius, out) {
    _box.makeEmpty().expandByPoint(a).expandByPoint(b).expandByScalar(radius);
    let touched = false;
    for (const c of colliders) {
      if (!c.box.intersectsBox(_box) || c.mesh.userData.doorOpen) continue; // an open door lets the walker through (doors.js)
      const bvh = ensureBVH(c), mw = c.mesh.matrixWorld;
      _inv.copy(mw).invert();
      const s = mw.getMaxScaleOnAxis(), r = radius / s;
      _seg.start.copy(a).add(out).applyMatrix4(_inv); _seg.end.copy(b).add(out).applyMatrix4(_inv);
      _lbox.makeEmpty().expandByPoint(_seg.start).expandByPoint(_seg.end).expandByScalar(r);
      let hit = false;
      bvh.shapecast({
        intersectsBounds: box => box.intersectsBox(_lbox),
        intersectsTriangle: tri => {
          tri.getNormal(_tn).transformDirection(mw);
          if (Math.abs(_tn.y) > 0.6) return; // floor or soffit
          const d = tri.closestPointToSegment(_seg, _tp, _cp);
          if (d >= r) return;
          // glass of a building with an interior lets the walker in (its rooms.json volume, read now: it loads after
          // the first tiles); a shell's glass is a wall (throughGlass)
          if (c.glass && throughGlass(_gp.copy(_tp).applyMatrix4(mw))) return;
          _cp.sub(_tp); _cp.y = 0; // walls only push sideways
          if (_cp.lengthSq() < 1e-12) return;
          _cp.normalize().multiplyScalar(r - d);
          _seg.start.add(_cp); _seg.end.add(_cp); hit = true;
        },
      });
      if (!hit) continue;
      // the moved segment start, back in world space, minus where the capsule began
      _tp.copy(_seg.start).applyMatrix4(mw).sub(a);
      out.x = _tp.x; out.z = _tp.z; touched = true;
    }
    return touched;
  }

  /** Whether a mesh whose collision is not built yet covers the point `p` from above: a ray with `builtOnly` passes
   * through it, so a hit at `p` may lie under it (a lawn under a plaza's paving). */
  function unbuiltOver(p) {
    for (const c of colliders) {
      if (c.mesh.geometry.boundsTree || c.mesh.userData.doorOpen) continue;
      const b = c.box;
      if (p.x >= b.min.x && p.x <= b.max.x && p.z >= b.min.z && p.z <= b.max.z && b.max.y > p.y + 0.005) return true;
    }
    return false;
  }
  /** Build the BVHs within `radius` metres of a point, yielding between meshes so the page stays alive. */
  async function warm(x, z, radius = 60) {
    const my = token;
    _box.set(new THREE.Vector3(x - radius, -Infinity, z - radius), new THREE.Vector3(x + radius, Infinity, z + radius));
    const todo = colliders.filter(c => !c.mesh.geometry.boundsTree && c.box.intersectsBox(_box));
    for (const c of todo) {
      if (my !== token) return;
      ensureBVH(c);
      await new Promise(r => setTimeout(r));
    }
  }
  // Build the BVHs within WARM_RADIUS of the view, nearest first, while the view is still, so picks rarely stall.
  // The rest of the campus stays unbuilt until someone looks there: BVHs for everything would cost hundreds of MB.
  const WARM_RADIUS = 250;
  let warming = false;
  app.on('camera', () => warmIdle());
  function warmIdle() {
    if (campusHeld || warming) return; warming = true;
    const my = token;
    const tick = deadline => {
      if (my !== token) { warming = false; return; }
      app.focus(_focus);
      let next = null, nd = Infinity;
      for (const c of colliders) {
        if (c.mesh.geometry.boundsTree) continue;
        const d = c.box.distanceToPoint(_focus) + c.tris * 1e-4; // near and small first
        if (d < nd) { nd = d; next = c; }
      }
      if (!next || nd > WARM_RADIUS) { warming = false; return; }
      if (deadline.timeRemaining() > 4 && app.isIdle()) ensureBVH(next);
      idle(tick);
    };
    idle(tick);
  }

  /** The centred tiles in the camera frustum, interiors left out. */
  function inView() {
    const cam = camera, b = app.bounds;
    cam.updateMatrixWorld(); // a pose set since the last draw (the first view, at scene:ready) counts
    _frustum.setFromProjectionMatrix(_viewProj.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    const y0 = isFinite(b.min.y) ? b.min.y : -1000, y1 = isFinite(b.max.y) ? b.max.y : 1000;
    return tilesInView(tiles, (x0, z0, x1, z1) => _frustum.intersectsBox(_viewBox.set(_lo.set(x0, y0, z0), _hi.set(x1, y1, z1))));
  }

  return {
    load, loadAll, dispose, raycast, groundAt, groundsAt, topAt, pick, pushOut, warm, unbuiltOver,
    get budget() { return budget; }, get profile() { return profile; }, get townIn() { return townIn(); },
    updateLods, refit, get lods() { return lods.length; },
    get tiles() { return tiles; },
    get group() { return group; },
    get progress() { return progress; },
    get paused() { return paused; },
    resume() { resume?.(); resume = null; },
    // a square can hold more than one tile (the two source models overlap in places)
    // ready, or failed SETTLE_FAILS times in a row: a waiter goes ahead over a hole then, and the retries go on
    isLoaded(x, z) { return guest ? true : tilesAt(x, z).every(t => t.state === 'ready' || t.fails >= SETTLE_FAILS); },
    /**
     * The tiles the camera sees now and how far they are: { ready, loaded, total } (bytes). A tile counts as in when it
     * is ready, its far version is in (the lite profile keeps only the nearest tiles), or either has settled after its
     * retries, as in isLoaded.
     */
    viewState() {
      const seen = inView();
      let loaded = 0, total = 0, ready = true;
      for (const t of seen) {
        const done = shown(t);
        total += t.bytes; loaded += done ? t.bytes : Math.min(t.got, t.bytes);
        if (!done) ready = false;
      }
      return { ready, loaded, total };
    },
    /** What holds the first view (#620): the loader's flags and each tile in view not yet shown (waitingTiles). */
    viewWaiting() {
      return { paused, pumping, urgent: urgent.size, tiles: waitingTiles(inView(), shown, t => urgent.has(t)) };
    },
    prioritize(x, z) {
      if (guest) return;
      // not only queued: a tile that failed or is loading stays asked for, so its retries come first (also while paused)
      for (const t of tilesAt(x, z)) if (t.state !== 'ready') urgent.add(t);
      if (paused && urgent.size) pump(token); // nothing else is pumping while the download is on hold
    },
    tileAt: (x, z) => guest ? true : tileAt(tiles, x, z),
    /** Whether every tile over (x, z) is in, not only settled after failing (see isLoaded). */
    isReady(x, z) { return guest ? true : tilesAt(x, z).every(t => t.state === 'ready'); },
    /** Hide the campus and stop streaming while a guest world (Newark) is shown. */
    holdCampus(on) {
      campusHeld = !!on;
      group.visible = !campusHeld;
      if (floor) floor.visible = !campusHeld;
      if (!campusHeld) { pump(token); retryLater(token); }
    },
    /** Collision, picks and ground height use `root` only, until clearGuest. */
    useGuest(root) {
      if (!campusColliders) campusColliders = colliders;
      colliders = []; guest = root; collect(root);
    },
    clearGuest() {
      if (campusColliders) colliders = campusColliders;
      campusColliders = null; guest = null;
    },
    /** A mesh outside the tiles (the finds' art) that the walker collides with, until removeSolid. */
    addSolid(mesh) { mesh.updateMatrixWorld(true); collect(mesh); },
    removeSolid(mesh) { colliders = colliders.filter(c => c.mesh !== mesh); },
  };
}
