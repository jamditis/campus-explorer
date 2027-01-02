// The street kit (tools/kit): lamps, benches, bins, signs, parked cars, poles, hedges and flowers of a place that lists them. One file of small models
// (viewer/kit.json, models/kit/) serves every place; a square says only which prop stands where (`propList`, tools/town/props.py). Each kind is drawn
// many times in one call, at one of three levels by its distance (props-math.js), wherever the camera looks, so a turn of the head writes nothing.
// The names on the street signs and the plates of the cars are one more draw: squares that each show a piece of one sheet (tools/kit/words.py).
// Walkers meet boxes that nobody sees, and look.js finds the lamps by small bodies of their glass, as in the tiles.
// The campus has one such list of its own (campus-props.json): parked cars, signal masts and bicycle racks.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { LEVELS, createBoxes, lampPoints, levelAt, rowProps, solidBoxes, wordReach, wordsOf } from './props-math.js';
import { compileGently, compileReady } from './compile.js';
import { bringOr, fetchBytes, fetchJson } from './fetching.js';
import { upload } from './treecards.js';
import { stillGroup } from './still.js';
import { dayOf } from './season-math.js';
import { zonedParts } from './sun.js';
import { POTS, emptied, frosted, worn } from './winter-props.js';
import { SIGNAL, lensesOf, litAs, placed, turns } from './signals-math.js';

const STEP = 3; // metres the eye goes before the levels are picked again
const GLASS = { lens: 'lamp_lens', globe: 'lamp_globe' }; // the kit's lamp glass as look.js knows it (lamp-math.js)
const INK = { plate: [0.012, 0.018, 0.06], name: [0.9, 0.9, 0.88] }; // linear
const ROAD_COVER = /^(manhole|hatch_storm)_/, SOIL = new THREE.Color('#4a382c');
const HIDDEN = Object.assign(new THREE.MeshBasicMaterial({ name: 'prop_solid', visible: false }), { userData: { cat: 'metal' } });

/** A mesh that can draw many copies, none yet. A `tinted` one has its list of colours from the start: without it a compile makes another shader than the first copy asks for, and that one holds the picture. */
export function copies(geometry, material, tinted = false) {
  const mesh = new THREE.InstancedMesh(geometry, material, 0); mesh.userData.tinted = tinted;
  if (tinted) mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(0), 3);
  return mesh;
}

export function createProps(app) {
  let kinds = null, asked = null, glass = {}; // the kit's table, its load, its lamp glass
  let nowBuilt; const built = new Promise(done => nowBuilt = done); // the kit is built, by whichever load brought it
  const group = stillGroup('street_props'), pools = new Map(); // `kind_level` -> its meshes, one for each material
  const held = new WeakMap(); // a square's root -> its props; a root that is dropped goes
  const without = new WeakSet(); let loads = 0; // the squares that were dressed before the kit was there; how often a visit asked for it
  let gone = false; // the tender plants are (winter-props.js)
  let home = null; // the campus's own props, under a root as a square carries them; they show when no town does
  const lenses = {}, heads = new WeakMap(); // the lit glass of the kit's signals by kind; a square's root -> that of the signals in its own model
  group.add(app.look.signals.mesh);
  let heard; const here = new Promise(done => { heard = done; }); // here: the kit's file is off the line for the first time, in or failed
  let eye = null, all = [], boxes = null, words = null; // words: { sheet: the table of what stands where on it, mesh }

  /** The kit, once. A place shows without it when it does not come; then it is asked for again, by the clock and by the next visit, and 'kit' tells that it is there (`missed`). `turn(job)` does a piece of the work when its turn comes. */
  function load(turn = async job => job()) {
    if (asked) return asked;
    const my = ++loads; let late = false;
    return asked = bringOr(async () => { try { const meta = await fetchJson('./viewer/kit.json'); return { meta, got: await fetchBytes(`./models/kit/${meta.file}?v=${meta.sha256.slice(0, 12)}`) }; } finally { heard(); } }, async kit => {
      if (my !== loads) return; // a later visit has asked for it itself
      const made = build(kit, turn); if (late) asked = made;
      await made; if (late) app.emit('kit');
    }, { wanted: () => my === loads }).then(() => { if (!kinds) { late = true; asked = null; } });
  }
  function build({ meta, got }, turn) {
    return (async () => {
      const { scene } = await turn(() => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(got, './'));
      const cover = new Map(); // iron in the road holds as little snow as the road does: look.js knows such paint by its name
      scene.traverse(o => { if (!o.isMesh || ![o.name, o.parent.name].some(n => ROAD_COVER.test(n))) return; if (!cover.has(o.material)) cover.set(o.material, Object.assign(o.material.clone(), { name: 'kit_hatch_paint' })); o.material = cover.get(o.material); });
      scene.updateMatrixWorld(true); await app.look.decorateApart(scene, turn); app.look.forget(scene); // its materials are dressed; the models stand nowhere, so their lamps are not in the light of any place
      const meshes = []; scene.traverse(o => { if (o.isMesh) meshes.push(o); });
      for (const o of meshes) await turn(() => { // a film plays meanwhile
        const name = [o.name, o.parent.name].map(n => n.match(/^(.+_[012])(_UNVERIFIED)?/)?.[1]).find(n => meta.kinds[n?.slice(0, -2)]); if (!name) return;
        o.geometry = o.geometry.clone(); // two props can share one
        const at = o.geometry.attributes.position, wide = new Float32Array(at.count * 3); // the packed numbers end at 1, the metres do not
        for (let i = 0; i < at.count; i++) { wide[i * 3] = at.getX(i); wide[i * 3 + 1] = at.getY(i); wide[i * 3 + 2] = at.getZ(i); }
        o.geometry.setAttribute('position', new THREE.BufferAttribute(wide, 3)); o.geometry.applyMatrix4(o.matrixWorld); // the packing keeps a scale on the node
        for (const [k, lamp] of Object.entries(GLASS)) if (o.material.name === lamp) glass[k] = o.material;
        if (!pools.has(name)) pools.set(name, []);
        pools.get(name).push(poolOf(o, name));
        const pot = POTS[name.slice(0, -2)]; if (pot && o.material.name === 'kit_paint') { const bare = `${name.slice(0, -2)}_bare${name.slice(-2)}`; pools.set(bare, [poolOf(new THREE.Mesh(emptyPot(o.geometry, pot), o.material), bare)]); }
        if (SIGNAL.test(name) && name.endsWith('_0') && o.material.name === 'kit_paint') lenses[name.slice(0, -2)] = litIn(o.geometry);
      });
      kinds = { ...meta.kinds, ...Object.fromEntries(Object.keys(POTS).filter(k => meta.kinds[k]).map(k => [`${k}_bare`, meta.kinds[k]])) }; nowBuilt(); await bringOr(writing, got => { words = got; eye = null; update(); app.invalidate(); });
    })().catch(e => { asked = null; console.warn('street props:', e); });
  }
  /** The sheet of words and the squares that show it. Without it the signs stay green and the plates plain. */
  async function writing() {
    // fetchBytes gives up on a download that stalls: the town waits for the kit, and the kit for this
    const sheet = JSON.parse(new TextDecoder().decode(await fetchBytes('./viewer/words.json'))), got = await fetchBytes(`./models/kit/${sheet.file}?v=${sheet.sha256.slice(0, 12)}`);
    const picture = await createImageBitmap(new Blob([got], { type: 'image/webp' })), half = app.world.profile === 'lite' ? 0.5 : 1, canvas = Object.assign(document.createElement('canvas'), { width: picture.width * half, height: picture.height * half });
    canvas.getContext('2d').drawImage(picture, 0, 0, canvas.width, canvas.height); picture.close();
    const map = new THREE.CanvasTexture(canvas); map.anisotropy = 8;
    const material = new THREE.MeshStandardMaterial({ name: 'prop_words', alphaMap: map, transparent: true, depthWrite: false, roughness: 0.6, metalness: 0, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8 });
    material.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 cell;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvAlphaMapUv = cell.xy + uv * cell.zw;'); };
    material.customProgramCacheKey = () => 'prop_words';
    const mesh = copies(new THREE.PlaneGeometry(1, 1), material, true);
    Object.assign(mesh, { name: 'prop_words', visible: false, frustumCulled: false, receiveShadow: true }); mesh.userData.treeLod = true; group.add(mesh);
    return { sheet, mesh };
  }
  /** Writes on the signs and plates near the eye. */
  function write(cp, bands) {
    if (!words) return;
    const { sheet, mesh } = words, reach = wordReach(bands), list = [];
    for (const p of all) if (kinds[p.kind].words && !p.plain && Math.hypot(p.x - cp.x, p.y - cp.y, p.z - cp.z) < (p.says ? reach.name : reach.plate)) list.push(...wordsOf(p, kinds, sheet));
    room(mesh, list.length); mesh.count = list.length; mesh.visible = list.length > 0; if (!list.length) return;
    let cell = mesh.geometry.getAttribute('cell'); if (cell?.count !== mesh.instanceMatrix.count) mesh.geometry.setAttribute('cell', cell = new THREE.InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count * 4), 4).setUsage(THREE.DynamicDrawUsage));
    list.forEach((q, i) => { mesh.instanceMatrix.array.set(q.m, i * 16); mesh.instanceColor.array.set(INK[q.slot] ?? INK.name, i * 3); cell.array.set(q.cell, i * 4); });
    for (const a of [mesh.instanceMatrix, mesh.instanceColor, cell]) a.needsUpdate = true;
  }
  /** The pot's own shape with soil in it, without the plants. */
  function emptyPot(g, pot) {
    const { keep, soil } = emptied(g.attributes.position.array, g.index.array, pot), old = g.attributes.position.count, n = soil.xyz.length / 3, out = new THREE.BufferGeometry();
    for (const [name, size, fresh] of [['position', 3, i => soil.xyz.slice(3 * i, 3 * i + 3)], ['normal', 3, () => [0, 1, 0]], ['color', g.attributes.color.itemSize, () => [...SOIL.toArray(), 1]]]) {
      const from = g.attributes[name], to = new Float32Array((old + n) * size); // the packed numbers are read through the attribute
      for (let i = 0; i < old; i++) for (let k = 0; k < size; k++) to[i * size + k] = from.getComponent(i, k);
      for (let i = 0; i < n; i++) to.set(fresh(i).slice(0, size), (old + i) * size);
      out.setAttribute(name, new THREE.BufferAttribute(to, size));
    }
    return out.setIndex([...keep, ...soil.index.map(i => old + i)]);
  }
  function poolOf(o, name) {
    const mesh = copies(o.geometry, o.material, /^kit_(gloss|petal)$/.test(o.material.name)); mesh.name = `prop_${name}`; mesh.visible = mesh.frustumCulled = false;
    o.geometry.computeBoundingBox(); const b = o.geometry.boundingBox, tall = b.max.y > 0.1, big = b.max.y > 1.25; // a cover in the road throws no shadow, a hydrant one near the eye alone
    mesh.castShadow = name.endsWith('0') ? tall : name.endsWith('1') && big; mesh.receiveShadow = true; mesh.userData.treeLod = true; // drawn or hidden here alone (look.js)
    group.add(mesh); return mesh;
  }
  /** The lit glass of one of the kit's signals. */
  function litIn(g) {
    const at = g.attributes.position, c = g.attributes.color, xyz = Float32Array.from({ length: at.count * 3 }, (_, i) => at.getComponent(Math.floor(i / 3), i % 3)), of = {};
    for (let t = 0; t + 2 < g.index.count; t += 3) { const i = [0, 1, 2].map(k => g.index.getX(t + k)), lit = litAs([0, 1, 2].map(k => c.getComponent(i[0], k))); if (lit) (of[lit] ??= []).push(...i); }
    return Object.entries(of).flatMap(([lit, index]) => lensesOf(xyz, index, lit === 'hand').map(l => ({ ...l, lit })));
  }
  /** The glass of the signals that stand in a square's own model (tools/town/bloomfield/monument.py head, walk_light). */
  function headsIn(root) {
    const out = { green: [], red: [], hand: [] }, v = new THREE.Vector3(); root.updateMatrixWorld(true);
    root.traverse(o => {
      const key = o.isMesh && { signal_green: 'green', signal_red: 'red', sign_d9552b: 'hand' }[o.material.name]; if (!key) return;
      const at = o.geometry.attributes.position, xyz = []; for (let i = 0; i < at.count; i++) xyz.push(...v.fromBufferAttribute(at, i).applyMatrix4(o.matrixWorld).toArray());
      out[key].push(...lensesOf(xyz, o.geometry.index ? [...o.geometry.index.array] : [...xyz.keys()].slice(0, at.count)));
    });
    return out;
  }
  function room(mesh, n) {
    const cap = mesh.instanceMatrix.count; if (n <= cap) return;
    const size = Math.max(16, n + (n >> 1)); mesh.dispose();
    mesh.instanceMatrix = new THREE.InstancedBufferAttribute(new Float32Array(size * 16), 16).setUsage(THREE.DynamicDrawUsage);
    if (mesh.userData.tinted) mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(size * 3), 3).setUsage(THREE.DynamicDrawUsage);
  }

  /** A square before it is dressed: its walls for the walker and its lamps' glass go into it. */
  function dress(root) {
    heads.set(root, headsIn(root)); // also without the kit
    const list = root.userData.propList; if (!list) return; if (!kinds) { without.add(root); return; }
    const props = rowProps(list, kinds), c = new THREE.Color(); held.set(root, props);
    for (const p of props) { p.colour = p.tint >= 0 ? c.setHex(p.tint).toArray() : [1, 1, 1]; p.plain = list.plain; }
    const add = (position, index, material, name) => {
      const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(position, 3)); g.setIndex(index); g.computeVertexNormals();
      const o = new THREE.Mesh(g, material); o.name = name; o.visible = false; o.userData.treeLod = true; o.userData.rise = 200; root.add(o); // no floor, however wide the square is (land-math.js isWideAndLow)
    };
    const { position, index } = solidBoxes(props, kinds); if (index.length) add(position, index, HIDDEN, 'prop_solids');
    for (const [k, material] of Object.entries(glass)) {
      const at = lampPoints(props, kinds, k), pos = [], idx = []; if (!at.length) continue;
      for (let i = 0; i < at.length; i += 3) { idx.push(i, i + 1, i + 2); pos.push(at[i] - 0.1, at[i + 1], at[i + 2], at[i] + 0.1, at[i + 1] + 0.1, at[i + 2], at[i] + 0.1, at[i + 1] - 0.1, at[i + 2]); }
      add(pos, idx, material, `prop_${k}`);
    }
  }
  /** For a square that was dressed before the kit was there: a root with its props alone, to dress and to add beside it. Null: it lacks none. */
  function missed(root) {
    if (!kinds || !without.delete(root)) return null;
    return Object.assign(new THREE.Group(), { name: `${root.name}_props`, userData: { propList: root.userData.propList } });
  }
  /** The props of the squares that are shown; null: the campus is, with its own. */
  function visit(roots) {
    all = (roots ?? (home ? [home] : [])).flatMap(r => held.get(r) ?? []); boxes = all.length ? createBoxes(all, kinds) : null;
    const own = (roots ?? []).map(r => heads.get(r)).filter(Boolean), of = key => own.flatMap(h => h[key]);
    app.look.signals.set([...all.flatMap(p => (lenses[p.kind] ?? []).map(l => placed(l, p.m))), ...turns(of('green'), of('red')), ...of('hand').map(l => ({ ...l, lit: 'hand' }))]);
    if ((roots || all.length) && !group.parent) app.scene.add(group); if (!roots && !all.length) group.removeFromParent();
    group.visible = true; // a town can come while away.js holds what the campus shows
    eye = null; update();
  }
  /** The campus's list, once: drawn after its shaders are made, and solid for whoever walks the campus. */
  async function campus(list) {
    await load(); await built; // not there yet: load asks again, or the next visit of a town does
    await compile({ pause: () => new Promise(requestAnimationFrame) });
    const root = Object.assign(new THREE.Group(), { name: 'campus_props', userData: { propList: list } });
    dress(root); home = root;
    const meet = () => { const solid = root.getObjectByName('prop_solids'); if (solid) app.world.addSolid(solid); };
    const show = () => { visit(null); app.look.invalidateShadows(); app.invalidate(); };
    if (!app.away) { meet(); show(); return root; }
    const off = app.on('away', ({ place }) => { if (!place) { off(); meet(); } }); // away.js shows them on the way back
    return root;
  }
  /** Which props draw, and at which level, for the eye where it is. */
  function update() {
    const cp = app.camera.position; if (!group.parent || !kinds || (eye && eye.distanceTo(cp) < STEP)) return;
    eye = (eye ?? new THREE.Vector3()).copy(cp);
    const bands = LEVELS[app.world.profile === 'lite' ? 'lite' : app.look.quality] ?? LEVELS.medium, now = new Map(); app.look.signals.far(bands.mid);
    const lite = app.world.profile === 'lite';
    for (const p of all) {
      const kind = worn(p.kind, gone); if (!kind) continue;
      let l = levelAt(Math.hypot(p.x - cp.x, p.y - cp.y, p.z - cp.z), kinds[kind].reach, bands); if (l < 0) continue;
      if (lite && p.plain) l = Math.max(l, 1); // the campus's own, on a phone: its lots are drawn without the finest shapes
      const key = `${kind}_${l}`; if (!now.has(key)) now.set(key, []); now.get(key).push(p);
    }
    for (const [key, meshes] of pools) {
      const list = now.get(key) ?? [];
      for (const o of meshes) {
        room(o, list.length); o.count = list.length; o.visible = list.length > 0; if (!list.length) continue;
        list.forEach((p, i) => { o.instanceMatrix.array.set(p.m, i * 16); if (o.instanceColor) o.instanceColor.array.set(p.colour, i * 3); });
        upload(app.renderer, o.instanceColor ? [o.instanceMatrix, o.instanceColor] : [o.instanceMatrix], list.length);
      }
    }
    write(cp, bands);
  }
  /** The kit's shaders, made while a film plays (compile.js `how`). Its meshes need not be in the scene, nor show. */
  const compile = async how => { await asked; if (kinds) await compileGently(app.renderer, group, app.camera, app.scene, { into: app.look.drawTarget, ...how }); };
  /** What is still to compile, before the first picture of the place. */
  const ready = () => kinds ? compileReady(app.renderer, group, app.camera, app.scene, { into: app.look.drawTarget }) : null;
  /** The plants of the day that is shown, in summer when the visitor has the seasons off. */
  function dated() {
    const p = app.season ? zonedParts(app.time.date) : null, now = frosted(p && dayOf(p.month, p.day)); if (now === gone) return;
    gone = now; eye = null; update(); if (group.parent) { app.look.invalidateShadows(); app.invalidate(); }
  }
  dated(); app.on('sun', dated); app.on('season', dated);
  app.on('camera', update); app.on('quality', () => { eye = null; update(); });
  return { load, here, dress, missed, visit, campus, compile, ready, get boxes() { return boxes; }, get count() { return all.length; } };
}
