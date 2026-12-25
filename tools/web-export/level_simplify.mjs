// Fewer triangles for the detail levels of a square (levels.mjs), within an error in metres: meshoptimizer's simplifier (the
// caller waits until it is ready) and the rules for what it must not see. Meshes are those of level_geom.mjs.
import { MeshoptSimplifier } from 'meshoptimizer';
import { Places, beamOf, beams, grid, merged, rodOf, sets, strips, thinRods, together } from './level_geom.mjs';

const SMALL = 2; // times the error: a thing smaller than this, two pixels of a phone where the level starts, is left out
const FINE = 1 / 5, LONG = 20; // times the error: a lattice of bars finer than this is left out too, if it is not longer than that
const ONE_BAR = 2; // times the mean width of its faces: a rod up to this wide is one bar, a wider one is several side by side
const BEAM = 1.5, POST = [0.3, 0.6]; // times the error, and its range in metres: how far the corners of a beam lie from its axis at most
const FLAT_BAR = 1 / 4; // times the error: a beam that is flatter than this is one strip
// the share of the error that a sheet of skin gets (level_check.mjs), so that it stays over what it covers, and the larger one of an error up to DEEP metres
const SKIN = 0.2, NEAR_SKIN = 0.5, DEEP = 0.15;
const FLAT = 8; // a sheet may move this much less up and down than sideways, so that no paving comes through another
const TONE = 0.02; // what a step from black to white in the tone counts as, as a share of the size of the whole mesh

/**
 * Triangles of a mesh with fewer of them, no point farther than about `err` metres from where it was. The tone is an attribute, so an edge between two
 * tones moves last. Pieces under the error go, but not one that has a locked vertex: its neighbour has that vertex too.
 */
export function simplified({ P, A }, I, err, lock, { flat = false } = {}) {
  if (!I.length) return I;
  let place = P; if (flat) { place = P.slice(); for (let i = 1; i < place.length; i += 3) place[i] *= FLAT; }
  const run = (tri, flags) => MeshoptSimplifier.simplifyWithAttributes(tri, place, 3, A, 3, [TONE, TONE, TONE], lock, 0, err, ['ErrorAbsolute', ...flags])[0];
  const [held, free] = splitHeld(P, I, lock), left = held.length ? run(held, []) : held;
  return merged([left, cornersBack(held, left, lock), free.length ? run(free, ['Prune']) : free]);
}
/** The triangles at locked vertices that the simplifier lost, for a sliver at a line can fall together, a locked corner and all. They lie where they lay. */
function cornersBack(was, is, lock) {
  const have = new Set(is), lost = new Set(was.filter(v => lock[v] && !have.has(v))), out = [];
  if (lost.size) for (let t = 0; t < was.length; t += 3) { const v = [was[t], was[t + 1], was[t + 2]]; if (v.some(i => lost.has(i))) out.push(...v); }
  return Uint32Array.from(out);
}
/** The triangles of the pieces that have a locked vertex, and the others. Pieces hold together by place, whatever their groups are. */
function splitHeld(P, I, lock) {
  const places = new Places(I.length), of = Uint32Array.from(I, v => places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2])));
  const piece = sets(places.n);
  for (let t = 0; t < I.length; t += 3) { piece.join(of[t], of[t + 1]); piece.join(of[t], of[t + 2]); }
  const held = new Set(); I.forEach((v, k) => { if (lock[v]) held.add(piece.find(of[k])); });
  const side = want => I.filter((_, k) => held.has(piece.find(of[k - k % 3])) === want);
  return [side(true), side(false)];
}

/** The sheets of a cell at a level. A skin (`skin`: a mark for each vertex) keeps its outline better, so that what it covers does not come through. */
export function sheetsAt(sheet, skin, I, err, lock) {
  const own = want => I.filter((_, k) => skin[I[k - k % 3]] === want);
  return merged([simplified(sheet, own(0), err, lock, { flat: true }), simplified(sheet, own(1), (err > DEEP ? SKIN : NEAR_SKIN) * err, lock, { flat: true })]);
}

const SHARES = [1, 0.8, 0.4, 0.2]; // of the error: what the simplifier gets, by the step that `stepOf` gives
/**
 * How carefully a piece is simplified, as a step of SHARES. A closed piece or a lattice thinner than the error gets less of it, so that a bench or a rail
 * keeps its bars; bars from half of the error to twice as wide (the frame of a door) would fall together to lines, and the hall behind them show, and
 * those round a pane (`glass`) would sink into it; a `skin` (level_check.mjs) must hide what it covers, a flight of `steps` would be a bright slope,
 * and a `letter` could not be read.
 */
function stepOf(q, err) {
  if (q.skin || q.steps || q.letter) return 3;
  const thick = q.thick ?? (q.airy ? q.bar : err), step = thick >= err ? 0 : thick > err / 2 ? 1 : thick > err / 4 ? 2 : 3;
  return q.airy && q.bar > err / 2 && q.bar < 2 * err ? (q.glass ? 3 : Math.max(step, 2)) : step;
}

/** Whether a piece is too small to show at a level. A letter stays while it is larger than the error: a sign is a row of them, and one sees where it is. */
function tooSmall(q, err) {
  return q.size < (q.letter ? 1 : SMALL) * err;
}
/**
 * Whether a piece is a lattice of bars too fine to show at a level. One straight bar that leans has a large box for its surface too, but as a rod (`rod`:
 * rodOf) it is no wider than a bar: it is none, or a lattice tower would lose its braces and keep its legs.
 */
function tooFine(q, err, rod) {
  return !q.letter && q.airy && q.bar < FINE * err && q.size < LONG * err && !(rod && rod.width < ONE_BAR * q.bar);
}

/**
 * The solids of a cell at a level, from the pieces of the full tiles. A piece that is too small goes. A slender one becomes a rod, a wider post its
 * own outline (level_geom.mjs beamOf). Every other piece is simplified to the error or a part of it (stepOf).
 * The simplifier's error is a mean over the faces round a point, so the narrow side of a window can move farther than that: `tight` is the share of
 * the error it gets. `alone(piece)` names small pieces that must stay, for nothing else stands near them: the bars of a mast.
 */
export function solidsAt(mesh, pieces, err, lock, tight = 1, alone = () => false) {
  const by = [[], [], [], []], rods = [], posts = [], wide = Math.min(POST[1], Math.max(POST[0], BEAM * err));
  for (const q of pieces) {
    const held = q.I.some(v => lock[v]);
    if (!held && tooSmall(q, err) && !alone(q)) continue;
    const bar = !held && q.I.length < 3000, rod = bar ? rodOf(mesh, q.I, err / 2, q.glass) : null;
    if (!held && tooFine(q, err, rod) && !alone(q)) continue;
    if (rod) { rods.push({ ...rod, alone: q.letter || alone(q) }); continue; }
    const post = bar ? beamOf(mesh, q.I, wide, q.glass) : null, flat = post && Math.min(...[1, 2].map(k => post.hi[k] - post.lo[k])) < FLAT_BAR * err;
    if (post) { if (flat) rods.push({ ...post, alone: true }); else posts.push({ ...post, capped: post.width > SMALL * err }); continue; }
    const step = stepOf(q, err); for (const i of q.I) by[step].push(i);
  }
  const I = merged(by.map((l, k) => simplified(mesh, Uint32Array.from(l), SHARES[k] * tight * err, lock)));
  return [{ ...mesh, I }, together(strips(mesh, thinRods(rods, err), err), beams(mesh, posts))];
}
