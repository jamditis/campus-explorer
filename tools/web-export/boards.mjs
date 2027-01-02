// Words on their boards, for sign_fit.mjs: the rule that tools/town/boards.py has for Bloomfield (MARGIN, LEAST and WALL are
// the same numbers), on the triangles of a campus tile. A word is a row of letters of one
// sign material (WORDS) that face the same way. Straight behind its corners lies its board: what faces the same way at one
// depth, of the materials that the word stands on. Words that stand close together on a board move and shrink as one block.
// Letters with nothing behind most of their corners stand free. No dependencies, tested in tests/sign-fit.test.mjs.
export const MARGIN = 0.12, LEAST = 0.6, WALL = [4, 1.5];
export const WORDS = /letter|sprague_(white|dark)$|ccis_black|sign_text|black_sign$|plant_sign_white|deck_sign$|print_white|word_blue|diner_sign_(cream|yellow|sky|pink|white)|uhall_gold|stadium_(sign|white_notice)|white_print/i;
const OTHER = /plainletter|letter_box|crossbuck|hawk_(red|grey)|print_(grey|pale)/i; // parts of a picture or a crossing, with a name like a letter's
export const isWord = mat => WORDS.test(mat) && !OTHER.test(mat);
/** The material's name as the rules here see it. In a town's square, town_pack.mjs gives equal materials one name, so painted boards and clock dials can have the letters' material: there the mesh says what it is. */
export const kindOf = (mat, mesh) => (mat === 'letter_' && !/_letter_/.test(mesh) ? 'painted' : mat);
const REACH = 0.35, COVER = 0.12, FLUSH = 0.05, JOINT = 0.03; // metres: how far behind a letter its board can lie, how near before it a thing covers it, how uneven a board may be, and a joint in it
const PART = 0.1, STEP = 0.01, PAST = 0.03; // the share of a word on a material that makes it the board's; metres between two looks for the board's edge; the share of corners that may miss

export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const along = (p, n) => p[0] * n[2] - p[2] * n[0]; // to the right, seen from where n points
const ends = a => { let lo = Infinity, hi = -Infinity; for (const v of a) { if (v < lo) lo = v; if (v > hi) hi = v; } return [lo, hi]; };
const boxOf = (points, n) => { const [s0, s1] = ends(points.map(p => along(p, n))), [z0, z1] = ends(points.map(p => p[1])), [d0, d1] = ends(points.map(p => dot(p, n))); return { s0, s1, z0, z1, d0, d1 }; };

/** The loose pieces of a list of triangles [[a, b, c], ...]: those that share a corner belong together. */
export function pieces(tris) {
  const up = tris.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, seen = new Map();
  tris.forEach((t, i) => { for (const p of t) { const k = p.map(v => Math.round(v * 500)).join(); if (seen.has(k)) up[root(i)] = root(seen.get(k)); else seen.set(k, i); } });
  return [...Map.groupBy(tris, (_, i) => root(i)).values()];
}

/** A piece as a letter: `n` the way it faces or the opposite one, and its box along the wall (s), up (z) and out (d); null for what lies, stands edge on or is too large. */
export function letter(tris) {
  const ways = new Map();
  for (const [a, b, c] of tris) {
    const n = cross(sub(b, a), sub(c, a)), l = Math.hypot(...n), flat = Math.hypot(n[0], n[2]);
    if (!l || Math.abs(n[1]) > 0.15 * l) continue;
    let x = n[0] / flat, z = n[2] / flat; if (z < -1e-3 || (Math.abs(z) <= 1e-3 && x < 0)) { x = -x; z = -z; }
    const k = `${Math.round(x * 50)},${Math.round(z * 50)}`, w = ways.get(k) ?? { l: 0, x: 0, z: 0 };
    w.l += l; w.x += x * l; w.z += z * l; ways.set(k, w);
  }
  if (!ways.size) return null;
  // a letter is thinnest from front to back; the sides of a small thick E or H are larger than its front
  const points = [...new Set(tris.flat())], most = Math.max(...[...ways.values()].map(w => w.l));
  const { n, box } = [...ways.values()].filter(w => w.l > 0.25 * most).map(w => { const r = Math.hypot(w.x, w.z), n = [w.x / r, 0, w.z / r]; return { n, box: boxOf(points, n) }; }).sort((a, b) => (a.box.d1 - a.box.d0) - (b.box.d1 - b.box.d0))[0];
  const wide = box.s1 - box.s0, high = box.z1 - box.z0;
  return high > 2.6 || high < 0.02 || wide < 0.005 || wide > 3.2 * Math.max(high, 0.1) ? null : { n, ...box, points, tris };
}

/** Letters as words: [[letter, ...], ...], from left to right, of one height and one plane. */
export function words(letters) {
  // letters near each other that face one way get one direction first: a thousand metres from the origin, the small differences between their own ones are metres
  const signs = [], mid = l => l.points[0];
  for (const l of letters) {
    const mine = signs.filter(g => g.some(o => dot(o.n, l.n) > 0.9995 && Math.hypot(...sub(mid(o), mid(l))) < 3));
    signs.push([l, ...mine.flat()]); for (const g of mine) signs.splice(signs.indexOf(g), 1);
  }
  return signs.flatMap(g => {
    const n = [0, 1, 2].map(k => g.reduce((m, l) => m + l.n[k], 0)), l = Math.hypot(...n), one = n.map(v => v / l);
    return rows(g.map(o => ({ ...o, n: one, ...boxOf(o.points, one) })));
  });
}
function rows(letters) {
  const out = [];
  for (const b of [...letters].sort((a, c) => a.s0 - c.s0)) {
    const high = b.z1 - b.z0, row = out.find(w => {
      const l = w.at(-1), tall = Math.max(...w.map(x => x.z1 - x.z0)), z0 = Math.min(...w.map(x => x.z0)), z1 = Math.max(...w.map(x => x.z1));
      return Math.abs(l.d1 - b.d1) < 0.02 && b.s0 - Math.max(...w.map(x => x.s1)) < 1.1 * Math.max(high, tall) && Math.min(b.z1, z1) - Math.max(b.z0, z0) > 0.5 * high && high < 1.8 * tall;
    });
    if (row) row.push(b); else out.push([b]);
  }
  return out;
}

/** The triangles [{ mat, t }, ...] that face the way `n` near the box of some points, as they look from there: [{ mat, a, b, c, area }, ...] with corners (s, z, d). */
function seen(tris, points, n) {
  const box = boxOf(points, n), wide = Math.max(1, 0.4 * (box.s1 - box.s0)), tall = Math.max(1, 5 * (box.z1 - box.z0)), out = [];
  const [x0, x1] = ends(points.map(p => p[0])), [z0, z1] = ends(points.map(p => p[2]));
  for (const { mat, t } of tris) {
    if (Math.max(t[0][1], t[1][1], t[2][1]) < box.z0 - tall || Math.min(t[0][1], t[1][1], t[2][1]) > box.z1 + tall) continue;
    if (Math.max(t[0][0], t[1][0], t[2][0]) < x0 - wide || Math.min(t[0][0], t[1][0], t[2][0]) > x1 + wide || Math.max(t[0][2], t[1][2], t[2][2]) < z0 - wide || Math.min(t[0][2], t[1][2], t[2][2]) > z1 + wide) continue;
    const [a, b, c] = t.map(p => [along(p, n), p[1], dot(p, n)]), area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
    if (area > 1e-9 && Math.max(a[2], b[2], c[2]) > box.d0 - REACH && Math.min(a[2], b[2], c[2]) < box.d1 + COVER) out.push({ mat, a, b, c, area });
  }
  return out;
}
/** What is first behind (s, z) from the depth `front` on, and the material of a thing close before it: { d, mat, over }. */
export function look(view, s, z, front) {
  let d = null, mat = '', over = null;
  for (const o of view) {
    const { a, b, c, area } = o, u = ((s - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (z - a[1])) / area, v = ((b[0] - a[0]) * (z - a[1]) - (s - a[0]) * (b[1] - a[1])) / area;
    if (u < -1e-4 || v < -1e-4 || u + v > 1.0001) continue;
    const e = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]);
    if (e > front + 0.004) { if (e < front + COVER) over = o.mat; } else if (e > front - REACH && (d === null || e > d)) { d = e; mat = o.mat; }
  }
  return { d, mat, over };
}

/** What a word stands on: { n, box, high, view, mid, mats, on, off, before }: the shares of its corners with something behind them, past the board, and covered. */
export function stand(word, tris) {
  let best = null;
  const points = word.flatMap(l => l.points);
  for (const way of [1, -1]) {
    const n = word[0].n.map(v => v * way), box = boxOf(points, n), view = seen(tris, points, n), hits = [];
    for (const l of word) {
      const b = boxOf(l.points, n), corners = new Map(l.points.map(p => [`${Math.round(along(p, n) * 200)},${Math.round(p[1] * 200)}`, p]));
      // a hair towards the letter's middle, so that a corner on a seam of the board is not beside it
      for (const p of corners.values()) hits.push(look(view, along(p, n) * 0.99 + (b.s0 + b.s1) * 0.005, p[1] * 0.99 + (b.z0 + b.z1) * 0.005, b.d1));
    }
    const met = hits.filter(h => h.d !== null), good = met.filter(h => !h.over).length;
    if (best && good <= best.good) continue;
    const mid = met.map(h => h.d).sort((a, b) => a - b)[met.length >> 1], share = f => hits.filter(f).length / hits.length;
    const mats = new Set(met.map(h => h.mat).filter((m, _, all) => all.filter(x => x === m).length >= PART * hits.length));
    best = { n, box, view, good, mid, mats, near: Math.max(...met.map(h => h.d).filter(d => Math.abs(d - mid) <= FLUSH)), high: Math.max(...word.map(l => l.z1 - l.z0)), on: met.length / hits.length, off: share(h => h.d === null || Math.abs(h.d - mid) > FLUSH), before: share(h => h.over && !isWord(h.over)), by: hits.find(h => h.over && !isWord(h.over))?.over };
  }
  return best;
}

/** How far the board of a word goes: { s0, s1, z0, z1 }, looked for from the word's middle out, on five lines each way. */
function room({ view, mid, mats, box, high }, { s0, s1, z0, z1 }) {
  const on = (s, z) => { const h = look(view, s, z, box.d1); return h.d !== null && Math.abs(h.d - mid) <= FLUSH && mats.has(h.mat); };
  const walk = (from, way, far, at) => {
    let last = from;
    for (let v = from; Math.abs(v - from) <= far; v += way * STEP) { if (at(v)) last = v; else if (Math.abs(v - last) > JOINT) return last; }
    return from + way * far;
  };
  const s = (s0 + s1) / 2, z = (z0 + z1) / 2, lines = [0.05, 0.275, 0.5, 0.725, 0.95], wide = (s1 - s0) / 2 + Math.max(1.5 * high, 0.3 * (s1 - s0)), tall = (z1 - z0) / 2 + 4.5 * high;
  const ups = lines.map(k => z0 + (z1 - z0) * k), ways = lines.map(k => s0 + (s1 - s0) * k);
  return {
    s0: Math.max(...ups.map(y => walk(s, -1, wide, v => on(v, y)))), s1: Math.min(...ups.map(y => walk(s, 1, wide, v => on(v, y)))),
    z0: Math.max(...ways.map(x => walk(z, -1, tall, v => on(x, v)))), z1: Math.min(...ways.map(x => walk(z, 1, tall, v => on(x, v)))),
  };
}

/** The size and the shortest move that give a block its margin: [{ s0, s1, z0, z1, high, face }, ...] -> { k, s, z }, or null without room. */
export function placed(rows) {
  const s0 = Math.min(...rows.map(r => r.s0)), s1 = Math.max(...rows.map(r => r.s1)), z0 = Math.min(...rows.map(r => r.z0)), z1 = Math.max(...rows.map(r => r.z1)), cs = (s0 + s1) / 2, cz = (z0 + z1) / 2;
  const at = k => {
    let [a, b, c, d] = [-Infinity, Infinity, -Infinity, Infinity];
    for (const r of rows) {
      const f = r.face, tall = f.z1 - f.z0, wall = tall > WALL[0] * (z1 - z0) * k && f.s1 - f.s0 > WALL[1] * (s1 - s0) * k, gap = wall ? MARGIN * r.high * k : Math.min(MARGIN * tall, r.high * k / 2);
      a = Math.max(a, f.s0 + gap - (cs + (r.s0 - cs) * k)); b = Math.min(b, f.s1 - gap - (cs + (r.s1 - cs) * k));
      c = Math.max(c, f.z0 + gap - (cz + (r.z0 - cz) * k)); d = Math.min(d, f.z1 - gap - (cz + (r.z1 - cz) * k));
    }
    return a > b + 1e-6 || c > d + 1e-6 ? null : { k, s: Math.min(Math.max(0, a), b), z: Math.min(Math.max(0, c), d), cs, cz };
  };
  let best = at(1); if (best) return best;
  for (let low = 0.05, high = 1, i = 0; i < 12; i++) { const k = (low + high) / 2, got = at(k); if (got) { best = got; low = k; } else high = k; }
  return best;
}

/** The boxes that stand over one another with less than 1.2 lines between them, or in one line with less than two letters' height between them, as lists. */
export function blocks(rows) {
  const out = [];
  for (const r of rows) {
    const mine = [r];
    for (const other of [...out]) if (other.some(o => {
      const tall = Math.min(r.z1 - r.z0, o.z1 - o.z0), aside = Math.max(r.s0, o.s0) - Math.min(r.s1, o.s1), over = Math.max(r.z0, o.z0) - Math.min(r.z1, o.z1);
      return (aside < 0 && over < 1.2 * tall) || (aside < 2 * tall && over < -0.7 * tall);
    })) { mine.push(...other); out.splice(out.indexOf(other), 1); }
    out.push(mine);
  }
  return out;
}

/**
 * Fits the blocks for which `wanted({ mat, at })` holds, among the words in the triangles [{ mat, t: [a, b, c] }, ...] of a tile, to their boards; the corners are moved in place.
 * { all, did, wrong }: every word, the blocks that moved ({ mat, at, k, s, z, points }) and the words that are still past their board or covered.
 */
export function fit(tris, wanted) {
  const all = [], did = [], wrong = [];
  for (const [mat, list] of Map.groupBy(tris.filter(o => isWord(o.mat)), o => o.mat)) {
    const rest = tris.filter(o => o.mat !== mat), loose = pieces(list.map(o => o.t)), rows = words(loose.map(letter).filter(Boolean)).map(word => {
      const on = stand(word, rest), { s0, s1, z0, z1, d1 } = on.box, s = (s0 + s1) / 2;
      return { mat, word, ...on, s0, s1, z0, z1, at: [s * on.n[2] + d1 * on.n[0], (z0 + z1) / 2, d1 * on.n[2] - s * on.n[0]] };
    });
    all.push(...rows);
    // words on one board: near each other, the same way and the same depth
    const boards = [];
    for (const r of rows) if (r.on > 0.5) {
      const mine = boards.filter(b => b.some(o => dot(o.n, r.n) > 0.9995 && Math.abs(dot(sub(o.at, r.at), r.n) - (o.box.d1 - o.mid) + (r.box.d1 - r.mid)) < FLUSH && Math.hypot(...sub(o.at, r.at)) < 12));
      boards.push([r, ...mine.flat()]); for (const b of mine) boards.splice(boards.indexOf(b), 1);
    }
    const gone = new Set(); // corners that have moved with a block
    // one direction for a board, and all that was measured of its words again in it: this far from the origin a hair of a turn is centimetres
    const turned = (r, n) => { if (dot(r.n, n) < 1) { const word = r.word.map(l => ({ ...l, n, ...boxOf(l.points, n) })), on = stand(word, rest); Object.assign(r, { word, ...on, s0: on.box.s0, s1: on.box.s1, z0: on.box.z0, z1: on.box.z1 }); } return r; };
    for (const block of boards.map(b => b.map(r => turned(r, b[0].n))).flatMap(blocks)) {
      if (!block.some(r => r.word.length > 2 && wanted(r))) continue;
      // with them goes what lies between them and is no letter by itself: the dot of an i, a full stop
      const own = new Set(block.flatMap(r => r.word.flatMap(l => l.points))), n = block[0].n, around = boxOf([...own], n), near = 0.25 * Math.max(...block.map(r => r.high));
      for (const piece of loose) { const q = boxOf(piece.flat(), n); if (q.s0 > around.s0 - near && q.s1 < around.s1 + near && q.z0 > around.z0 - near && q.z1 < around.z1 + near && q.d0 > around.d0 - 0.02 && q.d1 < around.d1 + 0.02) for (const p of piece.flat()) own.add(p); }
      for (const p of own) if (gone.has(p)) own.delete(p); else gone.add(p);
      let size = 1, s = 0, z = 0;
      for (let turn = 0; turn < 3; turn++) { // the free room is another one where the block has moved to
        const got = placed(block.map(r => ({ ...r, face: room(r, r) })));
        if (!got) { size = 0; break; }
        if (got.k > 0.999 && Math.abs(got.s) < 0.003 && Math.abs(got.z) < 0.003) break;
        size *= got.k; s += got.s; z += got.z;
        const a = v => got.cs + (v - got.cs) * got.k + got.s, b = v => got.cz + (v - got.cz) * got.k + got.z;
        for (const p of own) { const from = along(p, n), to = a(from) - from; p[0] += to * n[2]; p[2] -= to * n[0]; p[1] = b(p[1]); }
        for (const r of block) Object.assign(r, { s0: a(r.s0), s1: a(r.s1), z0: b(r.z0), z1: b(r.z1), high: r.high * got.k });
      }
      const main = block.reduce((p, q) => q.word.length > p.word.length ? q : p);
      if (size < LEAST) wrong.push({ ...main, why: 'has no room on its board' });
      else if (size < 1 || s || z) did.push({ mat, at: main.at, letters: block.reduce((m, r) => m + r.word.length, 0), k: size, s, z, points: [...own] });
    }
    for (const r of rows) if (r.word.length > 2 && r.on > 0.5) {
      const now = stand(r.word.map(l => ({ ...l, ...boxOf(l.points, l.n) })), rest);
      if (now.off > PAST) wrong.push({ ...r, why: 'runs past its board' }); else if (now.before > PAST) wrong.push({ ...r, why: `is covered by ${now.by}` });
    }
  }
  return { all, did, wrong };
}
