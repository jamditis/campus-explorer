// The tiles of one square of the campus, read and put in order for its detail levels (levels.mjs): which parts a level
// shows, what each one looks like, which lie as sheets, and everything welded and cut into the four cells once, so that all
// levels start from the same places.
import { Document } from '@gltf-transform/core';
import { dice, KIND, roomLightsOf } from '../../viewer/window-math.js';
import { skinMarks, skins, soup, treeOf } from './level_check.mjs';
import { apart, byCell, cellAt, closeJoints, cutAt, endsOf, isFlight, isSheet, joined, levelOrNot, lockNear, locks, merged, piecesOf, single,
  staysWhole, together } from './level_geom.mjs';
import { lookOf } from './level_look.mjs';
import { BLIND, closes, faced, glassIn, isPanel, panesOf } from './level_panes.mjs';
import { extentOf, grown, lumps, reachOf, seenTone } from './level_plants.mjs';
import { tenderPlant } from '../../viewer/winter-props.js';
import { colours, sheetSize } from './level_sheets.mjs';
import { compose, mul } from './mat4.mjs';
import { shrubPart } from '../../viewer/cat.js';
import { isInside } from './pack.mjs';

export const SIDE = 160;
const TILE = /^(?!leaves_)(?:[a-z0-9]+_)*t_(-?\d+)_(-?\d+)\.glb$/;

/** The tiles of the campus by square, from the file names of a folder: a Map from "sx sy" to a sorted list. */
export function squaresOf(files) {
  const out = new Map();
  for (const f of [...files].sort()) {
    const m = TILE.exec(f); if (!m) continue;
    const key = `${m[1]} ${m[2]}`; if (!out.has(key)) out.set(key, []);
    out.get(key).push(f);
  }
  return out;
}
/** The middle of a square in the viewer's metres. */
export const middleOf = (sx, sy) => [(sx + 0.5) * SIDE, 0, -(sy + 0.5) * SIDE];

/** An accessor as plain numbers, `n` for each element. */
function numbers(a, n) {
  const out = new Float32Array(a.getCount() * n), v = [];
  for (let i = 0; i < a.getCount(); i++) { a.getElement(i, v); for (let k = 0; k < n; k++) out[i * n + k] = v[k]; }
  return out;
}
/** The matrices of a node in the world: one, or one for each of its instances. */
function matricesOf(node) {
  const w = node.getWorldMatrix(), inst = node.getExtension('EXT_mesh_gpu_instancing'); if (!inst) return [w];
  const [t, r, s] = ['TRANSLATION', 'ROTATION', 'SCALE'].map(k => inst.getAttribute(k)), get = (a, i, none) => (a ? a.getElement(i, []) : none);
  const one = i => mul(w, compose(get(t, i, [0, 0, 0]), get(r, i, [0, 0, 0, 1]), get(s, i, [1, 1, 1])));
  return Array.from({ length: (t ?? r ?? s).getCount() }, (_, i) => one(i));
}
function shapeOf(primitive, pictured) {
  const place = primitive.getAttribute('POSITION'), uv = primitive.getAttribute('TEXCOORD_0'), I = primitive.getIndices();
  return {
    P: numbers(place, 3), I: I ? Uint32Array.from(I.getArray()) : Uint32Array.from({ length: place.getCount() }, (_, i) => i),
    T: uv && pictured ? numbers(uv, 2) : null,
  };
}

const LEAF = /ShrubLeafCard/; // the leaves of a shrub, one instance each: leaves.mjs puts them into a file of their own, and the core stands for it
const BARE = new Document().createMaterial('bare').setExtras({ cat: 'metal' }); // what a part without a material is by glTF's rule: white metal
/**
 * The parts of a tile that a level shows, as the viewer takes them, and its tree list. A part: its shape { P, I, T }, the matrices of
 * its places `ms`, its `look`, its picture's bytes or null, its material's `name`, the number of its `node`, whether that is `instanced`, and
 * whether it is made of leaf `cards`. `hide` holds the names that the manifest tells the viewer to take out.
 */
export async function readTile(io, file, hide) {
  const root = (await io.read(file)).getRoot(), parts = [], shapes = new Map();
  for (const [n, node] of root.listNodes().entries()) {
    const mesh = node.getMesh(), own = mesh?.getName(); if (!mesh || hide.has(node.getName() || own) || isInside(own) || LEAF.test(own)) continue;
    const ms = matricesOf(node), instanced = !!node.getExtension('EXT_mesh_gpu_instancing');
    for (const p of mesh.listPrimitives()) {
      const m = p.getMaterial() ?? BARE; if (p.getMode() !== 4 || !p.getAttribute('POSITION')?.getCount() || isInside(m.getName())) continue;
      const name = m.getName(), image = m.getBaseColorTexture()?.getImage() ?? null, color = m.getBaseColorFactor();
      const look = lookOf({ name, object: node.getName() || mesh.getName(), cat: m.getExtras().cat, color, blend: m.getAlphaMode() === 'BLEND', map: !!image,
        cards: m.getAlphaMode() === 'MASK' && !m.getExtras().cutout, metal: m.getMetallicFactor(), alpha: color[3] });
      if (!look) continue;
      if (!shapes.has(p)) shapes.set(p, shapeOf(p, !!image));
      parts.push({ ...shapes.get(p), ms, look, image, name, node: n, instanced, cards: m.getAlphaMode() === 'MASK' });
    }
  }
  return { parts, trees: root.listScenes()[0]?.getExtras().treeList ?? null };
}

/** Places of a shape in the world. */
function inWorld(P, m) {
  const out = new Float32Array(P.length);
  for (let i = 0; i < P.length; i += 3) for (let k = 0; k < 3; k++) out[i + k] = m[k] * P[i] + m[4 + k] * P[i + 1] + m[8 + k] * P[i + 2] + m[12 + k];
  return out;
}

/** The looks of a square, each once: a vertex has the number of its look. */
class Looks {
  constructor() { this.list = []; this.of = new Map(); }
  add(look) {
    const key = JSON.stringify([look.kind, look.drawn.map(v => +v.toFixed(3)), look.metal, look.alpha, look.sheet ?? -1, !!look.line, !!look.letter, !!look.roof]);
    if (!this.of.has(key)) { this.of.set(key, this.list.length); this.list.push(look); }
    return this.of.get(key);
  }
}

const UPPER = 179, MIDDLE = 127; // look.js glassInterior: an instanced pane is lit as at 0.7 of its room's height, in the middle of it
const DEEPEST = 3; // metres from the top of a plant down to its ground, at most
const isPlant = p => p.look.kind === 'plant' || p.look.kind === 'shrub';
/** The tone of each vertex of a part with a picture that is no paint sheet. */
async function tonesOf({ P, T, image, look }) {
  const { at } = await colours(image, image), out = new Float32Array(P.length);
  for (let v = 0; v < P.length / 3; v++) at(T[v * 2], T[v * 2 + 1]).forEach((c, k) => { out[v * 3 + k] = c * look.drawn[k]; });
  return out;
}
/** The mean colour of a part: of its picture, or its own where the viewer paints the leaves. */
const meanTone = async ({ image, look }) => (image && look.kind !== 'shrub' ? (await colours(image, image)).mean.map((v, k) => v * look.drawn[k]) : look.drawn);
/** Where the picture of a leaf is solid, or null for a part without holes. */
const holesOf = async ({ image, cards }) => (image && cards ? (await colours(image, image)).solid : null);
const WORLD = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; // the matrix of a part whose places are in the world already
const isHedge = p => shrubPart(p.name) === 'hedge';
/** A hedge has a body with level sides under its leaves: a level draws that body in the leaves' colour, as large as most of them reach. */
function hedgeOf(parts, looks) {
  const cards = parts.filter(p => p.cards), tone = seenTone(placedAt(cards.length ? cards : parts, parts[0].ms[0]));
  const group = looks.add({ kind: 'plant', drawn: tone, metal: 0, alpha: 1 });
  const body = joined(parts.filter(isHedge).flatMap(p => p.ms.map(m => ({ P: p.P, I: p.I, T: null, m, tone, tones: null, group }))), [0, 0, 0]);
  const leaves = cards.flatMap(p => p.ms.flatMap(m => { const P = inWorld(p.P, m); return Array.from(p.I, v => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]]); }));
  return [{ P: grown(body, reachOf(leaves, treeOf(soup([body])).near)), I: body.I, T: null, m: WORLD, tone, tones: null, group, instanced: false }];
}
/** Gives glass the light of the rooms behind it, for all glass of a tile together, as look.js asks for it. An instance has the dice of its own place. */
function lightRooms(panes) {
  const own = panes.filter(p => !p.instanced), lights = roomLightsOf(own.map(p => ({ xyz: inWorld(p.P, p.m), index: p.I })));
  own.forEach((p, i) => { p.rooms = lights[i]; });
  for (const p of panes) {
    if (p.rooms) continue;
    const [a, b] = dice(p.m[12], p.m[13], p.m[14]), room = [a, 64 * KIND.hall + Math.min(62, b >> 2), UPPER, MIDDLE]; p.rooms = Uint8Array.from({ length: p.P.length / 3 * 4 }, (_, i) => room[i % 4]);
  }
}

/** The parts of a square's tiles by what they are: sheets, solids, glass, plants; and the pictures of its paint sheets. */
async function sorted(tiles) {
  const looks = new Looks(), out = { looks, sheets: [], solids: [], glass: [], plants: [], pictures: [] };
  for (const { parts } of tiles) {
    const green = new Set(parts.filter(p => isPlant(p) && (p.cards || p.instanced)).map(p => p.node)), panes = [], pictureOf = new Map(), plants = new Map();
    for (const p of parts) {
      const { look, ms, image } = p;
      if (green.has(p.node)) {
        plants.set(p.node, [...(plants.get(p.node) ?? []), { ...p, tone: await meanTone(p), solid: await holesOf(p) }]); continue;
      }
      const sheet = look.kind.startsWith('sheet:');
      if (sheet && !pictureOf.has(image)) { pictureOf.set(image, out.pictures.length); out.pictures.push({ bytes: image, name: p.name }); }
      const tones = image && !sheet ? await tonesOf(p) : null, group = looks.add(sheet ? { ...look, sheet: pictureOf.get(image) } : look);
      const all = ms.map(m => ({ P: p.P, I: p.I, T: p.T, m, tone: look.drawn, tones, group, instanced: p.instanced }));
      if (look.kind === 'glass') panes.push(...all);
      else (sheet || (ms.length === 1 && isSheet({ P: p.P, I: p.I, m: ms[0] })) ? out.sheets : out.solids).push(...all);
    }
    lightRooms(panes); out.glass.push(...panes);
    for (const own of plants.values()) if (own.some(isHedge)) out.solids.push(...hedgeOf(own, looks)); else out.plants.push(...own);
  }
  return out;
}

/** The parts of one plant at the place of the matrix `m`. */
const placedAt = (prims, m) => prims.map(p => ({ ...p, P: inWorld(p.P, m) }));
/** Its leaves as lists of places: one list, or for a hedge that is one mesh one for each length of it. */
function leavesOf(placed, single) {
  if (!single) return placed.filter(isPlant).flatMap(p => lumps(p.P, p.I));
  return [placed.flatMap(({ P, I }) => Array.from(I, v => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]]).flat())];
}
/** The plants of a square, { extent, group, cell, under }: one for each instance, and one for each length of a hedge that is one mesh. */
function plantsOf(parts, middle, looks, groundAt) {
  const nodes = new Map(), out = [];
  for (const p of parts) nodes.set(p.ms, [...(nodes.get(p.ms) ?? []), p]);
  for (const [ms, prims] of nodes) {
    const group = looks.add({ kind: tenderPlant(prims.map(p => p.name)) ? 'tender' : prims.find(isPlant).look.kind, drawn: seenTone(placedAt(prims, ms[0])), metal: 0, alpha: 1 });
    for (const list of ms.flatMap(m => leavesOf(placedAt(prims, m), prims[0].instanced))) {
      if (list.length < 9) continue;
      const extent = extentOf(list.map((v, i) => v - middle[i % 3])); const [x, z] = extent.middle;
      out.push({ extent, group, cell: cellAt(x, z), under: groundAt([x, extent.top, z]) });
    }
  }
  return out;
}

/** The triangles of each paint sheet on the joined sheets, for its size on the ground. */
function measure(pictures, sheet, looks) {
  const lists = pictures.map(() => []);
  for (let t = 0; t < sheet.I.length; t += 3) {
    const i = looks.list[sheet.G[sheet.I[t]]].sheet; if (i >= 0) lists[i].push(sheet.I[t], sheet.I[t + 1], sheet.I[t + 2]);
  }
  return pictures.map((p, i) => ({ ...p, metres: sheetSize(sheet, lists[i]) }));
}

/**
 * The panes of a square: its glass, and of the small solids the blinds and doors, which close an opening as glass does, and the coloured
 * panels of a facade. `mesh`: both; `panes`; `rest`: the solids without them.
 */
function panesIn(glass, solid, small, { hit, ray }, toneAt) {
  const like = small.filter(q => q.hi[1] - q.lo[1] > 0.3 && (q.thick === null || q.thick < 0.12) && !q.airy);
  const blinds = apart(solid, merged(like.map(q => q.I))); skins(solid, like, hit, toneAt, BLIND.from);
  const mesh = { ...together(glass, blinds), R: [...(glass.R ?? []), ...new Array(blinds.P.length / 3 * 4).fill(0)] }, n = glass.I.length;
  const own = panesOf({ ...mesh, I: mesh.I.subarray(0, n) }, v => mesh.R.slice(v * 4, v * 4 + 2).join());
  const shut = panesOf({ ...mesh, I: mesh.I.subarray(n) }, v => `blind ${mesh.G[v]}`);
  const window = treeOf(soup([glass])).ray, taken = shut.map((p, i) => closes(mesh, p, ray, window) || isPanel(mesh, p, like[i].skin, window));
  const gone = new Set(like.filter((_, i) => taken[i]));
  return { mesh, panes: faced(mesh, [...own, ...shut.filter((_, i) => taken[i])], ray), rest: small.filter(q => !gone.has(q)) };
}

const ROUND = 0.3; // metres round a clock where its wall stays
/** The boxes of the parts of a tile, a little larger, from the middle of the square. */
function zonesOf({ parts }, middle) {
  return parts.flatMap(({ P, ms }) => ms.map(m => {
    const Q = inWorld(P, m), b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let i = 0; i < Q.length; i++) { const k = i % 3, v = Q[i] - middle[k]; b[k] = Math.min(b[k], v - ROUND); b[k + 3] = Math.max(b[k + 3], v + ROUND); }
    return b;
  }));
}
/**
 * What all levels of a square start from. `sheet` and `solid`: welded meshes, cut at the lines between the cells, with `sheetCells` (triangles) and
 * `pieces` by cell and the vertices that may not move (`sheetLock`, `solidLock`); `sheetSkin`: skinMarks; `ends`: endsOf. `pane` and `panes`: the glass.
 * `plants`. `pictures`: the paint sheets with their size on the ground. `full`: the search tree of the full tiles, `corners` the triangles in it that
 * are no panes. `looks`: what each group is. `whole`: tiles that the viewer keeps whole; what they hang on does not change near them.
 */
export async function prepared(tiles, middle, whole = []) {
  const { looks, sheets, solids, glass, plants, pictures } = await sorted(tiles), cut = m => cutAt(cutAt(m, 0), 2);
  const flat = closeJoints(single(joined(sheets, middle))), [lie, stand] = levelOrNot(flat, g => looks.list[g].sheet !== undefined);
  const sheet = cut({ ...flat, I: lie });
  const solid0 = together(single(joined(solids, middle)), { ...flat, I: stand }), all = piecesOf(solid0, solid0.I);
  const full = treeOf(soup([sheet, solid0]));
  const n = sheet.I.length, cornerOf = c => (c < n ? [sheet, sheet.I[c]] : [solid0, solid0.I[c - n]]);
  const toneAt = c => { const [m, v] = cornerOf(c); return [m.A[v * 3], m.A[v * 3 + 1], m.A[v * 3 + 2]]; };
  const groundAt = from => { const h = full.hit(from, [0, -1, 0], DEEPEST); return h && toneAt(h.corner); };
  const { mesh: pane, panes, rest: small } = panesIn(joined(glass, middle), solid0, all.filter(staysWhole), full, toneAt);
  // cutting adds vertices behind the ones that are there, so the pieces that stay whole keep their numbers
  const wide = merged(all.filter(q => !staysWhole(q)).map(q => q.I)), solid = cut({ ...solid0, I: wide }), pieces = byCell(solid).map(I => piecesOf(solid, I));
  const solidLock = locks(solid);
  for (const q of small) { for (const v of q.I) solidLock[v] = 0; pieces[cellAt(q.lo[0] + q.hi[0], q.lo[2] + q.hi[2])].push(q); }
  const zones = whole.flatMap(t => zonesOf(t, middle)), sheetLock = locks(sheet); lockNear(sheet, sheet.I, sheetLock, zones);
  const ends = endsOf(sheet, sheet.I); for (const v of ends) sheetLock[v] = 1;
  glassIn(solid, pieces.flat(), panes); skins(solid, pieces.flat(), full.hit, toneAt); 
  for (const q of pieces.flat()) { q.steps = isFlight(solid, q.I); q.letter = !!looks.list[solid.G[q.I[0]]].letter; }
  for (const p of pieces.flat()) lockNear(solid, p.I, solidLock, zones);
  const sheetCells = byCell(sheet), sheetSkin = skinMarks(sheet, sheetCells, full.hit, toneAt);
  return {
    looks: looks.list, sheet, ends, sheetCells, sheetSkin, sheetLock, solid, solidLock, solidCells: byCell(solid), pieces, pane, panes, full,
    corners: soup([sheet, { ...solid, I: merged(pieces.flat().map(q => q.I)) }]),
    pictures: measure(pictures, sheet, looks), plants: plantsOf(plants, middle, looks, groundAt), get lookCount() { return looks.list.length; },
  };
}
