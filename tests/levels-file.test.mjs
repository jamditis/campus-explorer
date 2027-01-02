import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

// The detail levels of a square as files (tools/web-export/levels.mjs), built from tiles made here. The pure parts: tests/levels.test.mjs.
const tool = new URL('../tools/web-export/', import.meta.url), at = f => import(new URL(f, tool));
const skip = !existsSync(new URL('node_modules/@gltf-transform/core', tool)) && 'the export\'s node tools are not installed';
const need = createRequire(new URL('package.json', tool));

test('levels: the key of the build cache covers every file that the tool is made of', () => {
  const root = new URL('../', import.meta.url).href, site = readFileSync(new URL('site.sh', tool), 'utf8');
  const seen = new Set(), todo = [new URL('levels.mjs', tool).href], NAMED = [/^(?:import|export|} from)\b[^;]*?from '([^']+)'/gm,
    /\bimport\('([^']+)'\)/g, /\bregister\('([^']+)'/g, /new URL\('([^']+\.js)'/g];
  while (todo.length) {
    const file = todo.pop(); if (seen.has(file)) continue; seen.add(file);
    const text = readFileSync(new URL(file), 'utf8');
    for (const re of NAMED) for (const [, to] of text.matchAll(re)) if (to.startsWith('.')) todo.push(new URL(to, file).href);
  }
  const each = (_, a, list, b) => list.split(',').map(f => a + f + b).join(' '); // {a,b}.js of the shell
  const key = /level_tools\(\) \{([\s\S]*?)\n\}/.exec(site)[1].replace(/([^\s"]*)\{([^}]*)\}(\S*)/g, each);
  const short = file => file.slice(root.length).replace('tools/web-export/', '');
  const inKey = file => key.includes(short(file)) || (/^level[^/]*\.mjs$/.test(short(file)) && key.includes('level*.mjs'));
  assert.ok(seen.size > 15); assert.deepEqual([...seen].filter(f => !inKey(f)).map(f => f.slice(root.length)), []);
});

/** The places of a part of a node, in the world. */
const placesOf = (p, n) => {
  const a = p.getAttribute('POSITION'), scale = n.getScale(), move = n.getTranslation();
  return Array.from({ length: a.getCount() }, (_, v) => a.getElement(v, []).map((x, k) => x * scale[k] + move[k]));
};
/** A tile maker: `add(name, material, P, I, uv)` puts a mesh in, `save(file, treeList)` writes it. */
function tileMaker() {
  const { Document, NodeIO } = need('@gltf-transform/core'), doc = new Document(), buffer = doc.createBuffer(), scene = doc.createScene();
  const materials = new Map(), of = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  const material = ({ name, cat, color = [1, 1, 1, 1], blend, picture }) => {
    if (materials.has(name)) return materials.get(name);
    const m = doc.createMaterial(name).setExtras({ cat }).setBaseColorFactor(color).setMetallicFactor(0); if (blend) m.setAlphaMode('BLEND');
    if (picture) m.setBaseColorTexture(doc.createTexture(name).setImage(picture).setMimeType('image/webp'));
    materials.set(name, m); return m;
  };
  return {
    add(name, look, P, I, uv) {
      const p = doc.createPrimitive().setMaterial(look && material(look)).setIndices(of('SCALAR', Uint32Array.from(I)));
      p.setAttribute('POSITION', of('VEC3', Float32Array.from(P.flat()))); if (uv) p.setAttribute('TEXCOORD_0', of('VEC2', Float32Array.from(uv.flat())));
      scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)));
    },
    async save(file, treeList) { if (treeList) scene.setExtras({ treeList }); writeFileSync(file, await new NodeIO().writeBinary(doc)); },
  };
}
const wall = (x, z, w, h) => [[[x, 0, z], [x + w, 0, z], [x + w, h, z], [x, h, z]], [0, 1, 2, 0, 2, 3]];
const floor = (x0, z0, x1, z1, y, n = 1) => {
  const P = [], I = [], at = (i, j) => [x0 + (x1 - x0) * i / n, y + 0.005 * Math.sin(i * 2 + j), z0 + (z1 - z0) * j / n];
  for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) P.push(at(i, j));
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; I.push(a, a + n + 1, a + n + 2, a, a + n + 2, a + 1); }
  return [P, I];
};
async function squareOfTwoTiles(dir) {
  const sharp = need('sharp'), px = Buffer.alloc(200 * 200 * 3, 60); // a white line on dark asphalt
  for (let y = 0; y < 200; y++) px.fill(240, (y * 200 + 90) * 3, (y * 200 + 110) * 3);
  const picture = await sharp(px, { raw: { width: 200, height: 200, channels: 3 } }).webp().toBuffer(), a = tileMaker(), b = tileMaker(), clock = tileMaker();
  a.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...floor(0, -160, 160, 0, 10, 40));
  a.add('house', { name: 'SW_brick_house', cat: 'brick', color: [0.4, 0.2, 0.1, 1] }, ...wall(20, -30, 30, 9));
  a.add('window', { name: 'SW_glass_window', cat: 'glass', color: [0.2, 0.3, 0.4, 0.5], blend: true }, ...wall(24, -29.9, 1.2, 1.5));
  a.add('curb', null, ...wall(10, -140, 6, 1)); // without a material: the viewer draws it as white metal
  b.add('road', { name: 'SW_asphalt_painted_road_p1', cat: 'asphalt', picture }, ...floor(100, -120, 140, -80, 10.1), [[0, 0], [1, 0], [0, 1], [1, 1]]);
  b.add('train', { name: 'NJT_side', cat: 'metal' }, ...wall(100, -20, 30, 4));
  clock.add('CLOCK_t_hour', { name: 'SW_metal_hand', cat: 'metal' }, ...wall(60, -60, 1, 1));
  await a.save(join(dir, 't_0_0.glb'), { kinds: ['Oak'], rows: [[0, 1, 2, 3]] }); await b.save(join(dir, 'sw_road_t_0_0.glb'));
  await clock.save(join(dir, 'sw_clocks_t_0_0.glb')); await b.save(join(dir, 'skirt.glb'));
}

test('levels: the tiles of a square become one light file for each distance, with all in it that the viewer needs', { skip }, async () => {
  const { buildSquare, ERRORS } = await at('levels.mjs'), { reader } = await at('level_file.mjs'), { squaresOf } = await at('level_tiles.mjs');
  const { lookOf, KINDS } = await at('level_look.mjs'), io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-'));
  assert.deepEqual([...squaresOf(['t_0_0.glb', 'skirt.glb', 'sw_a_t_0_0.glb', 'leaves_t_0_0.glb', 'rest_t_-1_2.glb', 'context.glb'])],
    [['-1 2', ['rest_t_-1_2.glb']], ['0 0', ['sw_a_t_0_0.glb', 't_0_0.glb']]]);
  try {
    await squareOfTwoTiles(dir); const { files, stats } = await buildSquare(io, dir, 0, 0); assert.equal(files.length, 3);
    for (const [i, bytes] of files.entries()) {
      const doc = await io.readBinary(bytes), scene = doc.getRoot().listScenes()[0], { square, treeLists } = scene.getExtras(), nodes = scene.listChildren();
      assert.deepEqual([square.at, square.level, square.error], [[0, 0], i + 1, ERRORS[i]]); assert.deepEqual(square.tiles, ['sw_road_t_0_0.glb', 't_0_0.glb']);
      assert.deepEqual(square.whole, ['sw_clocks_t_0_0.glb'], 'a tower clock keeps its tile');
      assert.deepEqual(treeLists, { 't_0_0.glb': { kinds: ['Oak'], rows: [[0, 1, 2, 3]] } }, 'whichever level comes first brings the trees');
      assert.deepEqual(nodes.map(n => n.getName()), [0, 1, 2, 3].map(q => `lv${i + 1}_0_0_${q}`));
      const names = new Set(doc.getRoot().listMaterials().map(m => m.getName()));
      assert.ok(![...names].some(n => /NJT|hand/.test(n)), 'no parked train, no hand of a clock');
      for (const n of nodes) {
        const q = +n.getName().at(-1), b = square.boxes[q], parts = n.getMesh().listPrimitives(), places = parts.flatMap(p => placesOf(p, n));
        assert.ok(places.every(p => p.every((v, k) => v >= b[k] - 0.02 && v <= b[k + 3] + 0.02)), 'the box of a cell holds it');
        assert.ok(b[0] >= (q & 1 ? 80 : 0) - 0.02 && b[3] <= (q & 1 ? 160 : 80) + 0.02 && b[2] >= (q & 2 ? -160 : -80) - 0.02);
        assert.equal(new Set(parts.map(p => p.getMaterial())).size, parts.length, 'one part for each kind of surface');
      }
      const low = nodes[2].getMesh().listPrimitives().flatMap(p => placesOf(p, nodes[2])).filter(p => p[1] < 5);
      assert.ok(low.length, 'a part without a material is there');
      const glass = nodes[0].getMesh().listPrimitives().find(p => p.getMaterial().getName() === KINDS.glass.name);
      assert.equal(glass.getAttribute('_ROOM').getElementSize(), 4, 'a window carries the light of its room');
      const lawn = nodes[0].getMesh().listPrimitives().find(p => p.getMaterial().getName() === 'SW_lawn_base');
      const look = lookOf({ name: 'SW_lawn_base', cat: 'grass', color: lawn.getMaterial().getBaseColorFactor() });
      assert.equal(lawn.getAttribute('COLOR_0'), null, 'the viewer tones a lawn itself'); assert.equal(look.kind, 'grass');
      assert.ok(lawn.getIndices().getCount() / 3 < 400);
      const paint = doc.getRoot().listMaterials().find(m => m.getName() === 'SW_asphalt_painted_road_p1');
      assert.ok(paint.getBaseColorTexture(), 'a road keeps its markings');
    }
    assert.ok(stats.every(s => s.there <= 0.005 && s.back <= 0.005 && !s.lost.length));
    assert.ok(stats[0].triangles >= stats[1].triangles && stats[1].triangles >= stats[2].triangles);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: a roof and a walk of concrete are one part, and the vertices of the roof say that it holds its snow', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { KINDS } = await at('level_look.mjs'), { reader } = await at('level_file.mjs'), io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-')), a = tileMaker();
  const slab = y => [[20, y, -20, 40, y, -20, 40, y, -40, 20, y, -40], [0, 1, 2, 0, 2, 3]];
  try {
    a.add('Hall', { name: 'SW_concrete_hall_roof', cat: 'concrete' }, ...slab(12)); a.add('Walk', { name: 'SW_concrete_walk', cat: 'concrete' }, ...slab(0)); await a.save(join(dir, 't_0_0.glb'));
    const doc = await io.readBinary((await buildSquare(io, dir, 0, 0)).files[0]), [node] = doc.getRoot().listNodes(), parts = node.getMesh().listPrimitives(); assert.equal(parts.length, 1);
    assert.deepEqual([parts[0].getMaterial().getName(), parts[0].getMaterial().getExtras()], [KINDS.concrete.name, { cat: 'concrete', roofs: true }]);
    const colour = parts[0].getAttribute('COLOR_0'); placesOf(parts[0], node).forEach((p, i) => assert.equal(colour.getElement(i, [])[3], p[1] > 6 ? 0 : 1));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: the leaf cards of a shrub, a file of their own in the site, are no plants: its core stands for it', { skip }, async () => {
  const { readTile } = await at('level_tiles.mjs'), { reader } = await at('level_file.mjs'), dir = mkdtempSync(join(tmpdir(), 'levels-')), a = tileMaker();
  try {
    a.add('ShrubLeafCard.005', { name: 'Leaf_Shrub_Yew.002', cat: 'leaf' }, ...wall(5, -5, 0.05, 0.05));
    a.add('Shrubs', { name: 'ShrubCore_Yew', cat: 'leaf' }, ...wall(5, -5, 1, 1)); await a.save(join(dir, 't_0_0.glb'));
    assert.deepEqual((await readTile(await reader(), join(dir, 't_0_0.glb'), new Set())).parts.map(p => p.name), ['ShrubCore_Yew']);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: neighbours of different levels have the same points on the line between them', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { reader } = await at('level_file.mjs'), io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-'));
  try {
    await squareOfTwoTiles(dir); const { files } = await buildSquare(io, dir, 0, 0), docs = []; for (const f of files) docs.push(await io.readBinary(f));
    const line = (doc, q) => {
      const node = doc.getRoot().listScenes()[0].listChildren().find(n => n.getName().endsWith(`_${q}`));
      const lawn = node.getMesh().listPrimitives().filter(p => p.getMaterial().getName() === 'SW_lawn_base');
      return new Set(lawn.flatMap(p => placesOf(p, node)).map(p => p.map(v => v.toFixed(3))).filter(p => p[0] === '80.000').map(p => p.join()));
    };
    const west = line(docs[0], 0), east = line(docs[2], 1); assert.ok(west.size > 15); assert.deepEqual([...west].sort(), [...east].sort());
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: the ground of two squares meets at every level, though their tiles part along a jagged line', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { reader } = await at('level_file.mjs'), io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-'));
  const line = Array.from({ length: 30 }, (_, j) => [160 + (j % 2 ? 0.2 : -0.15), 10 + 0.05 * Math.sin(j), -20 - j * 2]);
  const key = p => p.map(v => Math.round(v / 0.005)).join(), turn = x => (x < 160 ? 0 : 1); // the ground looks up on both sides
  const strip = x => [line.flatMap(p => [[x, 10, p[2]], p]), line.slice(1).flatMap((_, j) => [0, 1, 3, 0, 3, 2].map(k => j * 2 + (k ^ turn(x))))];
  try {
    for (const [sx, x] of [[0, 130], [1, 190]]) {
      const tile = tileMaker(); tile.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...strip(x));
      await tile.save(join(dir, `t_${sx}_0.glb`));
      for (const [i, bytes] of (await buildSquare(io, dir, sx, 0)).files.entries()) {
        const nodes = (await io.readBinary(bytes)).getRoot().listScenes()[0].listChildren();
        const have = new Set(nodes.flatMap(n => n.getMesh().listPrimitives().flatMap(p => placesOf(p, n).map(key))));
        assert.deepEqual(line.filter(p => !have.has(key(p))), [], `square ${sx} level ${i + 1}`);
      }
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: a mast of short bars, small as each is, stands at every distance; a square needs no window', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { reader } = await at('level_file.mjs'), io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-'));
  try {
    const tile = tileMaker(), bar = i => [[60 + i % 3 * 2.4, 20 + 2 * Math.floor(i / 3), -60], [61.4, 20 + 2 * Math.floor(i / 3) + 0.9, -60]];
    const P = [], I = [], up = p => [p[0], p[1] + 0.1, p[2]];
    for (let i = 0; i < 150; i++) { const [a, b] = bar(i), o = P.length; P.push(a, b, up(b), up(a)); I.push(o, o + 1, o + 2, o, o + 2, o + 3); }
    tile.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...floor(50, -70, 70, -50, 10, 10));
    tile.add('mast', { name: 'SW_metal_mast', cat: 'metal', color: [0.5, 0.05, 0.05, 1] }, P, I); await tile.save(join(dir, 't_0_0.glb'));
    const { files, stats } = await buildSquare(io, dir, 0, 0); assert.ok(stats.every(s => s.there <= 0.005));
    for (const bytes of files) {
      const node = (await io.readBinary(bytes)).getRoot().listScenes()[0].listChildren()[0];
      const high = node.getMesh().listPrimitives().flatMap(p => placesOf(p, node)).map(p => p[1]);
      for (let y = 22; y < 118; y += 8) assert.ok(high.some(v => Math.abs(v - y) < 5), `nothing at ${y} m`);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: the bars of a window stand before its pane at every distance', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { KINDS } = await at('level_look.mjs'), { reader } = await at('level_file.mjs');
  const io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-')), tile = tileMaker(), P = [], I = [], Q = [], J = [];
  const box = ([x, y, z], [w, h, d]) => { // the four long sides of a bar that stands
    const o = P.length; for (const u of [0, h]) P.push([x, y + u, z], [x + w, y + u, z], [x + w, y + u, z + d], [x, y + u, z + d]);
    for (let k = 0; k < 4; k++) { const n = (k + 1) % 4; I.push(o + n, o + k, o + 4 + k, o + n, o + 4 + k, o + 4 + n); }
  };
  try {
    // a front with an arched window's grid: 5 m by 8 m of panes, 40 cm wide, between bars of 5 cm by 6 cm, 10 cm behind the face of the wall
    for (let i = 0; i <= 12; i++) box([24 + i * 0.4, 12, -30.13], [0.05, 8, 0.06]);
    for (let i = 0; i < 12; i++) for (let k = 0; k < 8; k++) {
      const [q, order] = wall(24.05 + i * 0.4, -30.1, 0.35, 1), o = Q.length;
      Q.push(...q.map(([x, y, z]) => [x, y + 12 + k, z])); J.push(...order.map(v => v + o));
    }
    const brick = { name: 'SW_brick_house', cat: 'brick', color: [0.4, 0.2, 0.1, 1] };
    const metal = { name: 'SW_metal_bars', cat: 'metal', color: [0.9, 0.9, 0.9, 1] };
    const front = (x, y, w, h, z = -30) => { // a piece of the wall
      const [q, order] = wall(x, z, w, h); tile.add(`wall ${x} ${y} ${z}`, brick, q.map(([a, b, c]) => [a, b + y, c]), order); };
    front(20, 10, 4, 12); front(28.85, 10, 4, 12); front(24, 10, 4.85, 2); front(24, 20, 4.85, 2); front(20, 10, 12.85, 12, -31.5);
    tile.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...floor(15, -35, 40, -20, 10, 10));
    tile.add('bars', metal, P, I);
    tile.add('panes', { name: 'SW_glass_window', cat: 'glass', color: [0.2, 0.3, 0.4, 0.5], blend: true }, Q, J); await tile.save(join(dir, 't_0_0.glb'));
    for (const [i, bytes] of (await buildSquare(io, dir, 0, 0)).files.entries()) {
      const node = (await io.readBinary(bytes)).getRoot().listScenes()[0].listChildren()[0], parts = node.getMesh().listPrimitives();
      const before = kind => Math.max(...parts.filter(p => p.getMaterial().getName() === KINDS[kind].name).flatMap(p => placesOf(p, node).map(q => q[2])));
      const [bars, pane] = [before('plaster'), before('glass')]; // so little metal joins the plaster (joinKinds)
      assert.ok(bars > pane + 0.02, `level ${i + 1}: the bars at ${bars.toFixed(2)}, the pane at ${pane.toFixed(2)}`);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('levels: a long road keeps its picture for one arrow, and plain asphalt goes without', { skip }, async () => {
  const { marked, packed, sheetSize } = await at('level_sheets.mjs'), road = Array(4000).fill(3), arrow = road.map((v, i) => (i < 12 ? 120 : v));
  assert.equal(marked(road, 1), false); assert.equal(marked(arrow, 1), true);
  assert.equal(marked(arrow, 3), false, 'an arrow is less than a pixel of the third level');
  assert.equal(marked(road.map((v, i) => (i < 200 ? 30 : v)), 3), true, 'the lines of a parking lot are not');
  // a lot with one row of stalls: at the second level its lines, 10 cm wide, are 50 pale pixels of a large sheet
  const lot = Array(19000).fill(3), stalls = lot.map((v, i) => (i < 90 ? 25 : v)); assert.equal(marked(stalls, 2), true); assert.equal(marked(lot, 2), false);
  const { w, h, at: places } = packed([[30, 10], [20, 40], [5, 5]], 4);
  places.forEach(([x, y], i) => { const [a, b] = [[30, 10], [20, 40], [5, 5]][i]; assert.ok(x >= 4 && y >= 4 && x + a + 4 <= w && y + b + 4 <= h); });
  const [P, I] = floor(0, 0, 12, 30, 0), size = sheetSize({ P: P.flat().map((v, i) => (i % 3 === 1 ? 0 : v)), T: [0, 0, 1, 0, 0, 1, 1, 1] }, I);
  assert.deepEqual(size.map(Math.round), [12, 30]);
});

test('levels: thin lines of a road keep their light in a picture of coarse pixels', { skip }, async () => {
  const { sheetPicture, colours } = await at('level_sheets.mjs'), sharp = need('sharp');
  const px = Buffer.alloc(200 * 200 * 3, 60); // a line of 10 cm every metre, 5 cm a pixel
  for (let y = 0; y < 200; y++) for (let x = 0; x < 200; x += 20) px.fill(240, (y * 200 + x) * 3, (y * 200 + x + 2) * 3);
  const linear = v => ((v / 255 + 0.055) / 1.055) ** 2.4, light = 0.9 * linear(60) + 0.1 * linear(240);
  const bytes = await sharp(px, { raw: { width: 200, height: 200, channels: 3 } }).png().toBuffer();
  const { image, of: [{ place }] } = await sheetPicture([{ bytes, metres: [10, 10], name: 'p' }], 2);
  const { data, info } = await sharp(image).raw().toBuffer({ resolveWithObject: true }); let sum = 0, n = 0;
  const { width: w, height: h } = info, [x0, y0, x1, y1] = [place[0] * w, place[1] * h, (place[0] + place[2]) * w, (place[1] + place[3]) * h].map(Math.round);
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { sum += linear(data[(y * w + x) * 3]); n++; }
  assert.ok(Math.abs(sum / n / light - 1) < 0.08, `${sum / n} for ${light}`); assert.ok(Math.abs((await colours(bytes, bytes, 8)).mean[0] / light - 1) < 0.03);
});

test('levels: the frame of a door keeps its bars, which are little wider than the error', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { solidsAt } = await at('level_simplify.mjs');
  const { joined, locks, normal, piecesOf } = await at('level_geom.mjs'); await MeshoptSimplifier.ready;
  // a leaf of the entrance of the College of Communication and Media: two stiles from floor to top, a rail over and one under the glass, 5 cm thick
  const P = [], I = [], turn = ([x, y, z]) => [x * 0.97 - z * 0.24, y, x * 0.24 + z * 0.97], face = (...p) => {
    const n = P.length / 3; P.push(...p.flatMap(turn)); I.push(n, n + 1, n + 2, n, n + 2, n + 3); };
  const sheet = (out, ...p) => face(...(out ? p : p.reverse())), bar = (x0, x1, y0, y1) => { // `out`: whether the side looks up its axis
    for (const z of [0, 0.05]) sheet(z > 0, [x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]); };
  bar(0, 0.17, 0, 2.385); bar(0.757, 0.93, 0, 2.385); bar(0.17, 0.757, 0, 0.33); bar(0.17, 0.757, 2.215, 2.385);
  for (const [y, xs] of [[0, [0, 0.17, 0.757, 0.93]], [0.33, [0.17, 0.757]], [2.215, [0.17, 0.757]], [2.385, [0, 0.17, 0.757, 0.93]]])
    for (let k = 1; k < xs.length; k++) sheet(y === 0.33 || y === 2.385, [xs[k - 1], y, 0.05], [xs[k], y, 0.05], [xs[k], y, 0], [xs[k - 1], y, 0]);
  for (const x of [0, 0.17, 0.757, 0.93]) sheet(x === 0.17 || x === 0.93, [x, 0, 0], [x, 2.385, 0], [x, 2.385, 0.05], [x, 0, 0.05]);
  const one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], side = (m, t) => normal(...[0, 1, 2].map(k => [0, 1, 2].map(j => m.P[m.I[t + k] * 3 + j])));
  const m = joined([{ P: Float32Array.from(P), I: Uint32Array.from(I), T: null, m: one, group: 0, tone: [1, 1, 1], tones: null }], [0, 0, 0]);
  const area = mesh => { let sum = 0; for (let t = 0; t < mesh.I.length; t += 3) sum += Math.hypot(...side(mesh, t)); return sum; };
  const [s] = solidsAt(m, piecesOf(m, m.I), 0.12, locks(m)); assert.ok(area(s) > 0.8 * area(m), `${(area(s) / area(m)).toFixed(2)} of the frame left`);
});

test('levels: a mast that narrows to its top does so, and is as wide as it was from each side', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { solidsAt } = await at('level_simplify.mjs');
  const { joined, locks, piecesOf } = await at('level_geom.mjs'); await MeshoptSimplifier.ready;
  const mast = (n, high, base, top) => {
    const P = [], I = [], round = i => [Math.cos(i * 2 * Math.PI / n), Math.sin(i * 2 * Math.PI / n)];
    for (const [y, r] of [[0, base], [high, top]]) for (let i = 0; i < n; i++) P.push(5 + round(i)[0] * r, y, 5 + round(i)[1] * r);
    for (let i = 0; i < n; i++) { const k = (i + 1) % n; I.push(i, n + k, k, i, n + i, n + k); if (i > 1) I.push(0, i - 1, i, n, n + i, n + i - 1); }
    const one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    return joined([{ P: Float32Array.from(P), I: Uint32Array.from(I), T: null, m: one, group: 0, tone: [1, 1, 1], tones: null }], [0, 0, 0]);
  };
  const wide = ({ P, I }, y, k) => { // how wide it is along x (0) or z (2) at a height
    const v = []; for (let t = 0; t < I.length; t++) {
      const a = I[t] * 3, b = I[t % 3 === 2 ? t - 2 : t + 1] * 3, f = (y - P[a + 1]) / (P[b + 1] - P[a + 1]);
      if (f >= 0 && f <= 1) v.push(P[a + k] + (P[b + k] - P[a + k]) * f);
    }
    return Math.max(...v) - Math.min(...v);
  };
  // the floodlights of the ballpark and those of the track
  for (const [n, high, base, top] of [[12, 30, 0.31, 0.11], [8, 20, 0.28, 0.14]]) for (const err of [0.12, 0.25]) {
    const m = mast(n, high, base, top), out = solidsAt(m, piecesOf(m, m.I), err, locks(m)).find(g => g.I.length);
    for (const h of [0.1, 0.5, 0.9]) for (const k of [0, 2]) {
      const [a, b] = [m, out].map(g => wide(g, high * h, k));
      assert.ok(Math.abs(a - b) < 0.05, `${n} sides, ${err} m: ${a.toFixed(2)} m became ${b.toFixed(2)}`);
    }
  }
});

test('levels: the frame of a window keeps its face before the glass', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { solidsAt } = await at('level_simplify.mjs');
  const { joined, locks, normal, piecesOf } = await at('level_geom.mjs'), { glassIn } = await at('level_panes.mjs'); await MeshoptSimplifier.ready;
  // the arched windows of the station deck's tower: a frame of 6 cm by 7 cm round a pane, the upper edge an arc
  const ring = d => { const p = [[d, 6 - d], [d, d], [1.6 - d, d], [1.6 - d, 6 - d]];
    for (let i = 1; i < 14; i++) { const a = i * Math.PI / 14; p.push([0.8 + (0.8 - d) * Math.cos(a), 6 - d + (0.6 - d) * Math.sin(a)]); } return p; };
  const P = [], I = [], n = 17; for (const z of [0.035, -0.035]) for (const d of [0, 0.06]) for (const [x, y] of ring(d)) P.push(x + 3, y, z + 3);
  const face = (a, b, i, k) => I.push(a * n + i, a * n + k, b * n + k, a * n + i, b * n + k, b * n + i);
  for (let i = 0; i < n; i++) { const k = (i + 1) % n; face(0, 1, i, k); face(3, 2, i, k); face(1, 3, i, k); face(2, 0, i, k); }
  const m = joined([{ P: Float32Array.from(P), I: Uint32Array.from(I), T: null, m: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], group: 0, tone: [1, 1, 1],
    tones: null }], [0, 0, 0]), pieces = piecesOf(m, m.I); glassIn(m, pieces, [{ lo: [3, 0, 3], hi: [4.6, 6.6, 3], n: [0, 0, 1], d: 3, free: false }]);
  const before = mesh => { let sum = 0; for (let t = 0; t < mesh.I.length; t += 3) { // the area that looks out of the window, 1 cm before the glass or more
    const q = [0, 1, 2].map(k => [0, 1, 2].map(j => mesh.P[mesh.I[t + k] * 3 + j])), f = normal(...q);
    if (Math.abs(f[2]) > 0.9 * Math.hypot(...f) && Math.min(...q.map(v => v[2])) > 3.01) sum += Math.hypot(...f) / 2; } return sum; };
  const out = solidsAt(m, pieces, 0.12, locks(m)).find(g => g.I.length), share = before(out) / before(m);
  assert.ok(share > 0.85, `${share.toFixed(2)} of its face left`);
});

test('levels: a flight of steps keeps its treads and risers where one can still see them', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { solidsAt } = await at('level_simplify.mjs');
  const { isFlight, joined, locks, normal, piecesOf } = await at('level_geom.mjs'); await MeshoptSimplifier.ready;
  // a stair whose steps are arcs: a tread and a riser for each step and each of 24 parts of the arc
  const P = [], I = [], round = (r, k, y) => [r * Math.cos(k * 0.04), y, r * Math.sin(k * 0.04)], face = p => {
    const n = P.length / 3; P.push(...p.flat()); I.push(n, n + 1, n + 2, n, n + 2, n + 3); };
  for (let i = 0; i < 12; i++) for (let k = 7; k < 31; k++) {
    const y = i * 0.16, r = 12 - i * 0.35; face([round(r, k, y), round(r, k, y + 0.16), round(r, k + 1, y + 0.16), round(r, k + 1, y)]);
    face([round(r, k, y + 0.16), round(r - 0.35, k, y + 0.16), round(r - 0.35, k + 1, y + 0.16), round(r, k + 1, y + 0.16)]);
  }
  const one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const m = joined([{ P: Float32Array.from(P), I: Uint32Array.from(I), T: null, m: one, group: 0, tone: [1, 1, 1], tones: null }], [0, 0, 0]);
  const pieces = piecesOf(m, m.I); for (const q of pieces) q.steps = isFlight(m, q.I);
  for (const [err, tight] of [[0.12, 1], [0.25, 0.7]]) { // levels.mjs TIGHT
    const [s] = solidsAt(m, pieces, err, locks(m), tight); let level = 0, all = 0;
    for (let t = 0; t < s.I.length; t += 3) {
      const n = normal(...[0, 1, 2].map(k => [0, 1, 2].map(j => s.P[s.I[t + k] * 3 + j]))), size = Math.hypot(...n), up = Math.abs(n[1]) / size;
      all += size; if (up > 0.95 || up < 0.1) level += size;
    }
    assert.ok(level > 0.75 * all, `${(level / all).toFixed(2)} of it still level or upright at ${err} m`);
  }
});

test('levels: a see-through fence is in every file, as what the check measured is', { skip }, async () => {
  const { buildSquare, ERRORS } = await at('levels.mjs'), { KINDS } = await at('level_look.mjs'), { reader } = await at('level_file.mjs');
  const io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-')), tile = tileMaker();
  try {
    tile.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...floor(10, -45, 60, -20, 10, 10));
    const [q, order] = wall(15, -30, 40, 3), wire = { name: 'SW_metal_chainlink_black', cat: 'metal', color: [0.03, 0.03, 0.03, 0.3], blend: true };
    tile.add('fence', wire, q.map(([x, y, z]) => [x, y + 10, z]), order); await tile.save(join(dir, 't_0_0.glb'));
    for (const [i, bytes] of (await buildSquare(io, dir, 0, 0)).files.entries()) {
      const node = (await io.readBinary(bytes)).getRoot().listScenes()[0].listChildren()[0];
      const fence = node.getMesh().listPrimitives().find(p => p.getMaterial().getName() === KINDS.fence.name); assert.ok(fence, `level ${i + 1} has the fence`);
      const top = Math.max(...placesOf(fence, node).map(p => p[1])); assert.ok(Math.abs(top - 13) <= ERRORS[i], `level ${i + 1}: its top at ${top.toFixed(2)}`);
      assert.equal(fence.getMaterial().getAlphaMode(), 'BLEND');
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
test('levels: a sign keeps all its letters while they are larger than the error', { skip }, async () => {
  const { buildSquare } = await at('levels.mjs'), { reader } = await at('level_file.mjs');
  const io = await reader(), dir = mkdtempSync(join(tmpdir(), 'levels-')), tile = tileMaker(), P = [], I = [];
  // an A without its bar, 45 cm high with strokes of 7 cm, 3 cm thick, as the signs over the entrances have them
  const outline = [[0, 0], [0.07, 0], [0.2, 0.38], [0.33, 0], [0.4, 0], [0.24, 0.45], [0.16, 0.45]], face = [0, 1, 2, 0, 2, 6, 2, 3, 4, 2, 4, 5, 2, 5, 6];
  const letter = x => {
    const o = P.length, n = outline.length; for (const z of [-29.97, -29.94]) P.push(...outline.map(([a, b]) => [x + a, 14 + b, z]));
    for (let t = 0; t < face.length; t += 3) { const [a, b, c] = face.slice(t, t + 3); I.push(o + a, o + c, o + b, o + n + a, o + n + b, o + n + c); }
    for (let k = 0; k < n; k++) { const m = (k + 1) % n; I.push(o + k, o + m, o + n + m, o + k, o + n + m, o + n + k); }
  };
  try {
    tile.add('lawn', { name: 'SW_lawn_base', cat: 'grass', color: [0.1, 0.2, 0.05, 1] }, ...floor(15, -35, 40, -20, 10, 10));
    const [q, order] = wall(20, -30, 12, 8), stucco = { name: 'SW_stucco_house', cat: 'plaster', color: [0.8, 0.8, 0.7, 1] };
    tile.add('front', stucco, q.map(([x, y, z]) => [x, y + 10, z]), order);
    const starts = Array.from({ length: 12 }, (_, i) => 22 + i * 0.6); starts.forEach(letter);
    tile.add('sign', { name: 'SW_metal_house_letter', cat: 'metal', color: [0.05, 0.03, 0.02, 1] }, P, I); await tile.save(join(dir, 't_0_0.glb'));
    for (const [i, bytes] of (await buildSquare(io, dir, 0, 0)).files.slice(0, 2).entries()) {
      const node = (await io.readBinary(bytes)).getRoot().listScenes()[0].listChildren()[0];
      const before = node.getMesh().listPrimitives().flatMap(p => placesOf(p, node)).filter(p => p[2] > -29.98 && p[1] > 13);
      const reach = (l, k) => Math.max(...l.map(p => p[k])) - Math.min(...l.map(p => p[k]));
      const sizes = starts.map(x => before.filter(p => p[0] > x - 0.05 && p[0] < x + 0.5)).map(l => (l.length ? [reach(l, 0), reach(l, 1)] : [0, 0]));
      assert.ok(sizes.every(([w, h]) => w > 0.33 && h > 0.38), `level ${i + 1}: ${sizes.map(s => s.map(v => v.toFixed(2)).join(' x ')).join(', ')}`);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
test('levels: what is small goes, a picket fence keeps a few, a block keeps its thickness', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { sheetsAt, solidsAt } = await at('level_simplify.mjs');
  const { joined, locks, piecesOf } = await at('level_geom.mjs'); await MeshoptSimplifier.ready;
  const sides = Uint32Array.from([0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5]);
  const own = { I: sides, T: null, m: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], group: 0, tone: [1, 1, 1], tones: null };
  const corner = ([x, y, z], [w, h, d]) => i => [x + (i & 1) * w, y + (i >> 1 & 1) * h, z + (i >> 2) * d];
  const box = (at, size) => ({ ...own, P: Float32Array.from([0, 1, 2, 3, 4, 5, 6, 7].flatMap(corner(at, size))) });
  const run = (parts, err) => {
    const m = joined(parts, [0, 0, 0]), [solids, rods] = solidsAt(m, piecesOf(m, m.I), err, locks(m));
    return { solids: solids.I.length / 3, rods: rods.I.length / 3, thick: [solids, rods].reduce((m, x) => m || (piecesOf(x, x.I)[0]?.thick ?? 0), 0) };
  };
  assert.deepEqual(run([box([5, 0, 5], [0.1, 0.1, 0.1])], 0.12), { solids: 0, rods: 0, thick: 0 }, 'a bolt');
  assert.equal(run([box([5, 0, 5], [8, 6, 8])], 0.12).solids, 12, 'a house');
  // the stone cap of a round brick wall, 6 cm thick and open below: pressed flat to its underside it would let the brick, 5 mm under its top, come through
  const arc = [0, 1, 2, 3].flatMap(k => [5, 5.46].flatMap(r => [1, 1.064].map(y => [r * Math.cos(k / 5) + 5, y, r * Math.sin(k / 5) + 5])));
  const face = (a, b, c, d) => [a, b, c, b, d, c];
  const along = [0, 4, 8].flatMap(o => [...face(o + 1, o + 3, o + 5, o + 7), ...face(o, o + 1, o + 4, o + 5), ...face(o + 2, o + 6, o + 3, o + 7)]);
  const cap = joined([{ ...own, P: Float32Array.from(arc.flat()), I: Uint32Array.from([...along, ...face(0, 2, 1, 3), ...face(12, 13, 14, 15)]) }], [0, 0, 0]);
  const slab = { ...piecesOf(cap, cap.I)[0], skin: true }, [{ I }] = solidsAt(cap, [slab], 0.12, locks(cap));
  assert.ok([...I].some(v => cap.P[v * 3 + 1] > 1.06), 'a cap keeps its top');
  // the copper strip in a roof's valley, in five lengths, lies 2 cm thick on its tiles: pressed flat it would lie in them
  const strip = joined(Array.from({ length: 5 }, (_, i) => box([5, 0.99, 5 + i * 2], [0.34, 0.02, 2])), [0, 0, 0]);
  const marks = new Uint8Array(strip.P.length / 3).fill(1);
  const over = [...sheetsAt(strip, marks, strip.I, 0.12, locks(strip))].filter(v => strip.P[v * 3 + 1] > 1.006).map(v => strip.P[v * 3 + 2]);
  assert.ok(over.length && Math.min(...over) < 5.1 && Math.max(...over) > 14.9, 'its top is there from end to end');
  const pickets = run(Array.from({ length: 40 }, (_, i) => box([5 + i * 0.12, 0, 5], [0.02, 1, 0.02])), 0.25); assert.equal(pickets.solids, 0);
  assert.ok(pickets.rods > 0 && pickets.rods < 40 * 4, `${pickets.rods} triangles for 40 pickets`);
  assert.ok(run([box([5, 0, 5], [2, 0.45, 0.2])], 0.12).thick > 0.1, 'the block of a bench');
  // a leaning slat of a garden chair: its box is large for its surface, as a lattice's is, but it is 9 cm wide and not 2
  const c = Math.cos(0.5), s = Math.sin(0.5), lean = [c, s * c, -s * s, 0, -s, c * c, -s * c, 0, 0, s, c, 0, 0, 0, 0, 1];
  assert.ok(run([{ ...box([5, 0, 5], [0.09, 0.95, 0.02]), m: lean }], 0.12).rods > 0, 'a slat of a chair');
  const board = run([box([5, 0, 5], [2, 0.45, 0.05])], 0.25); assert.ok(board.solids + board.rods > 0, 'its board is there, thick or flat');
});

test('levels: a lattice tower keeps its braces as far as its legs, and a frame of thin bars goes', { skip }, async () => {
  const { MeshoptSimplifier } = need('meshoptimizer'), { solidsAt } = await at('level_simplify.mjs'), { joined, locks, piecesOf } = await at('level_geom.mjs');
  await MeshoptSimplifier.ready;
  const own = { T: null, m: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], group: 0, tone: [1, 1, 1], tones: null };
  const bar = (a, b, w) => ({ ...own, P: Float32Array.from([a, b].flatMap(([x, y, z]) => [x - w, y, z, x + w, y, z, x, y, z - w, x, y, z + w])), I: Uint32Array.from([0, 4, 5, 0, 5, 1, 2, 6, 7, 2, 7, 3]) });
  const leg = i => [[5 + 4 * (i & 1), 0, 5 + 4 * (i >> 1)], [5 + 4 * (i & 1), 30, 5 + 4 * (i >> 1)]], brace = i => [[5, 5 * i, 5], [9, 5 * i + 5, 5]];
  const run = (parts, err) => { const m = joined(parts, [0, 0, 0]); return solidsAt(m, piecesOf(m, m.I), err, locks(m)); };
  const legs = [0, 1, 2, 3].map(i => bar(...leg(i), 0.08)), braces = [0, 1, 2, 3, 4, 5].map(i => bar(...brace(i), 0.04));
  const length = ({ P, I }) => { let sum = 0; for (let t = 0; t < I.length; t += 6) sum += Math.hypot(...[0, 1, 2].map(k => P[I[t + 1] * 3 + k] - P[I[t] * 3 + k])); return sum; };
  for (const err of [0.25, 1]) assert.ok(length(run([...legs, ...braces], err)[1]) > 1.2 * length(run(legs, err)[1]), `the braces at ${err} m`);
  const ring = (a, b) => [a, a, 5, b, a, 5, b, b, 5, a, b, 5], sides = [0, 1, 2, 3].flatMap(k => { const n = (k + 1) % 4; return [k, n, n + 4, k, n + 4, k + 4]; });
  const frame = { ...own, P: Float32Array.from([...ring(5, 8), ...ring(5.05, 7.95)]), I: Uint32Array.from(sides) };
  assert.ok(run([frame], 1).every(m => m.I.length === 0));
});
