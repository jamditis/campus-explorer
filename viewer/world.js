// Streams the GLB tiles of the campus (models/main/manifest.json) and owns the collision index.
// The view is usable after the far-field ground and the nearest tiles; the rest load nearest-first
// around whatever the user is looking at. Collision trees (BVH) are built part by part: ahead of a walker, while the
// view is still, and the first time a ray needs one.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { MeshBVH, CENTER, acceleratedRaycast } from 'three-mesh-bvh';
import { TILE_SIZE, orderTiles, nearestTiles, firstBatch, tileAt, boundsOf, squareDistance, inFrame, tilesInView, missingSquares, waitingTiles, shownInView, clearOf, underfoot, inFront } from './schedule.js';
import { dirOf, resolveUri, imageIndex, imageUri, textureKey, createTextureShare, sharedBytes, newBytes, freeMaterials, createMaterialShare, shareMaterials } from './texshare.js';
import { nearFor, chooseTiles, loadOrder, nearness, pointsOf, bytesOf, contentsOf, guessContents, createAsks, createWay, ASK_M, KEEP } from './near-math.js';
import { inCampusBox } from './pose-math.js';
import { withFullRange } from './treelod-math.js';
import { bring, fetchBytes, fetchEither, fetchJson, retryWait, SETTLE_FAILS } from './fetching.js';
import { scanDown, surfacesDown } from './ground-math.js';
import { compileReady } from './compile.js';
import { headOf, shellOf } from './early-math.js';
import { createUpload, STEP } from './upload.js';
import { inOrder, sharing } from './bloomfield-math.js';
import { MOST, staysHere } from './parts.js';
import { createHorizon } from './horizon.js';
import { HANDRAIL, createSolids, groupTriangles, aheadOf } from './solids-math.js';
import { fitImage, LITE_TEX } from './fit.js';
import { readsBlocks } from './blocks.js';
import { rayMesh } from './loan.js';
import { createLevels } from './levels.js';
import { createLand } from './land-levels.js';
import { zoomOf, BASE_FOV } from './shot-math.js';
import { stillScene, stillGroup, freeze } from './still.js';
import { clockPart } from './clocks-math.js';
import { LAWN_TONE } from './farview-math.js';
import { isWideAndLow } from './land-math.js';
import { isWords, wordsIn } from './words.js';

THREE.Mesh.prototype.raycast = acceleratedRaycast;

const FIRST_TILES = 4;       // centred tiles that must be in before the view is shown
const TOWN_HALF = 100;       // m from the middle of what stands on a square of a town to its edges, at most
const PARALLEL = 3;          // tiles on their way at once while every tile is asked for; else near-math.js says
const LOOK_MS = 600;         // the way of the visitor is looked at so often, beside each camera move
const DROP_MS = 16;          // between two tiles that leave the memory: no more than one a frame
const WARM_RADIUS = 250;     // metres round a still view whose collision is built in idle time
const AHEAD = 60, AHEAD_MS = 3; // metres before a walker, and time in a frame, for collision that is built while walking
const SLICE_MS = 6;          // of collision in one task (warm)
const PART_TRIS = 3000;      // a bigger mesh comes apart before its collision tree is built: no build is a long task
const TURN = 16;             // shapes that go back to the chip together (unstow)
const SPLIT_TRIS = 60000;    // one bigger than this does so when it arrives
const MATERIAL_MAPS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap'];
const idle = fn => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 500 }) : setTimeout(() => { const t = performance.now(); fn({ timeRemaining: () => 8 - (performance.now() - t) }); }, 60));

/**
 * @param app the shared app object (see docs/VIEWER.md)
 * @param prepare called with (root, tile, turn) once per tile before it is added: materials, textures, culling; each piece of it in a `turn(job)`
 * @param release called with (root) when a tile is dropped from memory
 */
export function createWorld(app, prepare, release = () => {}) {
  const { renderer, scene, camera, parts, pictures } = app;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const upload = createUpload(app); // the way to the graphics chip, in steps
  app.pictures.toChip = (t, wanted) => upload.pass([t], wanted);
  // a shared image is decoded once for all the tiles that use it, and no picture stays once the GPU has it (pictures.js)
  let asks = null; // the parse that starts now: { owner, max }
  loader.register(parser => { if (asks) parser.textureLoader = pictures.loader(parser.textureLoader, asks); return { name: 'pictures' }; }).register(parser => wordsIn(parser, () => app.invalidate()));
  renderer.domElement.addEventListener('webglcontextrestored', async () => {
    levels.restore(); // before the first picture: it cannot send a shape that has left the page
    parts.restore();
    await pictures.restore(() => { app.look?.invalidateShadows(); app.invalidate(true); }); // leaves throw their shadow by their picture, and those drawn at once had none
  });
  // geometry decoding off the main thread keeps orbiting smooth while tiles stream in
  MeshoptDecoder.useWorkers?.(Math.max(1, Math.min(3, (navigator.hardwareConcurrency || 4) - 1)));

  stillScene(scene); // so no picture brings the tiles' matrices up again (still.js)
  let group = stillGroup('campus'); scene.add(group);
  const horizon = createHorizon(scene); // the far country, which another place shows too
  // land-coloured ground under the campus, 2 m below its lowest ground, so a square not in yet (the view opens on the
  // first batch) and the town round it (it loads later, with its own ground) show land, never the sky; not a collider,
  // not in the campus group. The town lies lower than the floor, so once the town is in the floor is cut to the squares
  // still missing (trimFloor), and shows no more once something stands in all of them
  let floor = null, floorWanted = false; // wanted from the first batch on
  // FLOOR_DROP: m under the lowest ground (that of the last level may lie up to 1 m low, tools/web-export/levels.mjs)
  const FLOOR_DROP = 2;
  const floorTone = () => (app.look?.lawnGround ? app.look.lawnGround(new THREE.MeshStandardMaterial({ roughness: 0.95, envMapIntensity: 0.3 })) : new THREE.MeshLambertMaterial({ color: new THREE.Color(...LAWN_TONE) }));
  /** The floor's shaders are asked for before its size is known: it joins the scene last, right before the first picture. */
  let floorMat = null;
  function warmFloor() { if (floor || floorMat || !app.look?.warm) return; floorMat = floorTone(); app.look.warm([new THREE.Mesh(floorGeometry([[0, 0, 1, 1]]), floorMat)]); }
  function addFloor() {
    const b = app.bounds; if (b.isEmpty() || !isFinite(b.min.y)) return;
    // the skirt's own material (look.lawnGround: the lawn, the land map by position, the haze), so the floor reads as
    // the land round the campus, never as a flat colour
    const mat = floorMat ?? floorTone(); floorMat = null;
    floor = new THREE.Mesh(floorGeometry([[b.min.x, b.min.z, b.max.x, b.max.z]]), mat);
    floor.position.y = b.min.y - FLOOR_DROP;
    floor.name = 'floor'; floor.matrixAutoUpdate = false; floor.updateMatrix();
    scene.add(floor); trimFloor(); app.look?.arrive([floor]);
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
    const H = TILE_SIZE / 2, left = missingSquares(tiles, t => t.state === 'ready' || (!!t.square && levels.stands(t.square)));
    const key = left.join(';'); if (floor.userData.left === key) return;
    floor.userData.left = key; floor.geometry.dispose();
    floor.geometry = floorGeometry(left.map(([x, z]) => [x - H, z - H, x + H, z + H])); showFloor();
  }
  /** It has squares to cover, and the campus shows (another place has ground of its own). */
  const showFloor = () => { if (floor) floor.visible = !campusHeld && floor.userData.left !== ''; };
  const nameOf = file => file.replace('.glb', '').split('/').pop();
  let tiles = [], solids = createSolids(), token = 0, abort = null, base = '', paused = false, resume = null;
  let campusHeld = false, campusSolids = null, guest = null; // another place (away.js) has solids of its own, the campus's wait here
  let landAsked = false; // the net of heights for the land past the far land's edge (horizon.js): once, when the far land is in, tried until it is there (fetching.js)
  const closeLand = () => { if (landAsked || !horizon.open) return; landAsked = true; bring(() => fetchJson('./viewer/horizon.json')).then(net => { horizon.close(net); app.invalidate(true); }).catch(e => console.error(e)); };
  let farWanted = false; // another place is in, and the far country that it shares with the campus is not: it comes now (bringHorizon)
  let resting = false, light = new AbortController(); // resting: another place loads, and has the whole line; light: the levels that are on their way
  let near = null, begins = null;        // { ring or byEye, cap, levels } (near-math.js), and where the walk begins, until the opening view is left. null: every tile stays
  let views = [], narrow = false;        // what is about to be shown (foresee); narrow: nothing beside the picture and those views is needed
  let townViews = [];                    // the same in another place, whose squares come by themselves: these only say which come first
  let crew = new Set(), flowing = false, viewing = false; // the loads on their way (pump); flowing: the first batch is in, the rest comes; viewing: the levels of the first view do
  let wake = null, opening = []; // wake: what the first file of the campus brings with it, once; opening: the first batch of a visit that began in another place
  let bringStart = null, aimAt = null, hurried = false; // bringStart: loads the squares of the walk's start ahead of the opening view (startIn), until that stands; hurried: a walker waits for them, and no level starts meanwhile
  let landings = new Set(), beside = new Set(); // landings: told of each file that is here. beside: squares of the walk's start that lie outside its first picture: nobody waits for them while the cover is on
  let watch = 0, thinning = 0, complete = false; // complete: this run sent scene:complete
  let profile = 'full'; // 'lite' (light versions, a phone's ring and cap) or 'full'; loadAll moves lite to full
  let small = false; // this run started lite: textures within LITE_TEX for the whole run, after loadAll too (fitTextures)

  // a square's shrub leaves (late), and what is not seen from the start (clearOf) for a walker there, are not ground to
  // wait for: the walker stands in the square before they arrive
  const reaching = (x, z) => tiles.filter(t => t.center && !t.late && !clearOf(t, x, z) && squareDistance(t, x, z) === 0);
  const tilesAt = (x, z) => reaching(x, z).filter(t => underfoot(t, x, z));
  // a late tile's square is in (or settled): until then the square's level draws its shrubs
  const squareIn = t => reaching(t.center[0], t.center[1]).every(o => o.state === 'ready' || o.fails >= SETTLE_FAILS);
  // a tile in view holds the first view no longer: its square stands, or it is in, or it has settled after its retries (shownInView). In a
  // campus without levels (an older manifest) a phone shows only what is near (inView)
  let onlyNear = null;
  const shown = t => shownInView(t, SETTLE_FAILS) || (!!onlyNear && !onlyNear.has(t));
  // the tiles round the campus with no square (the town, the far houses, the skirt) are in or settled after their retries
  // (on lite the light stand-in of the town's ground counts for the tiles it stands for: loadTown)
  const townIn = () => tiles.every(t => t.center || t.stand || t.state === 'ready' || t.fails >= SETTLE_FAILS);
  const asked = createAsks(); // the tiles that someone waits for by name (prioritize)
  const progress = { loaded: 0, total: 1, tiles: 0, count: 0 };
  // images several tiles share (models/main/tex/): one texture for all of them, and their bytes counted once
  const textures = createTextureShare();
  // equal materials of several tiles, once dressed (look.js decorate): one for all of them. The skyline's are its own, and
  // the scripted tiles' glass is another than the others' (glass-look.js seeThrough), and that of the levels (`lv_`) is never looked through
  const materials = createMaterialShare(), OWN = /^(skyline|plain)$/;
  const share = root => { if (!OWN.test(root.name)) shareMaterials(root, materials, /^(sw|lv)_/.exec(root.name)?.[0] ?? ''); };
  let texSizes = {}, texSeen = new Set();

  function free(root) {
    parts.release(root); const mats = new Set();
    root.traverse(o => {
      if (!o.isMesh) return;
      o.geometry.boundsTree = null; o.geometry.dispose();
      for (const m of [].concat(o.material)) if (m) mats.add(m);
    });
    freeMaterials(new Set([...mats, ...materials.release(root)]), MATERIAL_MAPS, textures); // a common material goes with the last tile that wears it
    textures.release(root); pictures.release(root); // a shared texture goes with the last tile that uses it
  }
  function dispose() {
    token++; abort?.abort(); abort = null; light.abort(); light = new AbortController(); resting = false; for (const t of tiles) t.early?.then(r => { if (r) free(r); }, () => {}); clearInterval(watch); clearTimeout(thinning); clearTimeout(retryTimer); retryTimer = 0; retryTimerAt = Infinity;
    freeMaterials(materials.clear(), MATERIAL_MAPS, textures); parts.clear(); free(group); free(horizon.clear()); textures.clear(); pictures.clear(); texSeen = new Set();
    scene.remove(group); group = stillGroup('campus'); scene.add(group);
    if (floor) { scene.remove(floor); floor.geometry.dispose(); floor.material.dispose(); floor = null; }
    floorWanted = viewing = hurried = false; landings.clear(); beside.clear(); bringStart = aimAt = wake = null; opening = []; levels.stop(); land.stop();
    tiles = []; stowing++; shapes.clear(); solids = createSolids(); campusSolids = guest = null; gaps.clear(); campusHeld = farWanted = false; parked = null; changes++; asked.clear(); pictureSizes.clear(); way = createWay(); crew = new Set(); near = begins = null; views = []; narrow = false; thinning = 0; paused = flowing = false; resume = null; profile = 'full'; small = false; complete = false;
    Object.assign(progress, { loaded: 0, total: 1, tiles: 0, count: 0 });
  }

  // What is solid, filed by ground cell (solids-math.js): { mesh (what a ray is cast at), of (the mesh of the tile), box, tris, big, glass, tile, file (where it lies) }
  const solidOf = new WeakMap(), gaps = new Map(), lean = new WeakSet(); let changes = 0; // mesh of a tile -> its solids; gaps: root of the guest whose points are out -> its box; lean: roots that have only places since then; `changes` counts what came and went
  function file(c, n) { c.file.add(c, n); const l = solidOf.get(c.of); if (l) l.push(c); else solidOf.set(c.of, [c]); }
  function collect(root, tile = null) {
    changes++;
    const to = (tile && campusSolids) || solids, few = lean.has(root); // a tile that finishes while another place is shown belongs to the campus, not to the guest
    root.traverse(o => {
      // not `visible`: screen-size culling flips that every frame
      if (!o.isMesh || o.isInstancedMesh || o.userData.filler || clockPart(o.name) === 'hand' || o.userData.waves) return; // a clock's hands turn (clocks.js), high on a wall; a flag waves (flags.js), high on its pole
      const m = Array.isArray(o.material) ? o.material[0] : o.material;
      if (m?.userData.leaf) return; // you walk through foliage
      if (HANDRAIL.test(m?.name ?? '')) return; // a hand holds it, no body stops at it: the wall it is fixed to does
      // glass: rays and picks look through it, but it is a wall to the walker (pushOut)
      const glass = !!m?.userData.glass;
      const g = o.geometry; if (!g.boundingBox) g.computeBoundingBox();
      const tris = (g.index ? g.index.count : g.attributes.position.count) / 3;
      const box = g.boundingBox.clone().applyMatrix4(o.matrixWorld);
      // `big`: wide and not tall, so ground, paving or a roof rather than a post or a bench (see raycast's bigOnly)
      const big = isWideAndLow(box.getSize(_ms), o.userData);
      const c = { mesh: few ? rayMesh(o) : o, of: o, box, tris, big, glass, tile, file: to }; file(c); apart(c, SPLIT_TRIS);
    });
  }

  const built = c => !!c.mesh.geometry.boundsTree;
  /**
   * `c` itself, or the parts that now stand for it: a mesh of more than PART_TRIS triangles comes apart the first time something needs its tree
   * (the terrain, more than SPLIT_TRIS, when it arrives, and its parts again in the same way). Each part is a mesh outside the scene with the
   * vertices of the whole, so its own small tree is built only when someone comes there.
   */
  function apart(c, most = PART_TRIS) {
    if (c.tris <= most || built(c)) return [c];
    const { of } = c, g = c.mesh.geometry, pos = g.attributes.position, view = pos.isInterleavedBufferAttribute ? { array: pos.data.array, step: pos.data.stride, at: pos.offset } : { array: pos.array };
    const unit = pos.normalized ? THREE.MathUtils.denormalize(1, view.array) : 1; // whole numbers that stand for -1 to 1 (KHR_mesh_quantization)
    const all = groupTriangles(view, g.index?.array ?? null, c.tris, most).map(({ index, min, max }) => {
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', pos); geo.setIndex(new THREE.BufferAttribute(index, 1));
      geo.boundingBox = new THREE.Box3(new THREE.Vector3(...min).multiplyScalar(unit), new THREE.Vector3(...max).multiplyScalar(unit));
      const mesh = new THREE.Mesh(geo, of.material); mesh.matrixWorld = of.matrixWorld; // the same matrix: a part moves with its mesh
      return { ...c, mesh, box: geo.boundingBox.clone().applyMatrix4(of.matrixWorld), tris: index.length / 3 };
    });
    c.file.remove(c); solidOf.set(of, solidOf.get(of).filter(o => o !== c)); for (const p of all) file(p, c.n);
    return all;
  }
  /** The parts of `c` that `wanted` says, small enough to build. */
  const partsOf = (c, wanted) => apart(c).flatMap(p => (!wanted(p) ? [] : p.tris > PART_TRIS && !built(p) ? partsOf(p, wanted) : [p]));

  /** Parse a tile's bytes; its shared images are held for its root until free(). */
  async function parse(buf, path, max) {
    const owner = {}; asks = { owner, max: small ? max : Infinity };
    const parsed = loader.parseAsync(buf, path); asks = null; // the parser is made at once
    try { const gltf = await parsed; pictures.hand(owner, gltf.scene); return gltf; } catch (e) { pictures.release(owner); throw e; }
  }
  /** Bytes of a level or the light town: not in `progress`, but the line is alive (the overlay's stall rule, ui.js). */
  const arrived = () => app.emit('bytes');
  /** The bytes of `file` as a scene that is called `name`, its pictures shared and within the limit of the device; null when run `my` is over. */
  async function unpack(buf, file, name, my) {
    const path = base + dirOf(file), gltf = await parse(buf, path, LITE_TEX), root = gltf.scene; // image URIs are relative to the file's own folder
    try {
      root.name = name; shareTextures(gltf, root, path, base + file); strip(root); dropUnmaterialled(gltf);
      await fitTextures(root, LITE_TEX); await lendTextures(root, LITE_TEX);
    } catch (e) { free(root); throw e; }
    if (my !== token) { free(root); return null; }
    return root;
  }
  const GONE = new Error('not wanted any more');
  const spread = inOrder(sharing(() => upload.turn()));
  /** turn(job) for the work on what arrives: one piece of it after a picture, small ones together, while it is `wanted()`; else it ends with GONE. */
  const inTurns = wanted => job => spread(() => { if (!wanted()) throw GONE; return job(); });
  // The first picture of a walk has the graphics chip for itself: the shaders of what comes between the walker's own squares and that picture wait for it, 3 s at most. The second picture is drawn when the chip is through with the first
  let after = 0, holding = null; // after: pictures since the cover went
  app.on('frame', () => { if (app.covered) after = 0; }); app.on('drawn', () => { after++; });
  const late = () => after < 2 && app.state.ready && app.state.mode === 'walk' && !hurried && !away();
  const firstPicture = () => holding ??= new Promise(done => { const end = () => { clearTimeout(timer); app.off('drawn', on); holding = null; done(); }, on = () => { if (after > 1) end(); }, timer = setTimeout(end, 3000); app.on('drawn', on); });
  /** Compile the shaders of what is under `root` and send it to the graphics chip before it joins the scene, so that adding it stalls no frame. */
  async function toChip(root, wanted, { alone = false } = {}) { // alone: none of its meshes is a part
    if (!alone) parts.plan(root);
    if (late() && !asked.find(t => !beside.has(t) && nameOf(t.file) === root.name)) await firstPicture(); // somebody waits for a tile that was asked for by name
    await compileReady(renderer, parts.toCompile(root), camera, scene, { into: app.look?.drawTarget }); // what it cannot compile is compiled on first draw
    await upload.send(root, texturesOf(root), wanted);
  }

  /** Ask for the shaders of a tile from the list at the head of its file, while the rest of it comes and the cover hides the view. The small scene that asks holds them until the tile wears them: `free()`. */
  function askEarly(tile, my) {
    let shell = null, over = false; const end = () => { over = true; if (shell) { app.look.forget(shell); free(shell); shell = null; } };
    const add = headOf(async json => {
      await app.roomsReady; const small = !over && app.covered && !late() && shellOf(json, { atRoom: app.look.atRoom, most: MOST, keeps: isWords }); if (!small) return;
      try {
        const root = (await loader.parseAsync(small, base)).scene; if (over || my !== token) { free(root); return; }
        shell = root; root.name = nameOf(tile.file); strip(root); app.look.dressAhead(root); parts.plan(root); await compileReady(renderer, parts.toCompile(root), camera, scene, { into: app.look.drawTarget });
      } catch (e) { console.warn('shaders not asked for early', e); }
    });
    return { add, free: end };
  }

  async function loadTile(tile, my) {
    tile.state = 'loading'; tile.got = 0;
    let root, far = null, stood = false; const early = askEarly(tile, my); // stood: it joined the scene, and is no longer this one's to free
    try {
      const come = n => { tile.got += n; progress.loaded += n; app.emit('progress', progress); }, had = tile.early; tile.early = null;
      if (had) { root = await had; come(tile.bytes); } else {
        const came = await tile.came; tile.came = null; if (came) come(came.byteLength);
        const buf = came ?? await fetchBytes(base + tile.file, { signal: abort.signal, onBytes: come, onPart: early.add }); for (const land of landings) land(tile);
        if (my === token && !stillNear(tile)) { putBack(tile); return; } // the visitor has gone on: nothing of it is unpacked, and the browser keeps the file
        root = await unpack(buf, tile.file, nameOf(tile.file), my);
      }
      if (!root) return;
      const wanted = () => my === token && tile.state !== 'dropped', turn = inTurns(wanted);
      await prepare(root, tile, turn);
      await turn(() => { share(root); freeze(root); });
      if (near) { // what it holds is known now, not guessed
        tile.holds = await turn(() => contentsOf(root, tile.file, texturesOf(root), pictureKey, pictureSizes));
        if (!await room(tile, my)) { free(root); release(root); putBack(tile); return; }
        if (my !== token) { free(root); release(root); return; }
      }
      far = await turn(() => horizon.from(root));
      await toChip(root, wanted); if (far && far !== root) await toChip(far, wanted, { alone: true });
      const box = await turn(() => campusBox(root));
      if (!wanted()) throw GONE;
      // solid and in view in one go: nobody walks into what does not show
      if (far && far !== root) collect(far, tile); collect(root, tile); // before a place cuts its box out of it: the tree for picks is of the whole land
      if (far) { horizon.add(tile.far = far); closeLand(); } if (far !== root) group.add(root); stood = true; tile.root = root; tile.state = 'ready'; tile.fails = 0; beside.delete(tile); // still asked for: see letGo
      replaced(tile);
      if (tile.square || tile.levels) updateLevels(); // its square shows it once all of its tiles are in
      if (tile.stand) dropStand(tile);
      if (inFrame(tile)) app.bounds.union(box);
      // the first centred tile in makes the floor if the first batch had none (only the skirt came); a lower one lowers it
      if (floorWanted && !floor) addFloor();
      else if (floor && app.bounds.min.y - FLOOR_DROP < floor.position.y) { floor.position.y = app.bounds.min.y - FLOOR_DROP; floor.updateMatrix(); }
      trimFloor();
      warmIdle(); // collision near the view gets ready in idle time, so picks and the elevation readout do not wait
      progress.tiles++; progress.loaded += newBytes(tile, texSeen, texSizes);
      app.invalidate(true); // lazy: see app.invalidate
      await turn(() => { if (tile.root === root) app.emit('tile', { tile }); app.emit('progress', progress); app.invalidate(true); }); // it can have gone again
    } catch (e) {
      if (root && !stood) { unfile(tile); for (const o of new Set([root, far ?? root])) free(o); release(root); tile.plain = null; }
      if (my !== token || e === GONE || e.name === 'AbortError') return;
      progress.loaded += tile.bytes - tile.got + newBytes(tile, texSeen, texSizes); // keep the bar honest when a tile fails
      tile.state = 'error'; tile.error = e; tile.fails = (tile.fails ?? 0) + 1; beside.delete(tile);
      tile.retryAt = performance.now() + retryWait(tile.fails);
      console.error(e);
      trimFloor(); // the town counts as in once its last tile has settled
      app.emit('tile:error', { tile, error: e });
      retryLater(my);
    } finally { early.free(); }
  }

  // The campus box (app.bounds) grows by the meshes of a centred tile (campusBox), but not by far-field ground
  // (n_t_0_0.glb holds BD_farfield_3DEP_ortho, 2.3 km wide and down to y -54): its floor is the fallback
  // ground height of place moves and the base of the overview, and that mesh put both 150 m underground.
  const _mb = new THREE.Box3(), _ms = new THREE.Vector3();
  function campusBox(root) {
    const box = new THREE.Box3();
    root.traverse(o => {
      if (!o.isMesh) return;
      _mb.setFromObject(o);
      if (!_mb.isEmpty() && inCampusBox(_mb.getSize(_ms))) box.union(_mb);
    });
    return box;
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
  // Swap it for the texture an earlier tile already has, so the GPU holds one copy. look.js sets only anisotropy on a
  // texture, the same for every user.
  const origins = new WeakMap(); // a texture's source -> where its picture can be read again: { url } or { url, image } in a tile's file
  function shareTextures(gltf, root, path, file) {
    const { json, associations } = gltf.parser;
    for (const [t, a] of associations) if (t?.isTexture) {
      const uri = imageUri(json, a.textures);
      origins.set(t.source, uri ? { url: resolveUri(path, uri) } : { url: file, image: imageIndex(json, a.textures) });
    }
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

  // A run that starts lite (phones): every texture within LITE_TEX (viewer/fit.js) before its first upload. The limit
  // follows the device, so it stays after Load full campus (loadAll), which needs it most; a run that starts full keeps
  // every pixel. The pictures in the files of the levels are smaller than that.
  async function fitTextures(root, max) {
    if (!small) return;
    for (const t of texturesOf(root)) {
      const im = await fitImage(t.image, max);
      if (im !== t.image) { t.image = im; t.needsUpdate = true; }
    }
  }
  function texturesOf(root) {
    const all = new Set();
    root.traverse(o => {
      if (!o.isMesh) return;
      for (const m of [].concat(o.material)) if (m) for (const v of Object.values(m)) if (v?.isTexture) all.add(v);
    });
    return all;
  }
  const pictureSizes = new Map(); // picture (pictureKey) -> what it holds on the GPU, bytes
  /** The same for every tile that shows the picture: the address of its file, or of its tile's and its number there. */
  const pictureKey = t => { const o = origins.get(t.source); return !o ? t.uuid : o.image === undefined ? o.url : `${o.url}#${o.image}`; };
  /** From here on each texture of the tile lets its picture go once the GPU has it. */
  const lendTextures = (root, max) => pictures.lend(new Map([...texturesOf(root)].map(t => [t, origins.get(t.source) ?? null])), small ? max : Infinity);

  // ---- the lighter levels of the squares (viewer/levels.js) ----
  // They stand in for a square's full tiles until all of those are in, wherever the visitor is not near, and from the
  // distance on where nobody can tell them apart. Collision and picks use the full tiles.
  /**
   * The shapes under `root`, a level of a square, leave the page once the chip has them and the square's `last` level is in: heights and picks take that one, and
   * this one before (levels.js meet). Returns what lets go of them then. The last level keeps its own: it stands until the others are back after a lost context.
   */
  const lendShapes = (root, last) => {
    const kept = [], gone = function () { if (last.root) this.array = null; else kept.push(this); };
    root.traverse(o => {
      const g = o.geometry; if (!g) return; if (!g.boundingSphere) g.computeBoundingSphere();
      for (const a of [g.index, ...Object.values(g.attributes)]) if (a) (a.data ?? a).onUpload(gone);
    });
    return () => { for (const a of kept.splice(0)) a.array = null; };
  };
  /** File `f` of a level, called `name`, brought to the chip: as `done(root)` says, or null when nobody waits for it any more. `of`: the square or the tile that it stands for. */
  async function takeLevel(f, name, of, wanted, done) {
    const my = token, buf = await fetchBytes(base + f.file, { signal: light.signal, onBytes: arrived });
    while (campusHeld && wanted()) await sleep(200); // it is unpacked on the campus
    const root = wanted() ? await unpack(buf, f.file, name, my) : null; if (!root) return null;
    const undo = () => { free(root); release(root); return null; };
    try {
      for (const o of root.children) o.traverse(p => { p.userData.level = f.k; });
      const turn = inTurns(() => my === token && wanted());
      await prepare(root, of, turn, { level: f.k }); const out = await turn(() => { share(root); freeze(root); return done(root); });
      await toChip(root, wanted); return wanted() ? out : undo();
    } catch (e) { undo(); if (e === GONE) return null; throw e; }
  }
  const place = { add: root => group.add(root), drop: root => { group.remove(root); free(root); release(root); } };
  const levels = createLevels(app, {
    ...place, take: (f, wanted) => takeLevel(f, `lv_${nameOf(f.file)}`, f.square, wanted, root => {
      return { root, letGo: f.base ? null : lendShapes(root, f.square.files.at(-1)), holds: contentsOf(root, f.file, texturesOf(root), pictureKey, pictureSizes, f.base ? 2 : 1) };
    }),
    allIn: s => { const { x, z } = camera.position; return s.tiles.every(t => t.state === 'ready' || t.late || beside.has(t) || (t.clear && (s.cells[0].now === 0 || clearOf(t, x, z)))); }, // what is not seen from the start (clear, beside) may come later: a level in place of what stands there would take it away again
    stays: () => { if (!near) return () => true; const r = ring(), at = points(r); return s => { const n = nearness({ square: s }, at, r); return n.far <= r || n.later < Infinity; }; },
    may: () => !away() && !hurried && (flowing || viewing),
    // the opening view from above is still covered, or someone waits for tiles by name: the levels out of view take none of the line
    spare: () => (app.covered && app.state.mode === 'orbit' && !app.view?.owner && (viewing || !townIn())) || !!asked.find(t => (t.state === 'queued' || t.state === 'loading') && !(t.fails >= SETTLE_FAILS)),
    cap: () => near?.levels ?? Infinity, views: () => views, only: () => narrow,
  });
  // The land round the campus has levels too, on the full profile (viewer/land-levels.js): a phone's ground (`lite`) is lighter than they are. They only
  // spare the chip triangles, so they come once all that is asked for is in
  const land = createLand(app, {
    ...place, take: (tile, f, wanted) => takeLevel(f, nameOf(f.file), tile, wanted, root => root),
    tiles: () => (profile === 'full' ? tiles.filter(t => t.levels && t.cells && t.root) : []), may: () => complete && !away(),
  });
  /** Show in each square, and of each piece of the land, what is right for the camera as it is now, and ask for what is missing. True when a square changed. */
  function updateLevels() { const changed = levels.update(); levels.pump(); if (land.update()) app.invalidate(); land.pump(); return changed; }

  /** What the levels of the squares hold and wait for (levels.js `stats`), with what those of the land wait for; `land`: how many of its pieces draw each level. */
  function allLevels() { const s = levels.stats, l = land.stats; return { ...s, loading: s.loading + l.loading, waiting: [...s.waiting, ...l.waiting], land: l.cells }; }

  // ---- retries: one timer and one rule (fetching.js) for failed full tiles; the levels have their own (levels.js) ----
  // A failed full tile waits in 'error' until its retryAt, then goes back to 'queued' and the pump takes it again. A dropped
  // connection makes many downloads fail at once: the waits double, so they do not all come back at once.
  let retryTimer = 0, retryTimerAt = Infinity;
  function retryLater(my) {
    if (my !== token) return;
    let at = Infinity; for (const t of tiles) if (t.state === 'error') at = Math.min(at, t.retryAt);
    if (at === Infinity || (retryTimer && at >= retryTimerAt)) return; // the timer set already comes first
    clearTimeout(retryTimer); retryTimerAt = at;
    retryTimer = setTimeout(() => {
      retryTimer = 0; retryTimerAt = Infinity;
      if (my !== token) return;
      const now = performance.now();
      for (const t of tiles) if (t.state === 'error' && t.retryAt <= now) { t.state = 'queued'; progress.loaded -= t.bytes; }
      if (flowing || paused || farWanted) pump(my); // before that the load takes them itself (paused: only those asked for by name; farWanted: the far country, for another place)
      retryLater(my);
    }, Math.max(0, at - performance.now()));
  }
  /**
   * On lite, the town's ground as one light file (tools/web-export/town_lite.mjs: a node per tile it stands for), so
   * the town lies round the campus long before those tiles come. Each part goes when its tile is in.
   */
  async function loadTown(file, my) {
    try {
      const g = await loader.parseAsync(await fetchEither(base + file, { signal: abort.signal, onBytes: arrived }), base + dirOf(file));
      if (my !== token) return;
      for (const part of [...g.scene.children]) {
        const tile = tiles.find(t => !t.center && nameOf(t.file) === part.name);
        if (!tile || tile.state === 'ready') { free(part); continue; }
        const wanted = () => my === token && tile.state !== 'ready' && tiles.includes(tile), turn = inTurns(wanted); // else it is in meanwhile, or replaced by its full version (loadAll)
        try { strip(part); await prepare(part, tile, turn, { standIn: true }); await turn(() => freeze(part)); await toChip(part, wanted); } catch (e) { free(part); release(part); if (e === GONE) continue; throw e; }
        if (!wanted()) { free(part); release(part); continue; }
        group.add(part); tile.stand = part;
      }
      trimFloor(); app.invalidate(true);
    } catch (e) {
      if (e.name !== 'AbortError') console.warn('the light town did not load', e); // its tiles come first then (nextTile)
    }
  }
  function dropStand(tile) { group.remove(tile.stand); free(tile.stand); release(tile.stand); tile.stand = null; }

  // ---- the tiles near the visitor, by distance and under a cap (near-math.js), on both profiles; loadAll ends it ----
  // Beyond them the levels stand. A tile that no level stands in for (`alone`: a tower clock, trunks that a walker meets) stays.
  const _focus = new THREE.Vector3(), _dir = new THREE.Vector3(), _last = new THREE.Vector3(Infinity, 0, 0), _eye = new THREE.Vector3(), _lead = new THREE.Vector3(), _aim = new THREE.Vector3(), _aimed = new THREE.Vector3(); let _ring = 0;
  let way = createWay(), parked = null; // parked: the spot in another place that the visitor comes back from
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const here = t => t.state === 'ready' || t.state === 'loading', holds = t => t.holds ?? guessContents(t, texSizes, f => resolveUri(base, f), pictureSizes, small);
  /** Whether the visitor is in another place (away.js), or back and not yet set down on the campus: a spot there says nothing about the campus. Of the campus nothing goes then, and nothing starts to load but the ground asked for by name. */
  function away() {
    if (parked && app.focus(_focus).distanceTo(parked) >= ASK_M) { parked = null; _last.x = Infinity; }
    return campusHeld || resting || !!parked;
  }
  /** Metres round the visitor within which the tiles are to be in: a phone's own (near-math.js), or as far as this screen shows the full tiles with the lens of `fov` degrees. */
  const ring = (fov = Math.max(camera.fov, BASE_FOV)) => (near.byEye ? levels.reachAt(fov) + near.margin : near.ring);
  /** The place whose way says where the visitor goes: the eye on a computer, in orbit too, else what the view turns round. */
  const stand = () => (near.byEye && app.state.mode === 'orbit' ? camera.position : app.focus(_focus));
  /** Whether what the camera looks at says what is needed: through a long lens, and while the film shows its views. Else a turn on the spot changes nothing. */
  const looks = () => narrow || !!near.byEye && zoomOf(camera.fov) > 1;
  /** Where the visitor is and will be within the ring `r` (near-math.js pointsOf). */
  function points(r) {
    const { mode } = app.state, p = stand(), { byEye } = near; way.add(p.x, p.z, performance.now());
    const focus = app.focus(_focus), lead = way.lead(r), zoom = byEye ? zoomOf(camera.fov) : 1;
    // the opening view looks at the campus from afar, and most visits go on with a walk from the start: its squares are to be in
    if (begins && (mode !== 'orbit' || Math.hypot(focus.x - begins.x, focus.z - begins.z) > KEEP * r)) begins = null;
    const lens = looks() ? { zoom, only: narrow, sees: seesFrom(camera) } : null;
    return pointsOf({ mode, focus, eye: camera.position, lead, reach: levels.reach, byEye, lens, begin: begins, views: views.flatMap(viewPoints) });
  }
  /** A view of `foresee` as points: round its eye, and on a phone, whose ring is small, round what it looks at too. */
  const viewPoints = v => { const p = { ...v, only: !v.around, ring: ring(v.fov) }; return near.byEye ? [p] : [p, { ...p, x: v.aim[0], y: undefined, z: v.aim[2], eye: { x: v.x, y: v.y, z: v.z }, reach: levels.reach }]; };
  /** Whether a camera sees a box [x0, y0, z0, x1, y1, z1], as a function of the box. */
  function seesFrom(cam) {
    cam.updateMatrixWorld(); const f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    return b => f.intersectsBox(_viewBox.set(_lo.set(b[0], b[1], b[2]), _hi.set(b[3], b[4], b[5])));
  }
  /** The same for a camera that stands still: it is asked again and again about the same boxes. */
  const kept = (sees, known = new WeakMap()) => b => { let s = known.get(b); if (s === undefined) known.set(b, s = sees(b)); return s; };
  /** What is to be in memory now and what is to go (chooseTiles), or null when every tile stays. */
  function choose() {
    if (!near) return null;
    const r = ring(); return chooseTiles(tiles, points(r), { ring: r, cap: near.cap }, { has: here, asked: t => asked.has(t), parts: holds, bare: levels.bare });
  }
  /**
   * What the film or the tour is about to show: `list` of { position, target, fov, later, around }, in place of the last one. `later`: 1 for the next
   * shot, 2 for what comes after: once all that is needed now is in, and only where the cap has room. `around`: the whole ring round that place counts,
   * not the picture alone. `only`: nothing beside the picture on the screen and those views is needed. A phone does the same within its own ring and cap.
   * In another place all its squares come anyway: those that the views show come before the others.
   */
  function foresee(list = [], { only = false } = {}) {
    if (!near && !guest) return;
    const all = list.map(v => { const cam = new THREE.PerspectiveCamera(v.fov, camera.aspect, 0.5, camera.far); cam.position.set(...v.position); cam.lookAt(...v.target);
      return { x: v.position[0], y: v.position[1], z: v.position[2], aim: v.target, fov: v.fov, later: v.later ?? 0, around: !!v.around, sees: v.around ? () => true : kept(seesFrom(cam)) }; });
    if (guest) { townViews = all.filter(v => !v.around).sort((a, b) => a.later - b.later); guest.squares?.inTurn(townViews.flatMap(lackingIn)); return; }
    views = all; narrow = only; levels.pump(); ask(token, true);
  }
  /** The middle [x, z] of each square of the town that a view shows and that is still to come. */
  const lackingIn = ({ sees }) => (guest.squares?.left ?? []).filter(({ at, wide }) => !wide && !isLoaded(...at) && sees([at[0] - TOWN_HALF, app.bounds.min.y, at[1] - TOWN_HALF, at[0] + TOWN_HALF, app.bounds.max.y, at[1] + TOWN_HALF])).map(s => s.at);
  /** Whether all that the views of `foresee` need up to the rank `later` is in, or will not come: failed, or no place for it under the cap. */
  function foreseen(later = 0) {
    if (guest) return !townViews.some(v => v.later <= later && lackingIn(v).length);
    const now = views.filter(v => v.later <= later).flatMap(viewPoints).map(p => ({ ...p, later: 0 })); if (!near || !now.length) return true;
    const { want } = choose(), r = ring();
    return !(later ? levels.lacksNext : levels.lacks) && ![...want].some(t => t.state !== 'ready' && !(t.fails >= SETTLE_FAILS) && nearness(t, now, r).far <= r);
  }
  /** Whether a tile whose file is here is still to come into memory. */
  const stillNear = tile => !near || away() || !tile.center || choose().want.has(tile);
  function putBack(tile) { progress.loaded -= tile.got; tile.got = 0; tile.plain = null; tile.state = 'queued'; app.emit('progress', progress); }
  /** The same for one that is unpacked. Where all of them would come to more than the cap, those that are to go go first. */
  async function room(tile, my) {
    while (my === token && stillNear(tile)) {
      const out = near && !away() && bytesOf(tiles.filter(t => t.center && here(t)), holds) > near.cap && choose().drop.find(t => t.state === 'ready');
      if (!out) return true;
      evict(out); await sleep(DROP_MS);
    }
    return my !== token;
  }
  /** What is solid of a tile is no longer. */
  function unfile(tile) { for (const c of campusSolids ?? solids) if (c.tile === tile) c.file.remove(c); changes++; }
  function evict(tile) {
    group.remove(tile.root); if (tile.far) { horizon.remove(tile.far); if (tile.far !== tile.root) free(tile.far); tile.far = null; }
    free(tile.root); release(tile.root);
    unfile(tile);
    tile.root = null; tile.state = 'queued'; progress.tiles--; progress.loaded -= tile.bytes;
    if (tile.square || tile.levels) updateLevels(); // a level stands in, or the floor
    trimFloor();
    app.emit('tile:gone', { tile });
  }
  /** How many tiles may be on their way at once: `jobs` (near-math.js), but no more than PARALLEL while a view from above still waits for the town, which would share the line with them. */
  const berths = () => (near && (app.state.mode !== 'orbit' || townIn()) ? near.jobs : PARALLEL);
  /** Keep that many on their way while something is asked for. */
  function pump(my) {
    const mine = crew;
    while (my === token && (!campusHeld || farWanted) && mine.size < berths()) {
      const t = nextTile(); if (!t) return;
      const job = loadTile(t, my).then(() => {
        mine.delete(job); pump(my); if (!mine.size) retryLater(my); // a tile that came due meanwhile
        if (flowing || paused) thin(my); // the visitor may have gone on while it came, and stand still now: then nothing asks again
      });
      mine.add(job);
    }
  }
  /** Resolves when all that is asked for is in. */
  async function pumped(my) {
    for (; my === token; await (crew.size ? Promise.race(crew) : sleep(100))) { pump(my); if (!crew.size && !away()) return; }
  }
  /** What is to go goes one at a time, a frame apart: all at once is a long frame. */
  function thin(my) {
    const step = () => {
      thinning = 0; if (my !== token || !near || away()) return;
      const t = choose().drop.find(t => t.state === 'ready'); if (!t) return;
      evict(t); app.emit('progress', progress); app.invalidate(true); thinning = setTimeout(step, DROP_MS);
    };
    thinning ||= setTimeout(step);
  }
  /**
   * Ask again for what is near once the visitor, the eye or the place ahead of them has moved ASK_M, once a long lens has turned by a quarter
   * of its picture, and on another size of the screen, also while something loads.
   */
  function ask(my, now = false) {
    if (my !== token || !near || !(flowing || paused) || away()) return;
    const r = ring(), at = stand(); way.add(at.x, at.z, performance.now()); const { x, z } = way.lead(r), p = app.focus(_focus);
    if (looks()) camera.getWorldDirection(_aim).divideScalar(Math.tan(camera.fov * Math.PI / 360)); else _aim.set(0, 0, 0);
    if (!now && _aim.distanceTo(_aimed) < 0.5 && p.distanceTo(_last) < ASK_M && camera.position.distanceTo(_eye) < ASK_M && Math.hypot(x - _lead.x, z - _lead.z) < ASK_M && Math.abs(r - _ring) < ASK_M) return;
    _last.copy(p); _eye.copy(camera.position); _lead.set(x, 0, z); _ring = r; _aimed.copy(_aim);
    pump(my); levels.pump(); thin(my); // the levels too: a full tile goes only once one stands for it
  }
  const letGo = () => asked.letGo(performance.now(), near.cap, { isIn: t => t.state === 'ready', gaveUp: t => t.fails >= SETTLE_FAILS, bytes: list => bytesOf(list, holds) });
  app.on('camera', () => ask(token)); app.on('level', () => { trimFloor(); thin(token); }); // full tiles that stayed until a level could stand for them may go
  app.on('quality', () => { updateLevels(); ask(token, true); }); // another resolution, other levels

  function nextTile() {
    const named = asked.find(t => t.state === 'queued'); if (named || hurried) return named ?? null; // it stays asked for through failures and retries (letGo)
    if (farWanted && !paused) return tiles.find(t => t.state === 'queued' && horizon.in(t.file)) ?? null;
    if (paused || away()) return null; // data saver: only tiles someone asked for by name load
    const { want, rank } = choose() ?? {}, pending = tiles.filter(t => t.state === 'queued' && (!want || !t.center || want.has(t)));
    if (!pending.length) return null;
    app.focus(_focus); camera.getWorldDirection(_dir); _dir.y = 0;
    const side = _dir.lengthSq() > 1e-6 ? _dir.normalize() : null, dir = side && { x: side.x, z: side.z };
    const order = near ? loadOrder(pending, rank, way.lead(ring()), dir, app.state.mode === 'walk' ? _focus : null) : orderTiles(pending, _focus, dir);
    // from above, what the view still misses comes first: the tiles round the campus with no square of their own (the
    // town, the far houses: 9 MB; the skirt, the ground, came in the first batch) and the squares in view, with nothing
    // standing in for them. For a walker the town comes last
    if (app.state.mode === 'orbit') {
      const seen = new Set(inView()), missing = order.find(t => t.center ? seen.has(t) && !shown(t) : !t.stand);
      if (missing) return missing;
    }
    // a square's shrub leaves (`late`, tools/web-export/leaves.mjs) wait for the rest of their square, so a walker
    // stands in it before its hedges fill in, and the leaves of a near square still come before a farther square
    const next = order.find(t => t.center && (!t.late || squareIn(t))); if (next || viewing) return next; // the town waits for its light stand-in
    return order.find(t => t.center) ?? order[0];
  }

  /**
   * Load the campus. Resolves when every tile is in (or failed). `limit` keeps only the N nearest centred tiles (testing).
   * `stream: false` stops after the first batch until `world.resume()` is called (data-saver connections).
   * Only the tiles near the visitor are kept in memory (near-math.js: the ring and the cap that go with the profile and with
   * navigator.deviceMemory); `loadAll` ends that, and `whole` begins without it. `profile` 'lite' (phones) also loads the light
   * version of each tile that has one (the manifest's `lite`: the 4 km skirt, tools/web-export/skirt_lite.mjs); `loadAll` moves it to 'full'.
   */
  async function load({ limit = Infinity, stream = true, focus = null, begin = null, profile: start = 'full', whole = false, place = null } = {}) {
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
    tiles = list; profile = start; small = lite; hide = new Set(man.hide || []);
    const packed = small && readsBlocks(renderer) ? man.etc ?? {} : {}; texSizes = { ...man.tex }; const files = new Map(); // the ground paint as blocks, in files of their own
    for (const [f, [file, bytes]] of Object.entries(packed)) { files.set(resolveUri(base, f), resolveUri(base, file)); texSizes[f] = bytes; }
    pictures.packs(files);
    app.bounds.makeEmpty();
    if (b) app.bounds.set(new THREE.Vector3(b.minX, Infinity, b.minZ), new THREE.Vector3(b.maxX, -Infinity, b.maxZ));
    Object.assign(progress, { loaded: 0, total: tiles.reduce((s, t) => s + t.bytes, 0) + sharedBytes(tiles, texSizes), tiles: 0, count: tiles.length });
    levels.start(tiles, limit < Infinity ? null : man.levels);
    // without levels nothing would stand where a tile is not in: a computer takes the whole campus then
    near = lite || (!whole && levels.squares.length) ? nearFor(navigator.deviceMemory, !lite) : null; begins = near && begin && { ...begin, ring: near.begin };

    // the squares round where the visitor begins (the walk's start, unless a shared view names a place) come first
    // (a shared view can look down on that square, so nothing is left out for one)
    let first = firstBatch(tiles, begin ?? at, FIRST_TILES, { stay: !stream || !begin });
    // but the opening view from above draws none of the walk's squares in full: there the ground opens the scene, the levels
    // in view come next, and then those squares, or ahead of the levels for a visitor who asks to walk (startIn)
    let start0 = begin && stream && levels.squares.length ? first.filter(t => t.center) : [], walk = start0; const ground = first.filter(t => !start0.includes(t));
    // whoever walks in sees what stands before them: the rest of those squares comes over the line beside the last steps, and into the scene once the cover is off
    const half = Math.atan(Math.tan((begin?.lens ?? 60) * Math.PI / 360) * camera.aspect) + 0.17, split = from => { walk = start0.filter(t => inFront(t, from, half)); beside = new Set(start0.filter(t => !walk.includes(t))); };
    split(begin ?? at);
    // the heights of the start, which the floor, the frustum of a view and the flight limit go by, are known before its tiles are in
    const rise = () => { for (const { box } of new Set(start0.flatMap(t => t.square?.cells ?? []))) { app.bounds.min.y = Math.min(app.bounds.min.y, box[1]); app.bounds.max.y = Math.max(app.bounds.max.y, box[4]); } }; rise();
    const weigh = list => list.reduce((s, t) => s + t.bytes, 0) + sharedBytes(list, texSizes); progress.first = weigh(ground);
    const bring = async (list, fetched = () => {}) => { // fetched: once the files of all of them are here
      const wait = new Set(list); landings.add(t => { if (wait.delete(t) && !wait.size) fetched(); });
      for (const t of list) asked.add(t, performance.now()); // the view waits for them, wherever it looks
      await Promise.all(list.map(t => loadTile(t, my)));
      if (my === token) for (const t of list) asked.delete(t);
    };
    let walked = null; bringStart = () => (walked ??= (progress.first = weigh([...ground, ...walk]), bring(walk, () => { for (const t of beside) if (t.state === 'queued') t.came ??= fetchBytes(base + t.file, { signal: abort.signal }).catch(() => { t.came = null; return null; }); })).then(() => { if (my === token) bringStart = null; }));
    // who found a place on the start card begins there and not at the walk's start: the squares round it, all of them, for nobody knows yet which way the walker will look
    aimAt = goal => { if (walked || !start0.length) return; first = [...ground, ...firstBatch(tiles, goal, FIRST_TILES, { stay: true }).filter(t => t.center)]; start0 = first.filter(t => t.center); split({ x: goal.x, z: goal.z }); rise(); if (begins) begins = { ...begins, x: goal.x, z: goal.z, face: undefined }; };
    app.emit('scene:start', { manifest: man, focus: at, base }); warmFloor();
    // The start card leaves the choice open (`place`): what both places need loads meanwhile, and nothing of this one. A visit that begins in
    // the town gets the campus with the way back
    const elsewhere = await place === 'bloomfield'; if (my !== token) return;
    wake = () => { wake = null; app.emit('campus:start', { base }); if (elsewhere && lite && man.town) loadTown(man.town, my); };
    if (elsewhere) { resting = true; bringStart = null; opening = ground; } else { wake(); await bring(ground); }
    const fails = list => list.length > 0 && !list.some(t => t.state === 'ready'); // the retry timer may have queued them again
    if (my === token && !elsewhere && fails(ground)) await bringStart?.();
    if (my !== token) return;
    if (!elsewhere && fails(ground) && fails(first)) throw first[0].error;
    home(at);
    floorWanted = true; addFloor();
    app.emit('scene:ready');
    let rest = [];
    if (stream && !elsewhere) {
      // the levels of the squares in view first, so the land under the missing ones is soon covered. Data saver: only the first batch
      viewing = true; if (hurried) { await bringStart?.(); await uncovered(); } if (my === token) runOff();
      // What no level stands in for holds this view too: the town round the campus (townIn), and tiles in view that have none. It comes beside them, for it is
      // dressed on the page's thread, which has time while the line brings the levels; not for a visitor who asked to walk meanwhile
      const bare = () => { const seen = new Set(inView()); return tiles.filter(t => t.state === 'queued' && (t.center ? !t.square && seen.has(t) && stillNear(t) : !t.stand)).map(t => loadTile(t, my)); };
      const town = async () => { if (lite && man.town) await loadTown(man.town, my); if (my === token && app.covered && app.state.mode === 'orbit' && !hurried && !away()) rest = bare(); };
      if (my === token) await Promise.all([town(), levels.viewed(() => my === token)]);
    }
    if (my !== token) return;
    viewing = false; bringStart = null; // from here the stream takes the walk's squares: they count as near while the opening view stands

    if (near) watch = setInterval(() => ask(my, letGo()), LOOK_MS); // for a view that no frame draws, and for one that has come to rest
    if (!stream && tiles.some(t => t.state === 'queued')) {
      paused = true; app.emit('progress', progress);
      await new Promise(r => { resume = r; });
      if (my !== token) return;
      paused = false; app.emit('progress', progress);
    }
    flowing = true; levels.pump(); // the rest of the levels come beside the full tiles
    await Promise.all([pumped(my), ...rest]);
    if (my !== token) return;
    complete = true; app.emit('scene:complete'); land.pump();
  }
  /** Whoever stands at the start can run off at once: what lies ahead of them comes beside the levels of the view. */
  function runOff() { if (viewing && !bringStart) { flowing = true; pump(token); } }
  /** When the loading cover is off the view, or a walk is given up for a view that needs more. Until then the last steps to the walk have the processor alone: levels and farther tiles wait. */
  const uncovered = () => new Promise(done => { if (!app.covered) { done(); return; } const offs = [app.on('cover', on => { if (!on) end(); }), app.on('mode', ({ mode }) => { if (mode !== 'walk') end(); })], end = () => { for (const off of offs) off(); done(); }; });
  /** For a visitor who asks to walk before the opening view stands: the squares round the walk's start, or round the place `goal` that they found, come now, ahead of the levels of that view. Resolves when they are in or have failed; later, at once. */
  async function startIn(goal = null) {
    if (!bringStart) return;
    if (goal) aimAt?.(goal);
    const my = token; hurried = true; await bringStart();
    uncovered().then(() => { if (my === token) { hurried = false; levels.pump(); runOff(); } });
  }
  /** A tile's light version: its own entry with the light file, the full entry kept for `loadAll`. */
  const lightOf = t => ({ ...t, file: t.lite, bytes: t.lite_bytes, tex: undefined, cells: undefined, levels: undefined, full: t });
  /**
   * Drop the ring and the cap and load every tile, for good. On lite it is also the one profile change, lite to full: the full
   * version of each light tile comes (each light version stays until its full version is in). Sends `profile`, then
   * `scene:complete` when all of them are in: again if it came already.
   */
  async function loadAll() {
    if (!near) return;
    profile = 'full'; near = parked = null; views = []; narrow = false; clearInterval(watch);
    app.emit('profile', { profile }); levels.pump();
    for (const t of tiles.filter(t => t.full)) {
      const full = { ...t.full, state: 'queued', root: null, got: 0, replaces: t };
      tiles.push(full); progress.total += full.bytes + sharedBytes([full], texSizes); progress.count++;
    }
    app.emit('progress', progress);
    // still streaming the first round (or paused): that run takes the new tiles and sends scene:complete
    if (!complete) return;
    const my = token;
    await pumped(my);
    if (my !== token) return;
    app.emit('scene:complete');
  }
  /** A full version is in: drop the light version it replaces. */
  function replaced(tile) {
    const old = tile.replaces; tile.replaces = null;
    if (!old) return;
    tiles = tiles.filter(t => t !== old); progress.count--; progress.total -= old.bytes; asked.delete(old);
    if (old.stand) dropStand(old);
    if (old.root) evict(old);
    else if (old.state === 'loading') old.state = 'dropped'; // loadTile frees it when it lands
    else if (old.state === 'error') progress.loaded -= old.bytes; // a failed tile counted as loaded
  }

  // The proxy stand-ins are not in the scene graph: drop their BVHs with the scene.
  function home(at) { app.home ??= { x: at.x, z: at.z }; }

  // ---- collision ----
  /** Bring the collision boxes of the meshes under `obj` to where they are now (doors.js, after a leaf moved). */
  function refit(obj) {
    obj.updateMatrixWorld(true);
    obj.traverse(o => { for (const c of solidOf.get(o) ?? []) { c.box.copy(c.mesh.geometry.boundingBox).applyMatrix4(o.matrixWorld); c.file.move(c); } });
  }
  function ensureBVH(c) {
    const g = c.mesh.geometry;
    if (!g.boundsTree) g.boundsTree = withFullRange(g, () => new MeshBVH(g, { strategy: CENTER, maxLeafTris: 12, indirect: true }));
    return g.boundsTree;
  }
  const ray = new THREE.Raycaster(); ray.firstHitOnly = true;
  const _p = new THREE.Vector3(), _hits = [], _n = new THREE.Vector3(), _near = [];

  /**
   * First solid surface along a ray, in world space.
   * `builtOnly` skips meshes whose BVH is not built yet (never stalls; may miss).
   * `bigOnly` keeps to wide surfaces (ground, paving, roofs) and ignores small objects.
   * `glass`: a pane stops the ray too (else it goes through).
   */
  function raycast(origin, dir, far = Infinity, { builtOnly = false, bigOnly = false, glass = false } = {}) {
    ray.set(origin, dir); ray.near = 0;
    /** Whether the ray enters the box of `c` within `far`; `c.enter`: how far on. */
    const enters = c => {
      if (c.glass && !glass || (builtOnly && !built(c)) || (bigOnly && !c.big) || c.of.userData.doorOpen) return false;
      c.enter = 0;
      if (!c.box.containsPoint(origin)) {
        if (!ray.ray.intersectBox(c.box, _p)) return false;
        c.enter = origin.distanceTo(_p);
      }
      return c.enter <= far;
    };
    const order = (a, b) => a.enter - b.enter || a.n - b.n;
    _near.length = 0;
    let line = solids.onRay(origin, dir, far, _near).filter(enters).sort(order), best = null, of = null;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (best && c.enter > best.distance) break;
      const parts = apart(c);
      if (parts[0] !== c) { line = [...line.slice(i + 1), ...parts.filter(enters)].sort(order); i = -1; continue; }
      ensureBVH(c); if (c.mesh !== c.of) c.mesh.material = [].concat(c.of.material)[0]; // the side that a ray meets; a part has no groups for a list of materials
      ray.far = best ? best.distance : far; _hits.length = 0;
      c.mesh.raycast(ray, _hits); // straight to the mesh: a full tile that is not shown still collides
      const h = _hits[0];
      if (h && (!best || h.distance < best.distance)) { best = h; of = c.of; }
    }
    if (!best) return null;
    const normal = best.face ? _n.copy(best.face.normal).transformDirection(of.matrixWorld).clone() : new THREE.Vector3(0, 1, 0);
    if (normal.dot(dir) > 0) normal.negate(); // double-sided surfaces: face the ray
    return { point: best.point, normal, distance: best.distance, object: of };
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
    const out = surfacesDown(top => castDown(x, z, top, opts), skyTop()), low = out.length ? guest?.level?.(x, z) ?? Infinity : Infinity;
    if (low < out.at(-1)) out.push(low); // a town has no ground under its buildings
    return out;
  }
  /** The first surface from the sky down at (x, z): { y, ny, name (the object), mat (its material), cat } or null. */
  function topAt(x, z, opts) { return castDown(x, z, skyTop(), opts); }
  const skyTop = () => (isFinite(app.bounds.max.y) ? app.bounds.max.y + 50 : 1000);
  // glass is a wall, inside a building with rooms too: its doors open (doors.js, or stand open in the plan). Only while no rooms
  // are known (?interiors=0, a failed rooms.json, or before it arrives) nobody can tell a shell from a building one goes into
  const throughGlass = () => !guest && !app.rooms?.volumes?.length;
  const told = h => { if (!h) return null; const m = [].concat(h.object.material)[0]; return { y: h.point.y, ny: h.normal.y, name: h.object.name, mat: m?.name ?? '', cat: m?.userData.cat ?? '' }; };
  const castDown = (x, z, top, opts) => told(raycast(_o.set(x, top, z), DOWN, top + 500, opts)); // down to 500 m below sea level
  /**
   * The same height as groundAt where the full tiles are not in: on the last level of the square, within 1 m. For what stands or looks there from afar (a label,
   * the readout, the end of a flight), not for feet. null where the tiles are in, or before that level is.
   */
  function roughGroundAt(x, z) {
    if (guest) return isReady(x, z) ? null : guest.level?.(x, z) ?? null; // the net of the town's land
    return scanDown(top => { const c = new THREE.Raycaster(_o.set(x, top, z), DOWN); c.layers.enableAll(); return told(onLevel(c, top + 500)); }, skyTop());
  }

  const PICK_M = 8000; // how far a pick sees
  function rayAt(clientX, clientY) {
    const r = app.canvas.getBoundingClientRect(), caster = new THREE.Raycaster(); caster.firstHitOnly = true; caster.layers.enableAll(); // the parts of a page are met too (parts.js)
    caster.setFromCamera(new THREE.Vector2(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1), camera); return caster;
  }
  /** What the ray meets first: of the full tiles, or, `rough`, of the last level where those are not in (levels.js meet). */
  function firstOn(caster) {
    const hit = raycast(caster.ray.origin, caster.ray.direction, PICK_M); return (guest ? null : onLevel(caster, hit?.distance ?? PICK_M)) ?? hit;
  }
  /** What the ray meets of the last level, within `far`, where the full tiles are not in: as raycast gives it. */
  function onLevel(caster, far) {
    const low = levels.meet(caster, far); if (!low) return null;
    const normal = low.face.normal.clone().transformDirection(low.object.matrixWorld); if (normal.dot(caster.ray.direction) > 0) normal.negate();
    return { point: low.point, normal, distance: low.distance, object: low.object, rough: true };
  }
  /** The middle of the nearest square of a town that `ray` enters within `far` metres and whose points are out, or null. */
  function gapOn(ray, far) {
    let best = null; for (const box of gaps.values()) { const d = box.containsPoint(ray.origin) ? 0 : ray.intersectBox(box, _p)?.distanceTo(ray.origin) ?? Infinity; if (d < far) { far = d; best = box; } }
    return best?.getCenter(new THREE.Vector3()) ?? null;
  }
  /** The squares of a town that `ray` enters before `far()` and whose points are out come back, one after the other, `again()` after each: false when one does not, null when the visitor leaves the town. */
  async function closeGaps(ray, far, again) { for (let gap, more = false; (gap = gapOn(ray, far())); more = true) { const ok = await bringRound(gap.x, gap.z, 0, more); if (!ok) return ok; again(); } return true; }
  const pick = (clientX, clientY) => firstOn(rayAt(clientX, clientY));
  /** The same, after what the ray could miss in a town is back in the page; false when that does not come. */
  async function pickSure(clientX, clientY) {
    const caster = rayAt(clientX, clientY); let hit = firstOn(caster); const ok = await closeGaps(caster.ray, () => hit?.distance ?? PICK_M, () => { hit = firstOn(caster); }); return ok ? hit : ok;
  }

  // ---- capsule against walls (walk mode) ----
  const _seg = new THREE.Line3(), _box = new THREE.Box3(), _lbox = new THREE.Box3(), _inv = new THREE.Matrix4();
  const _frustum = new THREE.Frustum(), _viewProj = new THREE.Matrix4(), _viewBox = new THREE.Box3(), _lo = new THREE.Vector3(), _hi = new THREE.Vector3();
  const _tp = new THREE.Vector3(), _cp = new THREE.Vector3(), _tn = new THREE.Vector3();
  /**
   * Push a vertical capsule (world space, `a` bottom sphere centre, `b` top) out of steep surfaces.
   * Adds the horizontal correction to `out` and returns true if it touched a wall. Floors are left to the ground ray.
   * `through(mesh)`: what the capsule passes as if it were not there.
   */
  function pushOut(a, b, radius, out, through = null) {
    _box.makeEmpty().expandByPoint(a).expandByPoint(b).expandByScalar(radius);
    let touched = false; _near.length = 0;
    // an open door lets the walker through (doors.js)
    const near = c => c.box.intersectsBox(_box) && !c.of.userData.doorOpen && !through?.(c.of);
    for (const c of solids.inRect(_box.min.x, _box.min.z, _box.max.x, _box.max.z, _near).filter(near).flatMap(c => partsOf(c, near))) {
      const bvh = ensureBVH(c), mw = c.of.matrixWorld;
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
          if (c.glass && throughGlass()) return;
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
    return solids.inRect(p.x, p.z, p.x, p.z).some(c => {
      const b = c.box;
      return !built(c) && !c.of.userData.doorOpen && p.x >= b.min.x && p.x <= b.max.x && p.z >= b.min.z && p.z <= b.max.z && b.max.y > p.y + 0.005;
    });
  }
  /** Build the BVHs within `radius` metres of a point, a few ms at a time so the page stays alive. */
  async function warm(x, z, radius = 60) {
    const my = token, inside = ({ box: b }) => b.min.x <= x + radius && b.max.x >= x - radius && b.min.z <= z + radius && b.max.z >= z - radius;
    let t = performance.now();
    for (let again = true; again;) {
      again = false;
      for (const whole of solids.inRect(x - radius, z - radius, x + radius, z + radius)) {
        if (built(whole) || !inside(whole)) continue;
        if (!solids.has(whole)) { again = true; continue; } // gone, or a ray has taken it apart meanwhile
        for (const c of partsOf(whole, inside)) {
          if (built(c) || !solids.has(c)) continue;
          ensureBVH(c);
          if (performance.now() - t < SLICE_MS) continue;
          await new Promise(r => setTimeout(r)); if (my !== token) return;
          t = performance.now();
        }
      }
    }
  }
  /**
   * Solids still to build, the last one first due. `far(c)`: how far off, in metres; those past `reach` are left out.
   * next(ms) builds while that time lasts, at least one, and is false once nothing is left.
   */
  function queue(list, far, reach) {
    const add = more => { for (const c of more) if (!built(c) && (c.off = far(c)) <= reach) todo.push(c); todo.sort((a, b) => b.off - a.off); }, todo = []; add(list);
    return ms => {
      const t = performance.now();
      for (let did = 0; todo.length;) {
        if (did && performance.now() - t + todo.at(-1).tris * msPerTri > ms) return true;
        const c = todo.pop(); if (built(c) || !solids.has(c)) continue;
        did++; const parts = apart(c); if (parts[0] !== c) { add(parts); continue; }
        const s = performance.now(); ensureBVH(c); msPerTri += ((performance.now() - s) / Math.max(c.tris, 200) - msPerTri) * 0.1;
      }
      return false;
    };
  }
  let msPerTri = 1e-3; // what a triangle costs on this device, learned as it goes

  // Ahead of a walker: the solids round the feet that come next on the way, a few ms in each frame, so that no step waits for one.
  const _was = new THREE.Vector3(), _way = new THREE.Vector2(), _from = new THREE.Vector4(); let ahead = null, aheadOfChange = -1;
  function buildAhead() {
    const p = camera.position, dx = p.x - _was.x, dz = p.z - _was.z, far = Math.hypot(dx, dz); _was.copy(p);
    if (app.state.mode !== 'walk' || far > 5) { ahead = null; _way.set(0, 0); return; } // a jump: player.js warms the ground there
    _way.x += (dx - _way.x) * 0.2; _way.y += (dz - _way.y) * 0.2;
    if (far < 1e-3) return; // a turn on the spot
    const v = _way.length(), turned = _way.x * _from.z + _way.y * _from.w < 0.9 * v;
    if (!ahead || aheadOfChange !== changes || turned || Math.hypot(p.x - _from.x, p.z - _from.y) > 4) {
      _from.set(p.x, p.z, _way.x / v, _way.y / v); aheadOfChange = changes;
      const near = solids.inRect(p.x - AHEAD, p.z - AHEAD, p.x + AHEAD, p.z + AHEAD).filter(c => c.box.min.y < p.y + 3 && c.box.max.y > p.y - 10);
      ahead = queue(near, c => aheadOf(c.box, p, _way.x, _way.y), AHEAD);
    }
    ahead(AHEAD_MS);
  }
  // Build the BVHs within WARM_RADIUS of the view, nearest first, while the view is still, so picks rarely stall.
  // The rest of the campus stays unbuilt until someone looks there: BVHs for everything would cost hundreds of MB.
  let warming = false;
  app.on('camera', () => { buildAhead(); warmIdle(); });
  function warmIdle() {
    if (campusHeld || warming) return; warming = true;
    const my = token; let left = null, change = -1;
    const tick = deadline => {
      if (my !== token) { warming = false; return; }
      if (!app.isIdle()) { left = null; setTimeout(() => idle(tick), 400); return; }
      if (!left || change !== changes) { // small ones a little before big ones
        app.focus(_focus); change = changes; const { x, z } = _focus;
        left = queue(solids.inRect(x - WARM_RADIUS, z - WARM_RADIUS, x + WARM_RADIUS, z + WARM_RADIUS), c => c.box.distanceToPoint(_focus) + c.tris * 1e-4, WARM_RADIUS);
      }
      const ms = deadline.timeRemaining() - 2; if (ms > 2 && !left(ms)) { warming = false; return; }
      idle(tick);
    };
    idle(tick);
  }

  // a square can hold more than one tile (the two source models overlap in places)
  /** Whether every tile over (x, z) is ready, or has failed SETTLE_FAILS times in a row: a waiter goes ahead over a hole then, and the retries go on. */
  /** Whether every tile over (x, z) is in, not only settled after failing. */
  const isReady = (x, z) => guest ? guest.squares?.isReady(x, z) ?? true : tilesAt(x, z).every(t => t.state === 'ready');
  const isLoaded = (x, z) => guest ? guest.squares?.isLoaded(x, z) ?? true : tilesAt(x, z).every(t => t.state === 'ready' || t.fails >= SETTLE_FAILS || app.covered && beside.has(t));
  /** Ask by name for all that a walker meets within `r` metres of (x, z), in a town: a promise of true when its walls and ground are in the page, of false when they cannot come, of null when the visitor leaves the town (town-squares.js bring). On the campus a walk waits for its tile (isLoaded). */
  const bringRound = async (x, z, r = 0, more = false, repeat = false) => guest?.squares?.bring(x, z, r, { offline: () => globalThis.navigator?.onLine === false, more, repeat }) ?? true;
  function prioritize(x, z) {
    if (guest) { guest.squares?.prioritize(x, z); return; }
    // not only queued: a tile that failed or is loading stays asked for, so its retries come first (also while paused), and one
    // that is in stays in
    let out = false; for (const t of tilesAt(x, z)) { asked.add(t, performance.now()); out ||= t.state !== 'ready'; }
    if (out && (paused || flowing || hurried && !bringStart)) pump(token); // hurried: the spot before a building can lie in the next square
  }

  // ---- the campus leaves the graphics chip while another place is shown, on a phone, and is back before the way home ends ----
  const under = o => { for (let p = o; p; p = p.parent) if (p === group) return true; return false; };
  let stowing = 0; const shapes = new Set(); // stowing: a new number ends what still goes or comes; shapes: a mesh for each shape that has gone
  /** In steps, as all that goes to the chip (upload.js): the pictures that only the campus wears, and the shapes whose numbers the page has. What only a download would bring back stays there, and so do the sheets of the ground paint and the maps of the land (look.js): some go up in one piece of 20 MB and more, which holds the film of the way home. */
  function stow() {
    if (!small || !campusHeld) return;
    const my = ++stowing, wanted = () => my === stowing, worn = new Set(), used = new Set(), work = parts.stow(group.children);
    for (const o of scene.children) if (o !== group) { for (const t of texturesOf(o)) worn.add(t); o.traverse(p => { if (p.geometry) used.add(p.geometry); }); }
    group.traverse(o => {
      const g = o.geometry; if (!o.isMesh || o.userData.part || used.has(g) || !staysHere(g)) return; used.add(g);
      work.push({ bytes: STEP / 16, run() { g.dispose(); upload.gone(o); shapes.add(o); } });
    });
    const off = pictures.gather([...texturesOf(group)].filter(t => !worn.has(t)), wanted).then(list => upload.pass(list.map(t => ({ bytes: STEP / 4, run: () => pictures.stow(t) })), wanted));
    return Promise.all([upload.pass(work, wanted), off]);
  }
  /** All of it goes to the chip again, in pieces: `inTurn(job)` does one when its turn comes. The promise is kept when it is there, or when the campus is stowed anew. */
  async function unstow(inTurn) {
    const my = ++stowing, wanted = () => my === stowing, pages = parts.unstow(), put = things => inTurn(() => upload.put(things)), bring = async () => {
      for (const page of pages) { if (!wanted()) return; await put([page]); }
      for (let some; wanted() && (some = [...shapes].slice(0, TURN)).length;) { for (const o of some) shapes.delete(o); await put(some.filter(under)); }
    };
    await Promise.all([pictures.unstow(t => put([t]), wanted), bring()]);
  }

  /** Fetch and unpack the tiles over (x, z) while another place is shown, so that they stand at once after the way back. Fails when one does not come. */
  async function early(x, z) {
    const my = token; wake?.();
    const bring = async t => {
      while (my === token && t.state === 'loading') await sleep(100); // on its way since before
      if (t.state !== 'ready') await (t.early ??= fetchBytes(base + t.file, { signal: abort.signal }).then(buf => unpack(buf, t.file, nameOf(t.file), my)).catch(e => { t.early = null; throw e; }));
      if (t.state === 'error') { t.state = 'queued'; t.fails = 0; progress.loaded -= t.bytes; } // it is here now: who lands there waits until it stands
    };
    await Promise.all([...tilesAt(x, z).map(bring), ...opening.map(t => bring(t).catch(() => {}))]); // nobody stands on the ground round the campus: it can come later
  }

  /** The centred tiles in the camera frustum, interiors left out, with how rough their squares look now. */
  function inView() {
    levels.look(); onlyNear = near && !levels.squares.length ? choose().want : null;
    const cam = camera, b = app.bounds;
    cam.updateMatrixWorld(); // a pose set since the last draw (the first view, at scene:ready) counts
    _frustum.setFromProjectionMatrix(_viewProj.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    const y0 = isFinite(b.min.y) ? b.min.y : -1000, y1 = isFinite(b.max.y) ? b.max.y : 1000;
    return tilesInView(tiles, (x0, z0, x1, z1) => _frustum.intersectsBox(_viewBox.set(_lo.set(x0, y0, z0), _hi.set(x1, y1, z1))));
  }

  return {
    load, loadAll, startIn,
    /** Bytes of the full versions that lite leaves out: `loadAll` brings them. */
    get fuller() { return tiles.reduce((s, t) => s + (t.full?.bytes ?? 0), 0); },
    foresee, foreseen, dispose, raycast, groundAt, groundsAt, roughGroundAt, topAt, pick, pickSure, pushOut, warm, unbuiltOver,
    /**
     * The `ring` (m) and the `cap` (bytes), what the tiles in memory hold (`held`, bytes), the files that are asked for and not
     * in (`waiting`), and those within the ring that the cap leaves out (`cut`). null when every tile stays.
     */
    get near() {
      const c = choose(), files = l => [...l].map(t => t.file);
      return c && { ...near, ring: ring(), held: bytesOf(tiles.filter(t => t.center && t.state === 'ready'), holds), waiting: files([...c.want].filter(t => t.state !== 'ready')), cut: files(c.cut) };
    },
    get profile() { return profile; }, /** Whether every tile is asked for, or in. */ get whole() { return !near; }, get townIn() { return townIn(); },
    updateLevels, refit, get squares() { return levels.squares; }, get levels() { return allLevels(); }, get pictures() { return pictures.stats; },
    get tiles() { return tiles; },
    get group() { return group; }, get horizon() { return horizon.group; },
    get progress() { return progress; },
    get paused() { return paused; },
    resume() { resume?.(); resume = null; },
    isLoaded, isReady, prioritize, bringRound,
    /**
     * The tiles the camera sees now and how far they are: { ready, loaded, total } (bytes). A tile counts as in when its
     * square stands (schedule.js shownInView: the lite profile keeps only the tiles near the visitor), when it is ready, or
     * when it has settled after its retries, as in isLoaded.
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
      return { paused, pumping: crew.size > 0, urgent: asked.filter(t => t.state !== 'ready').length, tiles: waitingTiles(inView(), shown, t => asked.has(t)) };
    },
    tileAt: (x, z) => guest ? true : tileAt(tiles, x, z),
    early, stow, unstow,
    /** For a camera at `position` that looks at `target`: a function that says whether something stands in all it sees, and asks for what is missing, also while the campus rests. */
    groundFor({ position, target, fov }) {
      const cam = new THREE.PerspectiveCamera(fov, camera.aspect, 0.5, camera.far); cam.position.set(...position); cam.lookAt(...target); const sees = seesFrom(cam);
      return () => campusHeld || levels.ground(sees);
    },
    /** While another place loads nothing of the campus is asked for, but for tiles that someone waits for by name. Levels on their way stop, and come again later. */
    rest(on) { if (resting === on) return; resting = on; if (on) { light.abort(); light = new AbortController(); } if (on || campusHeld) return; wake?.(); for (const t of opening.splice(0)) asked.add(t, performance.now()); if (near) { _last.x = Infinity; ask(token, true); } else if (flowing || paused) pump(token); levels.pump(); land.pump(); },
    /** Hide the campus and stop streaming while another place (away.js) is shown. */
    holdCampus(on) {
      campusHeld = !!on;
      group.visible = !campusHeld;
      showFloor();
      if (campusHeld) return;
      for (const t of opening.splice(0)) asked.add(t, performance.now());
      if (near) parked = app.focus(new THREE.Vector3()); // the first step on the campus asks (away)
      else if (flowing) pump(token);
      retryLater(token); updateLevels();
    },
    /** Collision, picks and ground height use the guest's roots only (addGuest), until clearGuest. `level(x, z)`: the height of its land, also where a building stands; `squares`: answers isReady, isLoaded and prioritize there (town-squares.js). */
    useGuest({ level = null, squares = null, land = null } = {}) { campusSolids ??= solids; solids = createSolids(); guest = { level, squares }; horizon.leaveOut(land); closeLand(); },
    addGuest(root) { collect(root); gaps.delete(root); },
    /** The guest's `root` stays in the scene, and its points leave the page (loan.js): no ray meets it until addGuest. */
    lendGuest(root) { const box = new THREE.Box3(); root.traverse(o => { if (!o.isMesh) return; for (const c of solidOf.get(o) ?? []) { box.union(c.box); c.file.remove(c); } solidOf.delete(o); o.geometry.boundsTree = null; }); gaps.set(root, box); lean.add(root); changes++; },
    /** `root` of the guest goes for good. */
    dropGuest(root) { this.lendGuest(root); gaps.delete(root); },
    /** The guest's own land is in: what is missing of the far country comes, and nothing else of the campus. */
    bringHorizon() { if (farWanted || !guest) return; farWanted = true; pump(token); },
    /** The shapes and pictures of a guest's `root` go to the graphics chip in steps, before it joins the scene. */
    sendGuest: (root, wanted) => upload.send(root, texturesOf(root), wanted), turn: () => upload.turn(), /** One piece of work on what arrives, in the line of the tiles' own. */ inTurn: spread,
    /** Counts up each time that something to walk into or to stand on came or went, also when a guest's root lends its points or has them again. */
    get changes() { return changes; },
    clearGuest() {
      const left = guest?.squares; solids = campusSolids ?? solids; campusSolids = guest = null; gaps.clear(); townViews = []; changes++; farWanted = false; horizon.leaveOut(null); left?.end?.(); // who waits for a square of it goes on
    },
    /** A mesh outside the tiles (the finds' art) that the walker collides with, until removeSolid. */
    addSolid(mesh) { mesh.updateMatrixWorld(true); collect(mesh); },
    removeSolid(mesh) { for (const c of solidOf.get(mesh) ?? []) c.file.remove(c); solidOf.delete(mesh); },
  };
}
