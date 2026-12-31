// The small map drawn from lines (viewer/map.json): streets, footprints, water, tracks, trees and names, in one of three
// styles (STYLES). What is too small to read at a scale is left out there, not shrunk. Canvas 2D only, no three.
import { drawnSpan, mapView, atRim, room, iconOf } from './map-math.js';

const UNIT = 4, CELL = 240; // steps in a metre in map.json; metres of a square of lines that are drawn or skipped together
const FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';

// Each style has colours of its own for day and for night, chosen one by one. No red: that is the visitor's arrow.
export const STYLES = {
  street: { // a street map: white streets with an edge, grey blocks, names
    names: true, icons: ['train'], casing: 0.9, outline: true, trees: false, walks: true,
    day: { ground: '#f1eee6', campus: '#e9e3d3', green: ['#d3e3bf', '#c1d8ae', '#c6dfc4'], water: '#9ccbe6', road: '#ffffff', main: '#ffd672', edge: '#a0988a', walk: '#ffffff', walkEdge: '#c4bba8', rail: '#6f757e', other: '#d3ccbd', otherEdge: '#b5ad9c', own: '#978b76', ownEdge: '#665c4b', text: '#23262b', halo: '#f8f6f0', icon: '#1f5f8b', cone: 'rgba(179,40,45,.22)' },
    night: { ground: '#1c232c', campus: '#252e39', green: ['#24453a', '#1f3b33', '#2a5347'], water: '#2a6690', road: '#76849a', main: '#b7a467', edge: '#10151b', walk: '#5f6d82', walkEdge: '#1b2129', rail: '#b4bdca', other: '#3b4757', otherEdge: '#4d5b6e', own: '#7f8b9c', ownEdge: '#a9b4c4', text: '#f2f4f7', halo: '#11151a', icon: '#8cc7ee', iconInk: '#10202c', cone: 'rgba(255,120,120,.3)' },
  },
  picture: { // a painted plan: lawns, trees, raised blocks and small pictures for the known places
    names: false, icons: ['train', 'book', 'church', 'care', 'stage', 'ball', 'food', 'museum', 'parking'], casing: 0, outline: false, trees: true, walks: true, shade: true,
    day: { ground: '#d2ddb8', campus: '#cddab0', green: ['#b5d08f', '#9abd79', '#a3cc92'], water: '#86c3dd', road: '#fffaf0', main: '#f6c44f', walk: '#fbf4e1', rail: '#857c70', other: '#efe3cf', own: '#b98549', shade: 'rgba(62,76,44,.5)', tree: '#7fa863', treeTop: '#96bc78', text: '#2a3322', halo: '#f1f5e4', icon: '#2b5d63', iconInk: '#ffffff', cone: 'rgba(179,40,45,.24)' },
    night: { ground: '#24334a', campus: '#2a3b55', green: ['#275052', '#20464a', '#2d5c5b'], water: '#3a83b0', road: '#7f90b3', main: '#c3b07c', walk: '#5f7194', rail: '#b3bccf', other: '#526287', own: '#b0a5c6', shade: 'rgba(8,13,26,.55)', tree: '#1b4547', treeTop: '#3a6b66', text: '#eef2fb', halo: '#18243a', icon: '#cfe3f4', iconInk: '#1b2940', cone: 'rgba(255,130,130,.3)' },
  },
  compass: { // a game's round map: dark, few tones, turned with the view, more of what lies ahead
    names: false, icons: ['train', 'book', 'stage', 'ball', 'food'], casing: 0, outline: false, trees: false, walks: true, round: true, turns: true, ahead: 0.64,
    day: { ground: '#3b4552', campus: '#434e5c', green: ['#48604f', '#40584a', '#4d6b57'], water: '#4d93bd', road: '#f3f1ea', main: '#ffd873', walk: '#a3adb9', rail: '#a5aebb', other: '#5b6777', own: '#93a3b7', text: '#ffffff', halo: '#1f262f', icon: '#ffffff', iconInk: '#26303b', cone: 'rgba(255,255,255,.26)', rim: '#f3f1ea' },
    night: { ground: '#141920', campus: '#1c242e', green: ['#1d3a2d', '#183226', '#234637'], water: '#2d6e99', road: '#c3ccd8', main: '#dcb455', walk: '#66727f', rail: '#8793a1', other: '#33404f', own: '#6f839c', text: '#ffffff', halo: '#0a0d11', icon: '#dfe7f0', iconInk: '#141920', cone: 'rgba(255,255,255,.2)', rim: '#8793a1' },
  },
};
// The least width of a street on the map, in CSS pixels, by its kind (freeway, main, through, side, service): near, far.
const THIN = [[5, 4], [5, 3.4], [4, 2.6], [3, 1.1], [1.8, 0]];

// Small pictures in a box of 16, drawn for this map.
const GLYPH = {
  train: 'M4.5 3h7a1.5 1.5 0 0 1 1.5 1.5v5A1.5 1.5 0 0 1 11.5 11h-7A1.5 1.5 0 0 1 3 9.5v-5A1.5 1.5 0 0 1 4.5 3ZM4.6 4.8v2.6h6.8V4.8ZM5 11.6 3.4 14h1.7l1.2-2.4ZM11 11.6l1.6 2.4h-1.7l-1.2-2.4Z',
  book: 'M2 4c2.2-.8 4.2-.6 5.5.5v8.4C6 11.9 4.1 11.700 2 12.300ZM14 4c-2.200-.8-4.200-.6-5.500.5v8.400c1.500-1 3.400-1.200 5.500-.6Z',
  church: 'M7.200 1.500h1.600v1.700h1.700v1.500H8.800v1.700L13 9.500V14H9.300v-2.800H6.700V14H3V9.500l4.200-3.100V4.700H5.500V3.200h1.700Z',
  care: 'M6.300 2.500h3.400v3.800h3.800v3.400H9.700v3.800H6.300V9.700H2.500V6.300h3.800Z',
  stage: 'M3 3c3.200 1 6.800 1 10 0v5.500c0 3-2.200 5-5 5s-5-2-5-5ZM5 6.200v1.500h2V6.200ZM9 6.200v1.500h2V6.200ZM5.200 9.300c1 2.300 4.600 2.300 5.600 0Z',
  ball: 'M8 2a6 6 0 1 0 .01 0ZM7.300 3.700v8.600a10 10 0 0 0 0-8.600ZM10.500 4.600a7 7 0 0 0 0 6.800 5 5 0 0 0 0-6.800Z',
  food: 'M3.500 2h1v4h.8V2h1v4h.8V2h1v4.500c0 1-.7 1.700-1.500 2V14H5V8.500c-.8-.3-1.500-1-1.500-2ZM10 2c1.900.5 2.700 2.500 2.700 4.500S12 9 11.700 9v5H10Z',
  museum: 'M8 2l6 3.300v1.200H2V5.300ZM3.200 7.500h1.800v4H3.200ZM7.100 7.500h1.800v4H7.100ZM11 7.500h1.800v4H11ZM2 12.300h12V14H2Z',
  parking: 'M4.500 2.500H9a3.500 3.500 0 0 1 0 7H6.800v4H4.500ZM6.800 4.600v2.800h2a1.400 1.400 0 0 0 0-2.800Z',
  home: 'M8 2.200 14 7.500h-1.700V13.500H9.400V9.800H6.600v3.700H3.700V7.500H2Z',
};

/** Points of a line of map.json in metres. */
function points(line) {
  const out = []; let x = 0, z = 0;
  for (let i = 0; i < line.length; i += 2) { x += line[i]; z += line[i + 1]; out.push([x / UNIT, z / UNIT]); }
  return out;
}
const trace = (path, pts, close) => { pts.forEach(([x, z], i) => (i ? path.lineTo(x, z) : path.moveTo(x, z))); if (close) path.closePath(); };

/** The lines of one place, by square, ready to draw. */
function index(data) {
  const cells = new Map(), streets = [];
  const cellOf = pts => {
    const x = pts.reduce((s, p) => s + p[0], 0) / pts.length, z = pts.reduce((s, p) => s + p[1], 0) / pts.length, key = `${Math.floor(x / CELL)} ${Math.floor(z / CELL)}`;
    let c = cells.get(key);
    if (!c) cells.set(key, c = { box: [Infinity, Infinity, -Infinity, -Infinity], layers: new Map(), trees: [] });
    for (const [px, pz] of pts) { c.box[0] = Math.min(c.box[0], px); c.box[1] = Math.min(c.box[1], pz); c.box[2] = Math.max(c.box[2], px); c.box[3] = Math.max(c.box[3], pz); }
    return c;
  };
  const layer = (cell, name) => { let p = cell.layers.get(name); if (!p) cell.layers.set(name, p = new Path2D()); return p; };
  const add = (name, pts, close) => trace(layer(cellOf(pts), name), pts, close);
  for (const [kind, rings] of data.green) { const all = rings.map(points), c = cellOf(all[0]); for (const r of all) trace(layer(c, `green${kind}`), r, true); }
  for (const rings of data.water) { const all = rings.map(points), c = cellOf(all[0]); for (const r of all) trace(layer(c, 'water'), r, true); }
  const widths = new Map(); // of each kind of street in a square: the widest, so one stroke draws them
  for (const [level, wide, name, line] of data.roads) {
    const pts = points(line), step = Math.round(wide / 3) * 3 || 3, key = `road${level}:${step}`;
    add(key, pts); widths.set(key, { level, wide: step });
    if (name) streets.push({ level, name, pts });
  }
  for (const line of data.walks) add('walk', points(line));
  for (const line of data.rail) add('rail', points(line));
  for (const [own, area, line] of data.buildings) add(own ? 'own' : area > 420 ? 'large' : 'small', points(line), true);
  for (let i = 0; i < data.trees.length; i += 3) cellOf([[data.trees[i], data.trees[i + 1]]]).trees.push(data.trees[i], data.trees[i + 1], data.trees[i + 2]);
  const ground = new Path2D(); for (const ring of data.ground) trace(ground, points(ring), true);
  return { cells: [...cells.values()], ground, streets, roads: [...widths].sort((a, b) => b[1].level - a[1].level || a[1].wide - b[1].wide) };
}

const SHORT = [[/^Susan A\. /, ''], [/^Alexander /, ''], [/^Francis A\. /, ''], [/^Irvin D\. /, ''], [/^Montclair State University /, ''], [/ & Learning Center$/, ''], [/^Harry A\. /, ''], [/ School of Business$/, ' School'], [/^Bloomfield (?=Presb|Public|Fire|College G)/, ''], [/ Athletic Center$/, ' Center'], [/^Student Recreation Center$/, 'Recreation Center'], [/^College of Communication and Media$/, 'CCOM']];
const shortName = p => (p.name.length > 16 && p.tags?.short_name) || SHORT.reduce((n, [a, b]) => n.replace(a, b), p.name);

/** The mark of a building with a room to go in: a cream outline and a warm light. `to(x, z)`: metres to pixels; `k`: pixels a metre. */
export function drawRoom(ctx, { ring, light }, to, k, px) {
  const [u, v] = to(...light), r = Math.max(5 * px, 5.5 * k), { width: W, height: H } = ctx.canvas;
  if (u < -r || v < -r || u > W + r || v > H + r) return;
  ctx.beginPath(); trace(ctx, ring.map(p => to(...p)), true); ctx.fillStyle = '#4a3a33'; ctx.fill();
  ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(40,33,24,.75)'; ctx.lineWidth = 4.2 * px; ctx.stroke(); ctx.strokeStyle = '#fbf1d8'; ctx.lineWidth = 2.1 * px; ctx.stroke();
  const g = ctx.createRadialGradient(u, v, 0, u, v, r); g.addColorStop(0, '#ffeebe'); g.addColorStop(0.4, 'rgba(255,206,112,.95)'); g.addColorStop(1, 'rgba(255,190,90,0)');
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(u, v, r, 0, 7); ctx.fill();
}

export function createDrawnMap(data) {
  const ready = {}, glyphs = Object.fromEntries(Object.entries(GLYPH).map(([k, d]) => [k, new Path2D(d)]));

  /**
   * Draws into `ctx`. `at` [x, z]: the visitor; `away`: metres of the eye from what it looks at (orbit) or from the ground
   * (fly); `heading`: radians from the map's north, clockwise; `px`: canvas pixels for a CSS pixel. Returns the view.
   */
  function draw(ctx, { style: name, night, place, mode, at, away, heading, px, places, rooms = [], way = null, street = null }) {
    const S = STYLES[name], C = night ? S.night : S.day, W = ctx.canvas.width, H = ctx.canvas.height, css = W / px;
    const D = ready[place] ??= index(data[place]);
    const span = drawnSpan(mode, away) * css / 200, mpp = span / css; // things have one size on every screen: a smaller map shows less
    const view = mapView({ x: at[0], z: at[1], span, w: W, h: H, turn: S.turns ? -heading : 0, ay: S.turns ? S.ahead : 0.5 });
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
    if (S.walks && !far) {
      if (C.walkEdge && near) line('walk', C.walkEdge, Math.max(2.2, m(1.6)) + m(1));
      line('walk', C.walk, near ? Math.max(2.2, m(1.6)) : m(0.9));
    }
    const wide = ({ level, wide: w }) => Math.max(w, m(THIN[level][far ? 1 : 0] * (near ? 1 : 0.8)));
    const roads = D.roads.filter(([, r]) => !(far && THIN[r.level][1] === 0));
    if (S.casing) for (const [key, r] of roads) if (!(far && r.level > 2)) line(key, C.edge, wide(r) + m(S.casing * 2));
    for (const [key, r] of roads) line(key, r.level < 2 ? C.main : C.road, wide(r));

    // the railway: a line with sleepers, wherever it is seen
    line('rail', C.rail, m(far ? 1.6 : 2));
    ctx.lineCap = 'butt'; ctx.setLineDash([m(1.2), m(4.5)]); line('rail', C.rail, m(far ? 4.6 : 6)); ctx.setLineDash([]); ctx.lineCap = 'round';

    // buildings: the houses go first when the map shows more ground
    const blocks = far ? ['large', 'own'] : ['small', 'large', 'own'], tone = l => (l === 'own' ? C.own : C.other);
    if (S.shade) { ctx.save(); const [dx, dy] = [m(near ? 2.2 : 1.1), m(near ? 2.6 : 1.3)]; ctx.translate(dx, dy); for (const l of blocks) fill(l, C.shade); ctx.restore(); }
    for (const l of blocks) { fill(l, tone(l)); if (S.outline && !(far && l !== 'own')) line(l, l === 'own' ? C.ownEdge : C.otherEdge, m(l === 'own' ? 1 : 0.6)); }
    if (S.trees && near) {
      for (const [colour, share] of [[C.tree, 1], [C.treeTop, 0.62]]) {
        ctx.fillStyle = colour; ctx.beginPath();
        for (const { trees: t } of cells) for (let i = 0; i < t.length; i += 3) {
          const r = Math.min(3.4, Math.max(1.4, t[i + 2] * 0.36)), o = r * (1 - share) * 0.7;
          ctx.moveTo(t[i] - o + r * share, t[i + 1] - o); ctx.arc(t[i] - o, t[i + 1] - o, r * share, 0, 7);
        }
        ctx.fill();
      }
    }

    // buildings with a room to go in: a cream outline and a warm light
    flat(); for (const r of rooms) drawRoom(ctx, r, view.to, k, px);

    flat();
    if (way) route(ctx, way, view, px, S);
    signs(ctx, { S, C, view, px, places, near, far, streets: D.streets, at, street });
    return view;
  }

  function route(ctx, way, view, px, S) {
    ctx.beginPath(); way.forEach((p, i) => ctx[i ? 'lineTo' : 'moveTo'](...view.to(p[0], p[1])));
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 6.5 * px; ctx.stroke(); ctx.strokeStyle = '#1868e8'; ctx.lineWidth = 4 * px; ctx.stroke();
    const e = atRim(view.to(way.at(-1)[0], way.at(-1)[1]), view, 9 * px, S.round);
    ctx.beginPath(); ctx.arc(e.u, e.v, 5 * px, 0, 7); ctx.fillStyle = '#1868e8'; ctx.fill(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 2 * px; ctx.stroke();
  }

  /** Names and small pictures; what the visitor needs first takes its room first. */
  function signs(ctx, { S, C, view, px, places, near, far, streets, at, street }) {
    const { w: W, h: H, ox, oy } = view, edge = 11 * px, held = room([[ox - 10 * px, oy - 10 * px, ox + 10 * px, oy + 10 * px]]);
    if (!S.round) held.take([W - 30 * px, 0, W, 30 * px]); // the close button
    const foot = S.turns && street ? footLine(ctx, short(street), W, H, oy, px) : null;
    if (S.turns) { // north, on the rim
      if (foot) held.take([W / 2 - foot.half, foot.y - 8 * px, W / 2 + foot.half, foot.y + 8 * px]);
      const c = W / 2, d = c - 9 * px, u = c + Math.sin(view.turn) * d, v = c - Math.cos(view.turn) * d;
      held.take([u - 8 * px, v - 8 * px, u + 8 * px, v + 8 * px]); ctx.beginPath(); ctx.arc(u, v, 7.5 * px, 0, 7); ctx.fillStyle = C.halo; ctx.fill(); text(ctx, 'N', u, v + 0.5 * px, 10, C, px, 800);
    }
    const list = places.map(p => ({ p, icon: iconOf(p), d: Math.hypot(p.x - at[0], p.z - at[1]), uv: view.to(p.x, p.z) })), inside = o => !atRim(o.uv, view, edge, S.round).out;

    // the nearest station, at the rim with an arrow when it lies outside
    const stations = list.filter(o => o.icon === 'train').sort((a, b) => a.d - b.d);
    stations.forEach((o, i) => {
      const e = atRim(o.uv, view, (S.round ? 17 : 13) * px, S.round);
      if (e.out && i) return;
      if (!held.take([e.u - edge, e.v - edge, e.u + edge, e.v + edge])) return;
      if (e.out) pointer(ctx, e, 9 * px, C); badge(ctx, 'train', e.u, e.v, 8.5 * px, C);
      const side = e.u > W / 2 ? -1 : 1;
      if (e.out && S.turns && held.take([e.u + side * 33 * px - 20 * px, e.v - 7 * px, e.u + side * 33 * px + 20 * px, e.v + 7 * px])) text(ctx, o.d > 950 ? `${(o.d / 1000).toFixed(1)} km` : `${Math.round(o.d / 10) * 10} m`, e.u + side * 33 * px, e.v, 10, C, px, 700);
    });
    const icons = list.filter(o => o.icon && o.icon !== 'train' && S.icons.includes(o.icon) && inside(o)).sort((a, b) => far ? b.p.r - a.p.r : a.d - b.d);
    let left = far ? 7 : 9; const seen = {}; // two of a kind at most: ten balls say less than two
    for (const o of icons) {
      if (!left) break;
      if ((seen[o.icon] ?? 0) > 1) continue;
      if (o.icon === 'parking' && !near) continue; // a map of the whole campus would be all P
      const r = (far ? 7 : 8) * px;
      if (held.take([o.uv[0] - r, o.uv[1] - r, o.uv[0] + r, o.uv[1] + r])) { badge(ctx, o.icon, ...o.uv, r, C); left--; seen[o.icon] = (seen[o.icon] ?? 0) + 1; }
    }
    if (S.names) {
      const named = list.filter(o => o.icon !== 'train' && o.p.kind !== 'parking' && inside(o) && (far ? o.p.r > 34 : true)).sort((a, b) => far ? b.p.r - a.p.r : a.d - b.d);
      let n = far ? 4 : 5;
      const along = () => { let s = far ? 2 : 3; for (const [name, spot] of lanes(streets.filter(r => r.level < (far ? 2 : 4)), view, px)) { if (!s) break; if (turned(ctx, name, spot, C, px, held)) s--; } };
      if (near) { n = 3; for (const o of named) { if (!n) break; if (words(ctx, shortName(o.p), o.uv, C, px, held, W, H)) n--; } along(); } else { along(); for (const o of named) { if (!n) break; if (words(ctx, shortName(o.p), o.uv, C, px, held, W, H)) n--; } }
    }
    if (foot) text(ctx, foot.name, W / 2, foot.y, 10.5, C, px, 700);
  }
  const short = name => name.replace(/ Avenue$/, ' Ave').replace(/ Street$/, ' St').replace(/ Road$/, ' Rd').replace(/ Place$/, ' Pl').replace(/ Drive$/, ' Dr').replace(/^(North|South) /, '');
  /** Where the visitor's street is named on the round map: as low as the circle is wide enough for it, or null when that is up at the arrow. */
  function footLine(ctx, name, W, H, oy, px) {
    setFont(ctx, 10.5, px, 700);
    const half = ctx.measureText(name).width / 2 + 4 * px, r = Math.min(W, H) / 2;
    if (half >= r) return null;
    const y = Math.min(H - 21 * px, H / 2 + Math.sqrt(r * r - half * half) - 7 * px);
    return y < oy + 18 * px ? null : { name, half, y };
  }

  const setFont = (ctx, size, px, weight) => { ctx.font = `${weight} ${size * px}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round'; };
  function text(ctx, words, u, v, size, C, px, weight = 600) {
    setFont(ctx, size, px, weight); ctx.strokeStyle = C.halo; ctx.lineWidth = 3.4 * px; ctx.strokeText(words, u, v); ctx.fillStyle = C.text; ctx.fillText(words, u, v);
  }
  /** A name over its building, in two lines when it is long. Gives whether it had room. */
  function words(ctx, name, [u, v], C, px, held, W, H) {
    const size = 10.5; setFont(ctx, size, px, 600);
    let lines = [name];
    if (name.length > 13 && name.includes(' ')) {
      const parts = name.split(' '); let best = null;
      for (let i = 1; i < parts.length; i++) { const two = [parts.slice(0, i).join(' '), parts.slice(i).join(' ')], w = Math.max(...two.map(t => t.length)); if (!best || w < best.w) best = { w, two }; }
      lines = best.two;
    }
    const wide = Math.max(...lines.map(t => ctx.measureText(t).width)), high = lines.length * size * 1.12 * px;
    if (wide > 92 * px) return false;
    const x = Math.min(W - wide / 2 - 5 * px, Math.max(wide / 2 + 5 * px, u)), y = Math.min(H - high / 2 - 4 * px, Math.max(high / 2 + 4 * px, v));
    if (Math.abs(x - u) > 16 * px || !held.take([x - wide / 2 - 2 * px, y - high / 2 - px, x + wide / 2 + 2 * px, y + high / 2 + px])) return false;
    lines.forEach((t, i) => text(ctx, t, x, y + (i - (lines.length - 1) / 2) * size * 1.12 * px, size, C, px));
    return true;
  }
  /** Each street's longest straight run on the map, over the joints of its pieces, the longest first: [name, { a, b, angle, length }]. */
  function lanes(streets, view, px) {
    const runs = new Map(), { w: W, h: H } = view, pad = 6 * px;
    for (const { name, pts, level } of streets) for (let i = 1; i < pts.length; i++) {
      const piece = clip(view.to(...pts[i - 1]), view.to(...pts[i]), pad, W, H); if (!piece) continue;
      if (!runs.has(name)) runs.set(name, { level, pieces: [] }); runs.get(name).pieces.push(piece);
    }
    const best = [...runs].map(([name, { level, pieces }]) => {
      const long = ([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]), [a, b] = pieces.reduce((p, q) => (long(q) > long(p) ? q : p)), l = long([a, b]) || 1, c = (b[0] - a[0]) / l, s = (b[1] - a[1]) / l;
      let lo = 0, hi = l;
      for (const p of pieces) if (p.every(([u, v]) => Math.abs((v - a[1]) * c - (u - a[0]) * s) < 3.5 * px)) for (const [u, v] of p) { const t = (u - a[0]) * c + (v - a[1]) * s; lo = Math.min(lo, t); hi = Math.max(hi, t); }
      let angle = Math.atan2(s, c); if (angle > Math.PI / 2) angle -= Math.PI; if (angle <= -Math.PI / 2) angle += Math.PI;
      return [name, { a: [a[0] + c * lo, a[1] + s * lo], b: [a[0] + c * hi, a[1] + s * hi], angle, length: hi - lo, level }];
    });
    return best.sort((a, b) => Math.max(1, a[1].level) - Math.max(1, b[1].level) || b[1].length - a[1].length);
  }
  /** A street's name along it, where its run is long enough. */
  function turned(ctx, name, { a, b, angle, length }, C, px, held) {
    const said = short(name);
    setFont(ctx, 10, px, 600);
    const wide = ctx.measureText(said).width; if (length < wide * 0.7) return false;
    const n = Math.ceil(wide / (12 * px)), c = Math.cos(angle), s = Math.sin(angle), reach = Math.max(0, 0.5 - wide / length / 2);
    for (const t of [0.5, 0.5 - reach, 0.5 + reach, 0.5 - reach / 2, 0.5 + reach / 2]) {
      const u = a[0] + (b[0] - a[0]) * t, v = a[1] + (b[1] - a[1]) * t;
      const boxes = Array.from({ length: n + 1 }, (_, i) => { const d = (i / n - 0.5) * wide, x = u + c * d, y = v + s * d; return [x - 6 * px, y - 6 * px, x + 6 * px, y + 6 * px]; });
      if (boxes.some(q => q[0] < 0 || q[1] < 0 || q[2] > ctx.canvas.width || q[3] > ctx.canvas.height) || !held.take(...boxes)) continue;
      ctx.save(); ctx.translate(u, v); ctx.rotate(angle); text(ctx, said, 0, 0, 10, C, px); ctx.restore();
      return true;
    }
    return false;
  }
  /** The part of a line inside the map, or null. */
  function clip(a, b, pad, W, H) {
    let t0 = 0, t1 = 1; const d = [b[0] - a[0], b[1] - a[1]];
    for (const [i, lo, hi] of [[0, pad, W - pad], [1, pad, H - pad]]) {
      if (Math.abs(d[i]) < 1e-6) { if (a[i] < lo || a[i] > hi) return null; continue; }
      const p = (lo - a[i]) / d[i], q = (hi - a[i]) / d[i]; t0 = Math.max(t0, Math.min(p, q)); t1 = Math.min(t1, Math.max(p, q));
    }
    return t1 > t0 ? [[a[0] + d[0] * t0, a[1] + d[1] * t0], [a[0] + d[0] * t1, a[1] + d[1] * t1]] : null;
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

  /** The named street nearest to (x, z) within 25 m, or ''. */
  function streetAt(place, x, z) {
    const D = ready[place] ??= index(data[place]); let best = 25, name = '';
    for (const s of D.streets) for (let i = 1; i < s.pts.length; i++) {
      const [ax, az] = s.pts[i - 1], dx = s.pts[i][0] - ax, dz = s.pts[i][1] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      const d = Math.hypot(x - ax - dx * t, z - az - dz * t); if (d < best) { best = d; name = s.name; }
    }
    return name;
  }
  return { draw, streetAt };
}
