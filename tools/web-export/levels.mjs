// The detail levels of one square of the campus (160 m): all tiles of the square as one small file for each distance,
// levels/<k>_<sx>_<sy>.glb. Level 1 is within 12 cm of the full tiles, level 2 within 25 cm, level 3 within 1 m: about
// one pixel of a phone's screen where the viewer takes it. In a file is a mesh for each quarter of the
// square (a cell of 80 m, node lv<k>_<sx>_<sy>_<q>), with one part for each kind of surface.
//   node levels.mjs DIR OUT SX SY     (DIR: the site's models/main; writes OUT/<k>_<SX>_<SY>.glb)
//   node levels.mjs DIR --squares     (a line for each square: "SX SY tile tile ...")
// The parts: level_tiles.mjs (reading), level_look.mjs (which kind of surface, which colour), level_geom.mjs (welding,
// cutting), level_simplify.mjs (fewer triangles), level_panes.mjs (windows), level_plants.mjs (shrubs), level_sheets.mjs (markings), level_check.mjs
// (the check that stops the build). site.sh runs it when the tiles are final and before their images and geometry are
// shared: it needs them inside. No level holds rooms, parked trains, trunks that only stop the walker, stains, or the
// trees, which the viewer grows; each level carries the tree list of every tile (scene extras `treeLists`, as trees_out.mjs
// wrote it, about 2 KB), since a first view takes the level that it needs and no other. A tile with a tower clock is in no level: the viewer keeps it
// whole (extras `whole`, 0.1 MB in all), so the hands always turn, and the wall behind a dial keeps its place in every level.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lostEnds, lostRims, shareFar, soup, treeOf } from './level_check.mjs';
import { Cell, boxAround, fileOf, given, reader } from './level_file.mjs';
import { cellAt, dressed, parted } from './level_geom.mjs';
import { KINDS, sheetTone } from './level_look.mjs';
import { forward, paneMesh, panesAt, widened } from './level_panes.mjs';
import { bent, planted } from './level_plants.mjs';
import { sheetPicture } from './level_sheets.mjs';
import { sheetsAt, solidsAt } from './level_simplify.mjs';
import { middleOf, prepared, readTile, squaresOf } from './level_tiles.mjs';
import { hasClock } from './pack.mjs';
import { parseGlb } from './tex.mjs';
import { lampKind, litSurface } from '../../viewer/lamp-math.js';

export const ERRORS = [0.12, 0.25, 1]; // metres, of level 1, 2 and 3
const FAR_SHARE = 0.005; // of the points on a surface: so many may be farther away than the error
// a level that is too far from the full tiles is built again: with the small things that nothing else stands near, then to a part of its error too
const TRIES = [1, 1, 0.8, 0.6, 0.4];
const GAP = [0, 0.03, 0.08, 0.3]; // metres a window stands before its wall, by level: enough for the depth buffer there
const TIGHT = [0, 1, 0.7, 0.5]; // by level: how much of the error the simplifier gets for walls (level_simplify.mjs solidsAt)
const FRAME = [0, 0, 0, 0.25]; // metres a window grows behind its wall, by level: far away its frame is gone, and a lit hall would show round the pane
const APART = [0, 0.04, 0.1, 0.4]; // metres between the two sides of a board that became flat, by level, for the same reason
const LIFT = [0, 0.02, 0.04, 0.15]; // metres a painted line lies over its road, by level, for the same reason

/** The walls and the ground of a level, by cell: lists of meshes, the sheets first. */
const solidParts = (sq, err, level, alone) => sq.pieces.map((pieces, q) => {
  const [solids, rods] = solidsAt(sq.solid, pieces, err, sq.solidLock, TIGHT[level], alone);
  const sheet = { ...sq.sheet, I: sheetsAt(sq.sheet, sq.sheetSkin, sq.sheetCells[q], err, sq.sheetLock) };
  return [parted(sheet, APART[level], sq.sheetLock), parted(solids, APART[level], sq.solidLock), rods];
});
/**
 * How far a level is from the full tiles: { there, back, lost }: the share of points past `err` both ways, and places on the lines between two cells or
 * two squares that are gone.
 */
function judge(sq, cells, err) {
  const corners = soup(cells.flat()), tree = treeOf(corners);
  const was = [0, 1, 2, 3].map(q => [{ ...sq.sheet, I: sq.sheetCells[q] }, { ...sq.solid, I: sq.solidCells[q] }]);
  return { tree, there: shareFar(sq.corners, tree, err), back: shareFar(corners, sq.full, err),
    lost: [...lostRims(was, cells), ...lostEnds(sq.sheet, sq.ends, cells)] };
}
/** The walls and the ground of a level, as coarse as the check lets them be. */
function checked(sq, level, name) {
  const err = ERRORS[level - 1]; let alone;
  for (const part of TRIES) {
    const cells = solidParts(sq, err * part, level, alone), got = judge(sq, cells, err);
    if (got.there <= FAR_SHARE && got.back <= FAR_SHARE && !got.lost.length) return { cells, ...got, part };
    const lost = `${got.lost.length} places lost ${got.lost.slice(0, 3).join(' ')}`;
    console.error(`levels: ${name} level ${level} at ${part} of its error: ${got.there.toFixed(4)} there, ${got.back.toFixed(4)} back, ${lost}`);
    alone ??= q => got.tree.near(q.lo.map((v, k) => (v + q.hi[k]) / 2), 2 * err) > err;
  }
  throw new Error(`levels: ${name} level ${level} is too far from its tiles`);
}

/** What each group of a square looks like at a level: a paint sheet has its place in the level's picture, or is plain ground in its mean tone. */
function looksAt(looks, places) {
  return looks.map(look => {
    if (look.sheet === undefined) return look;
    const { place, mean } = places[look.sheet], cls = look.kind.slice('sheet:'.length);
    if (place) return { ...look, place };
    return { kind: cls in KINDS ? cls : 'concrete', drawn: sheetTone(cls, mean.map((v, k) => v * look.drawn[k])), metal: 0, alpha: 1, plain: true };
  });
}

/** One level of a square: { cells: [Cell], image, stats }. */
async function levelOf(sq, level, name) {
  const facing = (p, own) => sq.full.facing(p, own, 2 * ERRORS[level - 1]);
  const { cells, tree, ...stats } = checked(sq, level, name), { image, of } = await sheetPicture(sq.pictures, level), looks = looksAt(sq.looks, of);
  const middle = p => cellAt(p.lo[0] + p.hi[0], p.lo[2] + p.hi[2]);
  const shift = pane => forward(sq.pane, pane, sq.full.ray, tree.ray, GAP[level], ERRORS[level - 1], level === 1 ? 0 : undefined);
  const widen = pane => widened(sq.pane, pane, tree.ray, FRAME[level]);
  const panes = panesAt(sq.pane, sq.panes, level), made = cells.map((meshes, q) => {
    const plants = planted(sq.plants.filter(p => p.cell === q), g => looks[g].drawn, level);
    const glass = paneMesh(sq.pane, panes.filter(p => middle(p) === q), shift, widen);
    const cell = new Cell(looks, level, [...meshes, glass, plants]);
    meshes.forEach((m, i) => cell.add(m, bent(dressed(m, cell.kindOf, i === 1 ? { facing } : {})), LIFT[level])); cell.add(glass, dressed(glass, cell.kindOf));
    cell.add(plants, given(plants, cell.kindOf)); return cell;
  });
  return { cells: made, image, stats };
}

/**
 * What the lamp rules (viewer/lamp-math.js) say of these tiles, as a hash: of each material with each object that has it, where a rule fits. site.sh takes
 * it into the key of the square's levels in place of the rules, so a rule for one new lamp makes only the squares with that lamp again.
 * These are all the questions that level_look.mjs `lookOf` asks of them.
 */
export function lampsSaid(dir, files) {
  const said = new Set();
  for (const f of files) {
    const { nodes = [], meshes = [], materials = [] } = parseGlb(readFileSync(join(dir, f))).json;
    for (const n of nodes) for (const p of meshes[n.mesh]?.primitives ?? []) {
      const name = materials[p.material]?.name ?? '', object = n.name || meshes[n.mesh].name || '', kind = lampKind(name, object), lit = litSurface(name);
      if (kind || lit) said.add(JSON.stringify([name, object, kind, lit]));
    }
  }
  return createHash('sha256').update([...said].sort().join('\n')).digest('hex').slice(0, 16);
}

/** The tiles of a square that its levels stand for, and those with a tower clock, which the viewer keeps whole. */
function split(dir, files) {
  const named = f => (parseGlb(readFileSync(join(dir, f))).json.nodes ?? []).map(n => n.name ?? ''), clocks = files.filter(f => hasClock(named(f)));
  return { whole: clocks, tiles: files.filter(f => !clocks.includes(f)) };
}

/** Builds the levels of a square and gives the bytes of its files, and what was measured. */
export async function buildSquare(io, dir, sx, sy) {
  const files = squaresOf(readdirSync(dir)).get(`${sx} ${sy}`) ?? [], { whole, tiles } = split(dir, files), middle = middleOf(sx, sy);
  const hideFile = join(dir, 'hide.json'), hide = new Set(existsSync(hideFile) ? JSON.parse(readFileSync(hideFile, 'utf8')) : []), read = [];
  for (const f of tiles) read.push(await readTile(io, join(dir, f), hide));
  const clocks = []; for (const f of whole) clocks.push(await readTile(io, join(dir, f), hide));
  const treeLists = Object.fromEntries(read.flatMap(({ trees }, i) => (trees ? [[tiles[i], trees]] : [])));
  const sq = await prepared(read, middle, clocks), levels = [];
  for (const level of [1, 2, 3]) levels.push(await levelOf(sq, level, `${sx} ${sy}`));
  const boxes = [0, 1, 2, 3].map(q => boxAround(levels.map(l => l.cells[q].box()))), out = [];
  for (const [i, { cells, image }] of levels.entries()) {
    const extras = { square: { at: [sx, sy], level: i + 1, error: ERRORS[i], tiles, whole,
      boxes: boxes.map(b => b && b.map((v, k) => +(v + middle[k % 3]).toFixed(2))) }, treeLists };
    out.push(await fileOf(io, cells, { name: `lv${i + 1}_${sx}_${sy}`, middle, image, pictures: sq.pictures, extras }));
  }
  return { files: out, stats: levels.map((l, i) => ({ ...l.stats, triangles: l.cells.reduce((s, c) => s + c.triangles, 0),
    draws: l.cells.reduce((s, c) => s + c.kinds.size, 0), bytes: out[i].length })) };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [dir, out, sx, sy] = process.argv.slice(2);
  if (!dir || !out || (out !== '--squares' && (sx === undefined || sy === undefined))) {
    console.error('usage: node levels.mjs DIR OUT SX SY | node levels.mjs DIR --squares'); process.exit(64);
  }
  if (out === '--squares') for (const [k, files] of squaresOf(readdirSync(dir))) console.log(k, lampsSaid(dir, files), ...files);
  else {
    const io = await reader(), { files, stats } = await buildSquare(io, dir, +sx, +sy); mkdirSync(out, { recursive: true });
    files.forEach((bytes, i) => writeFileSync(join(out, `${i + 1}_${sx}_${sy}.glb`), bytes));
    const cpu = process.cpuUsage(), far = s => `(${(s.there * 100).toFixed(2)} %, ${(s.back * 100).toFixed(2)} % far)`;
    const lines = stats.map(s => `${s.triangles} triangles ${s.draws} parts ${s.bytes} bytes ${far(s)}`);
    console.log(`levels ${sx} ${sy}: ${lines.join('; ')}; ${((cpu.user + cpu.system) / 1e6).toFixed(1)} s`);
  }
}
