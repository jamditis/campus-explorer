// The small map drawn from lines (viewer/map-campus.json, map-bloomfield.json): streets, footprints, water, tracks and signs
// on a round map that turns with the view. What is too small to read at a scale is left out there, not shrunk. Canvas 2D
// only, no three. hud.js loads it when the map first shows.
import { NORTH_PX } from './hud-math.js';
import { roundDistance } from './nav-math.js';
import { COLOURS, drawnSpan, mapView, turnOf, atRim, inRound, wallAway, pieceAway, boxOf, boxAway, outlines, room, iconOf } from './map-math.js';

const UNIT = 4, CELL = 240; // steps in a metre in the files; metres of a square of lines that are drawn or skipped together
const FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
/** How far down the map the visitor stands, as a share of its height: low on a map that turns, for more of what lies ahead. */
export const STAND = { turning: 0.64, still: 0.5 };
const AT_WALL = 8, ON_STREET = 25; // metres from a building's wall and from the middle of a street that a walker is still at it
// The least width of a street on the map, in CSS pixels, by its kind (freeway, main, through, side, service): near, far.
const THIN = [[5, 4], [5, 3.4], [4, 2.6], [3, 1.1], [1.8, 0]];

// Small pictures in a box of 16, drawn for this map.
const GLYPH = {
  train: 'M4.5 3h7a1.5 1.5 0 0 1 1.5 1.5v5A1.5 1.5 0 0 1 11.5 11h-7A1.5 1.5 0 0 1 3 9.5v-5A1.5 1.5 0 0 1 4.5 3ZM4.6 4.8v2.6h6.8V4.8ZM5 11.6 3.4 14h1.7l1.2-2.4ZM11 11.6l1.6 2.4h-1.7l-1.2-2.4Z',
  book: 'M2 4c2.2-.8 4.2-.6 5.5.5v8.4C6 11.9 4.1 11.700 2 12.300ZM14 4c-2.200-.8-4.200-.6-5.500.5v8.400c1.500-1 3.400-1.200 5.500-.6Z',
  stage: 'M3 3c3.200 1 6.800 1 10 0v5.500c0 3-2.200 5-5 5s-5-2-5-5ZM5 6.200v1.500h2V6.200ZM9 6.200v1.500h2V6.200ZM5.200 9.300c1 2.300 4.600 2.300 5.600 0Z',
  church: 'M7.200 1.500h1.600v1.700h1.700v1.600H8.800V6.300L13 9.500V14H9.500v-2.500a1.500 1.500 0 0 0-3 0V14H3V9.500L7.200 6.300V4.800H5.500V3.200h1.700Z',
  school: 'M8 3 15 6.300 8 9.600 1 6.300ZM4 8.900l4 1.900 4-1.900v2.600c-1 1.100-2.400 1.700-4 1.700s-3-.6-4-1.700ZM13.300 7.900l1-.5v4.300h-1Z',
  park: 'M8 1.500c1.800 0 3 1.200 3.100 2.700 1.400.4 2.300 1.500 2.300 2.900 0 1.800-1.400 3-3.200 3H8.800V14H7.200v-3.900H5.800c-1.800 0-3.200-1.200-3.200-3 0-1.400.9-2.500 2.300-2.900C5 2.700 6.200 1.500 8 1.500Z',
  ball: 'M8 2a6 6 0 1 0 .01 0ZM7.300 3.700v8.600a10 10 0 0 0 0-8.600ZM10.500 4.600a7 7 0 0 0 0 6.800 5 5 0 0 0 0-6.800Z',
  food: 'M3.500 2h1v4h.8V2h1v4h.8V2h1v4.500c0 1-.7 1.700-1.500 2V14H5V8.500c-.8-.3-1.500-1-1.500-2ZM10 2c1.900.5 2.700 2.500 2.700 4.500S12 9 11.700 9v5H10Z',
};

/** Points of a line of a file in metres. */
function points(line) {
  const out = []; let x = 0, z = 0;
  for (let i = 0; i < line.length; i += 2) { x += line[i]; z += line[i + 1]; out.push([x / UNIT, z / UNIT]); }
  return out;
}
const trace = (path, pts, close) => { pts.forEach(([x, z], i) => (i ? path.lineTo(x, z) : path.moveTo(x, z))); if (close) path.closePath(); };

/** The lines of a place, by square, ready to draw. `turn()`: waited for before each line, so that the page draws pictures meanwhile. */
async function index(data, turn) {
  const cells = new Map(), streets = [], halls = []; // halls: the outlines of the public buildings and the named ones
  const cellOf = pts => {
    const x = pts.reduce((s, p) => s + p[0], 0) / pts.length, z = pts.reduce((s, p) => s + p[1], 0) / pts.length, key = `${Math.floor(x / CELL)} ${Math.floor(z / CELL)}`;
    let c = cells.get(key);
    if (!c) cells.set(key, c = { box: [Infinity, Infinity, -Infinity, -Infinity], layers: new Map() });
    for (const [px, pz] of pts) { c.box[0] = Math.min(c.box[0], px); c.box[1] = Math.min(c.box[1], pz); c.box[2] = Math.max(c.box[2], px); c.box[3] = Math.max(c.box[3], pz); }
    return c;
  };
  const layer = (cell, name) => { let p = cell.layers.get(name); if (!p) cell.layers.set(name, p = new Path2D()); return p; };
  const add = (name, pts, close) => trace(layer(cellOf(pts), name), pts, close);
  for (const [kind, rings] of data.green) { await turn(); const all = rings.map(points), c = cellOf(all[0]); for (const r of all) trace(layer(c, `green${kind}`), r, true); }
  for (const rings of data.water) { await turn(); const all = rings.map(points), c = cellOf(all[0]); for (const r of all) trace(layer(c, 'water'), r, true); }
  const widths = new Map(); // of each kind of street in a square: the widest, so one stroke draws them
  for (const [level, wide, name, line] of data.roads) {
    await turn();
    const pts = points(line), step = Math.round(wide / 3) * 3 || 3, key = `road${level}:${step}`;
    add(key, pts); widths.set(key, { level, wide: step });
    if (name) streets.push({ level, name, pts });
  }
  for (const line of data.walks) { await turn(); add('walk', points(line)); }
  for (const line of data.rail) { await turn(); add('rail', points(line)); }
  for (const [own, area, line] of data.buildings) { await turn(); const ring = points(line); add(own ? 'own' : area > 420 ? 'large' : 'small', ring, true); if (own) halls.push(ring); }
  const food = data.food.map(([x, z]) => ({ icon: 'food', p: { x, z, r: 0 } })); // shops have no place of their own in the list, only in the search
  const ground = new Path2D(); for (const ring of data.ground) trace(ground, points(ring), true);
  return { cells: [...cells.values()], ground, streets, halls, food, roads: [...widths].sort((a, b) => b[1].level - a[1].level || a[1].wide - b[1].wide) };
}

const SHORT = [[/^Susan A\. /, ''], [/^Alexander /, ''], [/^Francis A\. /, ''], [/^Irvin D\. /, ''], [/^Montclair State University /, ''], [/ & Learning Center$/, ''], [/^Harry A\. /, ''], [/ School of Business$/, ' School'], [/^Bloomfield (?=Presb|Public|Fire|College G)/, ''], [/ Athletic Center$/, ' Center'], [/^Student Recreation Center$/, 'Recreation Center'], [/^College of Communication and Media$/, 'CCOM']];
/** A street's name without its side of the town and with its kind cut short. */
const shortStreet = name => name.replace(/ Avenue$/, ' Ave').replace(/ Street$/, ' St').replace(/ Road$/, ' Rd').replace(/ Place$/, ' Pl').replace(/ Drive$/, ' Dr').replace(/^(North|South) /, '');
const shortName = p => (p.name.length > 16 && p.tags?.short_name) || SHORT.reduce((n, [a, b]) => n.replace(a, b), p.name);

/** The small map of a place from its file's `data`, read a little after each `turn()`. */
export async function createSmallMap(data, turn = async () => {}) {
  const D = await index(data, turn), glyphs = Object.fromEntries(Object.entries(GLYPH).map(([k, d]) => [k, new Path2D(d)]));

  /**
   * Draws into `ctx`. `at` [x, z]: the visitor; `away`: metres of the eye from what it looks at (orbit) or from the ground
   * (fly); `heading`: radians from the map's north, clockwise; `still`: north stays up; `px`: canvas pixels for a CSS pixel;
   * `street` and `hall`: the street and the building (one of `places`) that a walker is at; `patch` { x, z, r, glow }: a warm
   * patch of r metres, glow 0 to 1. Returns the view, with `signs`: the pictures on it, { p, u, v }.
   */
  function draw(ctx, { night, mode, at, away, heading, still, px, places, way = null, street = '', hall = null, patch = null }) {
    const C = night ? COLOURS.night : COLOURS.day, W = ctx.canvas.width, H = ctx.canvas.height, css = W / px;
    const span = drawnSpan(mode, away) * css / 200, mpp = span / css; // things have one size on every screen: a smaller map shows less
    const view = mapView({ x: at[0], z: at[1], span, w: W, h: H, turn: turnOf(heading, still), ay: still ? STAND.still : STAND.turning });
    const { k } = view, [bx0, bz0, bx1, bz1] = view.bounds, near = mpp < 2, far = mpp > 2.8;
    const cells = D.cells.filter(({ box: b }) => b[0] < bx1 + 15 && b[2] > bx0 - 15 && b[1] < bz1 + 15 && b[3] > bz0 - 15);
    const m = w => w * px / k; // CSS pixels as metres
    const world = () => ctx.setTransform(...view.matrix), flat = () => ctx.setTransform(1, 0, 0, 1, 0, 0);
    const fill = (layer, colour) => { ctx.fillStyle = colour; for (const c of cells) { const p = c.layers.get(layer); if (p) ctx.fill(p, 'evenodd'); } };
    const line = (layer, colour, wide) => { ctx.strokeStyle = colour; ctx.lineWidth = wide; for (const c of cells) { const p = c.layers.get(layer); if (p) ctx.stroke(p); } };

    flat(); ctx.globalAlpha = 1; ctx.fillStyle = C.ground; ctx.fillRect(0, 0, W, H);
    world(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.fillStyle = C.campus; ctx.fill(D.ground);
    for (const i of [0, 1, 2]) fill(`green${i}`, C.green[i]);
    fill('water', C.water);

    // walks, then streets from the smallest kind to the largest
    if (!far) {
      if (C.walkEdge && near) line('walk', C.walkEdge, Math.max(2.2, m(1.6)) + m(1.2));
      line('walk', C.walk, near ? Math.max(2.2, m(1.6)) : m(0.9));
    }
    const wide = ({ level, wide: w }) => Math.max(w, m(THIN[level][far ? 1 : 0] * (near ? 1 : 0.8)));
    const roads = D.roads.filter(([, r]) => !(far && THIN[r.level][1] === 0));
    for (const [key, r] of roads) line(key, C.edge, wide(r) + m(far ? 1 : 1.8));
    for (const [key, r] of roads) line(key, r.level < 2 ? C.main : C.road, wide(r));

    // the railway: a line with sleepers, wherever it is seen
    line('rail', C.rail, m(far ? 1.6 : 2));
    ctx.lineCap = 'butt'; ctx.setLineDash([m(1.2), m(4.5)]); line('rail', C.rail, m(far ? 4.6 : 6)); ctx.setLineDash([]); ctx.lineCap = 'round';

    // buildings: the houses go first when the map shows more ground
    if (!far) fill('small', C.other);
    fill('large', C.other); fill('own', C.own);

    flat();
    if (patch) warm(ctx, patch, view, C);
    if (way) route(ctx, way, view, px);
    return { ...view, signs: signs(ctx, { C, view, px, places, near, far, at, still, street, hall }) };
  }

  /** The warm patch: over the ground and the buildings, under the route, the pictures and the names. */
  function warm(ctx, { x, z, r, glow }, view, C) {
    const [u, v] = view.to(x, z), wide = r * view.k, g = ctx.createRadialGradient(u, v, 0, u, v, wide);
    for (const [at, a] of [[0, 1], [0.55, 0.72], [1, 0]]) g.addColorStop(at, `rgba(${C.warm},${a})`);
    ctx.globalAlpha = glow; ctx.fillStyle = g; ctx.beginPath(); ctx.arc(u, v, wide, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
  }

  /** The walking route still ahead, and a dot where it ends: at the rim on the way to it when that lies outside. */
  function route(ctx, way, view, px) {
    ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.beginPath(); way.forEach((p, i) => ctx[i ? 'lineTo' : 'moveTo'](...view.to(p[0], p[1])));
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 6.5 * px; ctx.stroke(); ctx.strokeStyle = '#1868e8'; ctx.lineWidth = 4 * px; ctx.stroke();
    const e = atRim(view.to(way.at(-1)[0], way.at(-1)[1]), view, 9 * px);
    ctx.beginPath(); ctx.arc(e.u, e.v, 5 * px, 0, 7); ctx.fillStyle = '#1868e8'; ctx.fill(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 2 * px; ctx.stroke();
  }

  /** Small pictures and the two names a walker needs; what matters most takes its room first. */
  function signs(ctx, { C, view, px, places, near, far, at, still, street, hall }) {
    const { w: W, h: H, ox, oy } = view, edge = 11 * px, held = room([[ox - 10 * px, oy - 10 * px, ox + 10 * px, oy + 10 * px]]), drawn = [];
    const foot = street ? footLine(ctx, shortStreet(street), W, H, oy + (still ? 0 : 18 * px), px) : null;
    if (foot) held.take([W / 2 - foot.half, foot.y - 8 * px, W / 2 + foot.half, foot.y + 8 * px]);
    { // north, on the rim
      const c = W / 2, d = c - NORTH_PX * px, u = c + Math.sin(view.turn) * d, v = c - Math.cos(view.turn) * d;
      held.take([u - 8 * px, v - 8 * px, u + 8 * px, v + 8 * px]); ctx.beginPath(); ctx.arc(u, v, 7.5 * px, 0, 7); ctx.fillStyle = C.halo; ctx.fill(); text(ctx, 'N', u, v + 0.5 * px, 10, C, px, 800);
    }
    const list = [...places.map(p => ({ p, icon: iconOf(p) })), ...D.food].map(({ p, icon }) => ({ p, icon, d: Math.hypot(p.x - at[0], p.z - at[1]), uv: view.to(p.x, p.z) }));

    // the nearest station, at the rim with an arrow and its distance when it lies outside
    list.filter(o => o.icon === 'train').sort((a, b) => a.d - b.d).forEach((o, i) => {
      const e = atRim(o.uv, view, 17 * px);
      if (e.out && i) return;
      if (!held.take([e.u - edge, e.v - edge, e.u + edge, e.v + edge])) return;
      if (e.out) pointer(ctx, e, 9 * px, C); badge(ctx, 'train', e.u, e.v, 8.5 * px, C); drawn.push({ p: o.p, u: e.u, v: e.v });
      const u = e.u + (e.u > W / 2 ? -33 : 33) * px, box = [u - 20 * px, e.v - 7 * px, u + 20 * px, e.v + 7 * px];
      if (e.out && inRound(box, view, 2 * px) && held.take(box)) text(ctx, roundDistance(o.d), u, e.v, 10, C, px, 700);
    });
    // the building a walker is at: its name on it, in place of its picture
    const named = hall && words(ctx, shortName(hall), view.to(hall.x, hall.z), C, px, held, view);
    const icons = list.filter(o => o.icon && o.icon !== 'train' && !(named && o.p === hall) && !atRim(o.uv, view, edge).out).sort((a, b) => far ? b.p.r - a.p.r : a.d - b.d);
    let left = far ? 7 : 9; const seen = {}; // two of a kind at most: ten balls say less than two
    for (const o of icons) {
      if (!left) break;
      if ((seen[o.icon] ?? 0) > 1) continue;
      const r = (far ? 7 : 8) * px;
      if (held.take([o.uv[0] - r, o.uv[1] - r, o.uv[0] + r, o.uv[1] + r])) { badge(ctx, o.icon, ...o.uv, r, C); drawn.push({ p: o.p, u: o.uv[0], v: o.uv[1] }); left--; seen[o.icon] = (seen[o.icon] ?? 0) + 1; }
    }
    if (foot) text(ctx, foot.name, W / 2, foot.y, 10.5, C, px, 700);
    return drawn;
  }
  /** Where the walker's street is named: as low as the circle is wide enough for it, or null when that is over `top`. */
  function footLine(ctx, name, W, H, top, px) {
    setFont(ctx, 10.5, px, 700);
    const half = ctx.measureText(name).width / 2 + 4 * px, r = Math.min(W, H) / 2;
    if (half >= r) return null;
    const y = Math.min(H - 21 * px, H / 2 + Math.sqrt(r * r - half * half) - 7 * px);
    return y < top ? null : { name, half, y };
  }

  const setFont = (ctx, size, px, weight) => { ctx.font = `${weight} ${size * px}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round'; };
  function text(ctx, words, u, v, size, C, px, weight = 600) {
    setFont(ctx, size, px, weight); ctx.strokeStyle = C.halo; ctx.lineWidth = 3.4 * px; ctx.strokeText(words, u, v); ctx.fillStyle = C.text; ctx.fillText(words, u, v);
  }
  /** A name on its building, in two lines when it is long, moved a little where that gives it room. Gives whether it had room. */
  function words(ctx, name, [u, v], C, px, held, view) {
    const size = 10.5, high = size * 1.12 * px; setFont(ctx, size, px, 600);
    let lines = [name];
    if (name.length > 13 && name.includes(' ')) {
      const parts = name.split(' '); let best = Infinity;
      for (let i = 1; i < parts.length; i++) { const two = [parts.slice(0, i).join(' '), parts.slice(i).join(' ')], w = Math.max(...two.map(t => t.length)); if (w < best) { best = w; lines = two; } }
    }
    const wide = Math.max(...lines.map(t => ctx.measureText(t).width)) / 2 + 2 * px, tall = lines.length * high / 2 + px;
    for (const [dx, dy] of [[0, 0], [0, -14], [0, 14], [-18, 0], [18, 0], [0, -26], [-18, -14], [18, -14]]) {
      const x = u + dx * px, y = v + dy * px, box = [x - wide, y - tall, x + wide, y + tall];
      if (!inRound(box, view, 4 * px) || !held.take(box)) continue;
      lines.forEach((t, i) => text(ctx, t, x, y + (i - (lines.length - 1) / 2) * high, size, C, px));
      return true;
    }
    return false;
  }
  function badge(ctx, icon, u, v, r, C) {
    ctx.beginPath(); ctx.arc(u, v, r + 1.2 * r / 8, 0, 7); ctx.fillStyle = C.halo; ctx.fill();
    ctx.beginPath(); ctx.arc(u, v, r, 0, 7); ctx.fillStyle = C.icon; ctx.fill();
    ctx.save(); ctx.translate(u, v); ctx.scale(r / 10.5, r / 10.5); ctx.translate(-8, -8); ctx.fillStyle = C.iconInk ?? '#fff'; ctx.fill(glyphs[icon], 'evenodd'); ctx.restore();
  }
  function pointer(ctx, { u, v, angle }, r, C) {
    ctx.save(); ctx.translate(u, v); ctx.rotate(angle); ctx.beginPath(); ctx.moveTo(r + 5.5 * r / 9, 0); ctx.lineTo(r * 0.55, -r * 0.8); ctx.lineTo(r * 0.55, r * 0.8); ctx.closePath();
    ctx.fillStyle = C.icon; ctx.strokeStyle = C.halo; ctx.lineWidth = 2 * r / 9; ctx.stroke(); ctx.fill(); ctx.restore();
  }

  /** The named street that (x, z) is on or beside, or ''. */
  function streetAt(x, z) {
    let best = ON_STREET, name = '';
    for (const s of D.streets) for (let i = 1; i < s.pts.length; i++) { const d = pieceAway(s.pts[i - 1], s.pts[i], x, z); if (d < best) { best = d; name = s.name; } }
    return name;
  }
  /** The building that (x, z) is in or at the wall of, one of `places`, or null. */
  let of = null, known = [];
  function hallAt(places, x, z) {
    if (of !== places) { of = places; known = outlines(places.filter(p => !['station', 'parking', 'intersection'].includes(p.kind)), D.halls).map(f => ({ ...f, box: boxOf(f.ring) })); }
    let best = AT_WALL, hall = null;
    for (const { p, ring, box } of known) { if (boxAway(box, x, z) >= best) continue; const d = wallAway(ring, x, z); if (d < best) { best = d; hall = p; } }
    return hall;
  }
  return { draw, streetAt, hallAt };
}
