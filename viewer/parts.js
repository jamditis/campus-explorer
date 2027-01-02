// One draw for many parts. The campus in view is 2,000 plain solid meshes with 800 materials, and each was a draw with its material set anew: most of the work of a
// picture for the processor. But they are of 80 kinds only when the colour, the roughness and the share of metal are left out. So the points of all parts of a kind lie in the same
// buffers, a `page`, and one draw shows those that the camera sees. Those three numbers of each part lie in a small table that its points name, and its points lie where they stand
// on the campus: the shader does the same sums as before, and the picture is the same. The mesh of a part stays in its tile, for rays, collision, names, `visible`
// (look.js cull) and layers (land-levels.js); no camera sees it (Named). docs/STATE-MACHINES.md "Parts and pages"
import * as THREE from 'three';
import { levelAt } from './far-lists.js';
import { createSlots } from './slots.js';
import { stands } from './shadow-math.js';

const PIECE = 2 ** 16;            // bytes of a page that go to the chip in one piece of work, when a whole page comes back (unstow)
const MOST = 65535, FIRST = 2048; // points of a page: at most (its corners are 16-bit numbers), and at least. A new page takes all that waits, or a quarter of what the kind has
const TONES = 256;                // colours of a table: one byte of a point names its own
const CLOSE = 80 ** 2;            // a page nearer than this, metres squared, is drawn in its turn from near to far; those beyond it material by material

/** The layers of a part's mesh: they say where it stands, as ever, but only one who asks for all layers meets it, and a camera does not. */
class Named extends THREE.Layers {
  constructor(from) { super(); this.mask = from.mask; }
  test(asks) { return asks.mask === -1 && super.test(asks); }
}

/** Whether the page keeps the numbers of shape `g` for as long as it lives: those of a level leave once the chip has them (world.js lendShapes). */
export const staysHere = g => [g.index, ...Object.values(g.attributes)].every(a => { const d = a && (a.data ?? a); return !d || (!!d.array && !Object.hasOwn(d, 'onUploadCallback')); });
const plainHook = THREE.Object3D.prototype.onBeforeRender;
/** Whether `o` moves in its tile: a leaf of a door (doors.js), a hand of a clock (clocks.js) or a thing in a room (smallrooms.js). One of several materials is a group, and only the group has the name. */
const moves = o => { for (let p = o; p; p = p.parent) if (/^(DOOR|CLOCK|MOVE)_/.test(p.name)) return true; return false; };
const own = m => { for (const k in m) if (m[k]?.isTexture) return true; return false; };
/** Whether the mesh `o` can be a part: one solid material without a picture of its own (a sign, a sheet of paint: hardly two meshes share one), points that stand still, nothing drawn in a way of its own. */
export function canBePart(o) {
  const m = o.material, g = o.geometry, n = g?.attributes.normal;
  return !!o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !!m?.isMeshStandardMaterial && !m.transparent && !(m.transmission > 0) && !m.userData.sway && !m.userData.tender && m.userData.lampDay === undefined
    && !o.renderOrder && o.receiveShadow && o.onBeforeRender === plainHook && !o.customDepthMaterial && !g.morphAttributes.position && g.drawRange.count === Infinity
    && g.attributes.position.count <= MOST && !!n && (n.array ?? n.data?.array) instanceof Int8Array && n.normalized && evenScale(o.matrixWorld) && (!m.vertexColors || !!g.attributes.color) && !own(m) && !moves(o);
}
/** Whether matrix `m` turns nothing and scales all three axes alike: the normals stay as they are. */
export function evenScale({ elements: e }) {
  const s = e[0]; return s > 0 && Math.abs(e[5] - s) < 1e-6 * s && Math.abs(e[10] - s) < 1e-6 * s && [1, 2, 4, 6, 8, 9].every(i => Math.abs(e[i]) < 1e-9);
}

// ---- what a kind is ----
const OWN = new Set(['uuid', 'version', '_listeners', 'onBeforeCompile', 'customProgramCacheKey', 'name', 'userData', 'color', 'roughness', 'metalness', 'envMapIntensity']); // the last one is read for an `envMap` of the material only, and it has none
const text = v => (v?.isTexture ? v.uuid : typeof v === 'object' && v !== null ? JSON.stringify(v.toArray ? v.toArray() : v) : String(v));
/** All that the draw of material `m` hangs on, but for the numbers of the table (toneIn), as text; null when it cannot be told. `shared`: numbers for the uniforms that several materials share. */
function lookOf(m, renderer, shared) {
  let out = m.customProgramCacheKey();
  for (const k of Object.keys(m)) { if (OWN.has(k)) continue; if (typeof m[k] === 'function') return null; out += `|${k}:${text(m[k])}`; }
  const read = () => { const sh = { uniforms: {}, vertexShader: '', fragmentShader: '' }; m.onBeforeCompile(sh, renderer); return sh.uniforms; }, a = read(), b = read();
  // a uniform that the hook makes anew each time holds a number for good: its value counts. One that it hands out again is read at every draw: that one, whatever it holds now
  for (const k of Object.keys(a)) { if (a[k] === b[k] && !shared.has(a[k])) shared.set(a[k], shared.size); out += `|${k}=${a[k] === b[k] ? `#${shared.get(a[k])}` : text(a[k].value)}`; }
  return out;
}

const TYPES = new Map([[Float32Array, THREE.FloatType], [Uint8Array, THREE.UnsignedByteType], [Uint16Array, THREE.UnsignedShortType], [Int8Array, THREE.ByteType], [Int16Array, THREE.ShortType]]), WHOLE = new Map([[Int8Array, 127], [Uint8Array, 255], [Int16Array, 32767], [Uint16Array, 65535]]), listOf = a => a.array ?? a.data.array;
/** The attributes of a page: [name, numbers, their kind of array, stand for 0 to 1 or -1 to 1, place in the point (bytes)], and the bytes of a point. Colours stay as the tile has them. `own`: the place too, in the whole numbers of its file, and the page has the matrix (plan); there the last number is where the points of this row start in the page, and its own step follows. */
function layoutOf(o, own) {
  const { attributes: a } = o.geometry, m = o.material, rows = own ? [['position', 3, Int16Array, true, 0, 8], ['normal', 3, Int8Array, true, 8, 4], ['part', 1, Uint8Array, false, 8, 4, 3]] : [['position', 3, Float32Array, false, 0], ['normal', 3, Int8Array, true, 12], ['part', 1, Uint8Array, false, 15]];
  let at = own ? 12 : 16; const add = name => { const { itemSize: n, normalized } = a[name], T = TYPES.has(listOf(a[name]).constructor) ? listOf(a[name]).constructor : Float32Array; rows.push([name, n, T, normalized, at, Math.ceil(n * T.BYTES_PER_ELEMENT / 4) * 4]); at += Math.ceil(n * T.BYTES_PER_ELEMENT / 4) * 4; };
  if (m.vertexColors) add('color');
  if (a.roof && m.userData.tp === 'rooftile') add('roof');
  if (a.room && m.userData.gi) add('room');
  if (a._way) add('_way'); // the joints of a walk (walk-math.js)
  return { rows, size: at, key: rows.map(r => r[0] + r[1] + r[2].name + r[3]).join() };
}

/**
 * @param renderer three.js WebGLRenderer
 * @param scene the pages stand in it
 */
export function createParts(renderer, scene) {
  const gl = renderer.getContext(), GL_TYPE = new Map([[Float32Array, gl.FLOAT], [Int8Array, gl.BYTE], [Uint8Array, gl.UNSIGNED_BYTE], [Uint16Array, gl.UNSIGNED_SHORT], [Int16Array, gl.SHORT]]);
  let many = gl.getExtension('WEBGL_multi_draw'); // null: a draw for each run, still with nothing set anew between them
  const home = new THREE.Group(); home.name = 'pages'; home.matrixAutoUpdate = false; scene.add(home);
  const looks = new WeakMap(), shared = new Map(), kinds = new Map(), byRoot = new Map(); // material -> its look; uniform -> its number; key -> { pages, material }; root -> its parts

  // ---- a page ----
  /** An empty buffer. `target`: what it is for, which WebGL takes from its first binding; the corners' one is bound to nobody's vertex array. */
  function buffer(bytes, target = gl.ARRAY_BUFFER) {
    const b = gl.createBuffer(), was = gl.getParameter(gl.VERTEX_ARRAY_BINDING); gl.bindVertexArray(null);
    gl.bindBuffer(target, b); gl.bufferData(target, bytes, gl.STATIC_DRAW); gl.bindBuffer(target, null); gl.bindVertexArray(was);
    return b;
  }
  /** A table of colours and the material that reads it: the pages of a kind share it, so that three.js sets their material once for all of them. */
  function newTable(kind) {
    const tones = new THREE.DataTexture(new Float32Array(TONES * 8), TONES, 2, THREE.RGBAFormat, THREE.FloatType); tones.needsUpdate = true;
    const table = { tones, tone: new Map(), material: dress(kind.of, tones), pages: 0, near: Infinity }; kind.tables.push(table); return table; // near: how far the nearest of its pages in the view is of those that are not CLOSE, squared
  }
  function newPage(lot, table, points, corners) {
    const { kind } = lot, { layout } = kind, stride = layout.size, late = !!lot.frame, vb = late ? null : buffer(points * stride), ib = late ? null : buffer(corners * 2, gl.ELEMENT_ARRAY_BUFFER), g = new THREE.BufferGeometry();
    const views = new Map(), view = T => { // three.js reads one type from one buffer: a view of the same buffer for each
      if (!views.has(T)) { const size = T.BYTES_PER_ELEMENT; views.set(T, { isGLBufferAttribute: true, buffer: vb, type: GL_TYPE.get(T), elementSize: size, stride: stride / size, count: points, version: 0, size }); }
      return views.get(T);
    };
    if (late) for (const [name, n, T, norm, from, step, more = 0] of layout.rows) { // each row lies for itself: its points start behind those of the rows before it
      const size = T.BYTES_PER_ELEMENT, v = { isGLBufferAttribute: true, buffer: null, type: GL_TYPE.get(T), elementSize: size, stride: step / size, count: points, version: 0, size }; views.set(name, v); g.setAttribute(name, new THREE.InterleavedBufferAttribute(v, n, (from * points + more) / size, norm));
    } else for (const [name, n, T, norm, at] of layout.rows) { const v = view(T); g.setAttribute(name, new THREE.InterleavedBufferAttribute(v, n, at / v.size, norm)); }
    g.setIndex(new THREE.GLBufferAttribute(ib, gl.UNSIGNED_SHORT, 1, 2, corners));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Infinity);
    const mesh = new THREE.Mesh(g, table.material); mesh.table = table; table.pages++; mesh.name = 'page'; mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; mesh.userData.page = true; if (lot.frame) { mesh.matrix.copy(lot.frame); mesh.matrixWorld.copy(lot.frame); }
    const list = () => ({ from: new Int32Array(16), count: new Int32Array(16), n: 0 });
    const page = { kind, lot, table, vb, ib, views, mesh, points: createSlots(points), corners: late ? null : createSlots(corners), filled: 0, lists: [], asked: [], parts: [], balls: null, all: null, view: list(), shade: list() };
    mesh.onBeforeRender = () => first(page, page.view); mesh.onAfterRender = () => rest(page.view); mesh.onBeforeShadow = () => first(page, page.shade); mesh.onAfterShadow = () => rest(page.shade);
    home.add(mesh); kind.pages.push(page); lot.pages.push(page); return page;
  }
  /** The material of a kind's pages: that of its first part, but the colour, the roughness and the share of metal come from the table. */
  function dress(m, tones) {
    const p = m.clone(), hook = m.onBeforeCompile, key = m.customProgramCacheKey(); p.name = m.name; p.color.set(1, 1, 1);
    p.onBeforeCompile = (sh, r) => {
      hook.call(m, sh, r); if (tones) sh.uniforms.partTones = { value: tones };
      sh.vertexShader = `attribute float part; uniform highp sampler2D partTones; flat varying highp vec4 vTone; flat varying highp float vMetal;\n${sh.vertexShader.replace('void main() {', 'void main() {\n\tint tone = int( part + 0.5 ); vTone = texelFetch( partTones, ivec2( tone, 0 ), 0 ); vMetal = texelFetch( partTones, ivec2( tone, 1 ), 0 ).r;')}`;
      sh.fragmentShader = `flat varying highp vec4 vTone; flat varying highp float vMetal;\n${['vec3 diffuse', 'float roughness', 'float metalness'].reduce((t, u) => t.replace(`uniform ${u};`, ''), sh.fragmentShader).replace('void main() {', 'void main() {\n\tvec3 diffuse = vTone.rgb; float roughness = vTone.a, metalness = vMetal;')}`;
    };
    p.customProgramCacheKey = () => `${key}_part`;
    return p;
  }
  const bytesOf = p => p.points.size * p.kind.layout.size + p.corners.size * 2;
  /** New buffers for `p`, with nothing in them. */
  function room(p) {
    gl.deleteBuffer(p.vb); gl.deleteBuffer(p.ib); p.vb = buffer(p.points.size * p.kind.layout.size); p.ib = buffer(p.corners.size * 2, gl.ELEMENT_ARRAY_BUFFER); for (const v of p.views.values()) v.buffer = p.vb; p.mesh.geometry.index.buffer = p.ib;
  }
  /**
   * The work that brings the stowed page `p` back, in pieces of about PIECE bytes: its room, then its parts. The last piece takes all that is left, for parts can come and go in between. `p.back` is
   * the list of this way back: a piece of an earlier one, which the page left half way, does nothing. While the context is lost there are no buffers: then restore() brings the page.
   */
  function pieces(p) {
    const size = bytesOf(p), n = Math.ceil(size / PIECE), done = new Set();
    return [{ bytes: PIECE, run() { if (!p.stowed || !p.kind.pages.includes(p)) return; p.back = done; if (!gl.isContextLost()) room(p); } }, ...Array.from({ length: n }, (_, i) => ({ bytes: PIECE, run() {
      if (p.back !== done || !p.kind.pages.includes(p) || gl.isContextLost()) return; let left = i < n - 1 ? PIECE : Infinity;
      for (const part of p.parts) { if (left <= 0) return; if (done.has(part)) continue; done.add(part); write(part); left -= part.n * p.kind.layout.size + part.c * 2; }
      p.stowed = false; p.back = null;
    } }))];
  }
  function closePage(page) {
    const { kind, table, mesh } = page; home.remove(mesh); mesh.geometry.dispose(); gl.deleteBuffer(page.vb); gl.deleteBuffer(page.ib);
    if (!--table.pages) { kind.tables.splice(kind.tables.indexOf(table), 1); table.material.dispose(); table.tones.dispose(); }
    kind.pages.splice(kind.pages.indexOf(page), 1); page.lot.pages.splice(page.lot.pages.indexOf(page), 1); closeLot(page.lot);
  }
  function closeLot({ kind, key, pages, wait }) { if (!pages.length && !wait) kind.lots.delete(key); if (!kind.lots.size) { kinds.delete(kind.key); kind.stand.material.dispose(); kind.stand.geometry.dispose(); } }

  /** A mesh of nothing that asks for the program of the pages of a kind: for the compile ahead (toCompile). */
  function standIn(m, o) {
    const g = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'color']) { const a = o.geometry.attributes[k]; if (a) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(a.itemSize), a.itemSize)); }
    const mesh = new THREE.Mesh(g, dress(m, null)); mesh.receiveShadow = true; return mesh;
  }

  // ---- parts come and go ----
  /** Where `o` finds its pages: the lot of its kind. The campus's tiles share one; with `own` the meshes of one matrix have one of their own. null: it is no part. */
  function lotOf(o, own) {
    const m = o.material; if (!looks.has(m)) looks.set(m, lookOf(m, renderer, shared)); const look = looks.get(m); if (look === null) return null;
    const a = o.geometry.attributes.position, mine = own && a.normalized && listOf(a) instanceof Int16Array, layout = layoutOf(o, mine), key = `${layout.key}|${look}`, place = mine ? o.matrixWorld.elements.join() : own ? 'apart' : ''; // never on a page with the campus
    if (!kinds.has(key)) kinds.set(key, { key, layout, of: m, pages: [], tables: [], lots: new Map(), stand: standIn(m, o) });
    const kind = kinds.get(key); if (!kind.lots.has(place)) kind.lots.set(place, { key: place, kind, frame: mine ? o.matrixWorld.clone() : null, pages: [], points: 0, corners: 0, wait: 0, waitCorners: 0 }); // points, corners: those it has; wait: those still to come
    return kind.lots.get(place);
  }
  /** The number of the part's colour, roughness and share of metal in `table`, or -1 when that is full. */
  function toneIn(table, m) {
    const key = `${m.color.r},${m.color.g},${m.color.b},${m.roughness},${m.metalness}`; let i = table.tone.get(key);
    if (i === undefined) { if (table.tone.size === TONES) return -1; i = table.tone.size; table.tone.set(key, i); table.tones.image.data.set([m.color.r, m.color.g, m.color.b, m.roughness], i * 4); table.tones.image.data[(TONES + i) * 4] = m.metalness; table.tones.needsUpdate = true; }
    return i;
  }
  /** Room for `n` points and `c` corners in lot `k`: { page, at, cat, tone }. */
  function roomIn(k, m, n, c) {
    for (const page of k.pages) {
      if (page.stowed || page.points.free < n || (!k.frame && page.corners.free < c)) continue; const tone = toneIn(page.table, m); if (tone < 0) continue;
      const at = page.points.take(n); if (at < 0) continue; if (k.frame) return { page, at, cat: at, tone }; const cat = page.corners.take(c); if (cat < 0) { page.points.give(at, n); continue; }
      return { page, at, cat, tone };
    }
    const points = Math.min(MOST, k.frame ? Math.max(n, k.wait) : Math.max(FIRST, n, k.wait, k.points >> 2)), corners = Math.max(c, Math.ceil(1.05 * points * (k.corners + k.waitCorners) / (k.points + k.wait))); // so many corners a point as the lot has on the whole; what has a matrix of its own comes whole, in one go, and its page needs no room to grow
    const { kind } = k, table = kind.tables.find(t => toneIn(t, m) >= 0) ?? newTable(kind), page = newPage(k, table, points, corners); const at = page.points.take(n); return { page, at, cat: k.frame ? at : page.corners.take(c), tone: toneIn(table, m) };
  }
  const sizeOf = g => [g.attributes.position.count, g.index?.count ?? g.attributes.position.count], ball = new THREE.Sphere(), v = new THREE.Vector3();
  /** The lists of a part of a square: `full`, and by level the one to draw; `from`: where it lies in the page, -1 until a picture needs it. */
  function listsOf(part) {
    const g = part.o.geometry, one = new Map(), of = a => { if (!one.has(a)) one.set(a, { part, array: a?.array ?? null, count: a ? a.count : part.n, from: -1 }); return one.get(a); }, full = of(g.index ?? null);
    if (!g.boundingBox) g.computeBoundingBox(); part.box = g.boundingBox.clone().applyMatrix4(part.o.matrixWorld); // how far it is, as far-lists.js reckons it
    part.lists = { full, by: (g.userData.lists ?? []).map(l => (l ? of(l) : full)) };
  }
  /**
   * Bring to the chip what a picture needs of a square's `page` and it does not have: the points of all its parts the first time, and the lists in `asked`, behind those that
   * are there. So the chip has only what was in view. `trim`: of each part the list that it was drawn with last stays, the others go; not for a shadow map, for the picture that waits knows where its lists lie.
   */
  function fill(page, trim) {
    if (!page.vb) { page.vb = buffer(page.points.size * page.kind.layout.size); for (const v of page.views.values()) v.buffer = page.vb; writeOwn(page, page.parts, 0, page.points.size); }
    if (trim) page.lists = page.lists.filter(l => l.part.now === l || (l.from = -1, false)); page.lists.push(...page.asked); page.asked = [];
    page.filled = page.lists.reduce((sum, l) => sum + l.count, 0); const idx = new Uint16Array(page.filled); let n = 0;
    for (const l of page.lists) { const { part: { at }, array, count } = l; l.from = n; for (let i = 0; i < count; i++) idx[n++] = at + (array ? array[i] : i); }
    gl.deleteBuffer(page.ib); page.ib = buffer(page.filled * 2, gl.ELEMENT_ARRAY_BUFFER); gl.bindBuffer(gl.COPY_WRITE_BUFFER, page.ib); gl.bufferSubData(gl.COPY_WRITE_BUFFER, 0, idx); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
    page.mesh.geometry.setIndex(new THREE.GLBufferAttribute(page.ib, gl.UNSIGNED_SHORT, 1, 2, page.filled));
  }
  /** Write the points of some parts of a square, those from `start` on, `n` of them, in one go for each row: the numbers of the file as they lie, and the number of the colour beside the normal. */
  function writeOwn(page, parts, start, n) {
    gl.bindBuffer(gl.COPY_WRITE_BUFFER, page.vb);
    for (const [name, k, T, , from, step] of page.kind.layout.rows) {
      if (name === 'part') continue; const s = step / T.BYTES_PER_ELEMENT, to = new T(n * s), bytes = new Uint8Array(to.buffer);
      for (const p of parts) {
        const a = p.o.geometry.attributes[name], list = listOf(a), w = a.data?.stride ?? k, off = a.offset ?? 0, j0 = (p.at - start) * s;
        if (w === s && !off && list instanceof T) to.set(list.length > p.n * s ? list.subarray(0, p.n * s) : list, j0); else for (let q = 0; q < k; q++) for (let i = 0, j = j0 + q, l = off + q; i < p.n; i++, j += s, l += w) to[j] = list[l];
        if (name === 'normal') for (let i = (p.at - start) * 4 + 3, end = i + p.n * 4; i < end; i += 4) bytes[i] = p.tone;
      }
      gl.bufferSubData(gl.COPY_WRITE_BUFFER, from * page.points.size + start * step, to);
    }
    gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
  }
  /** Write the points and corners of `part` where it has room. Its matrix only scales and moves (evenScale), so the numbers are taken as they lie, without three.js's getters: a third less time. */
  function write({ o, page, at, cat, n, c, tone }) {
    const g = o.geometry, { rows, size } = page.kind.layout, block = new ArrayBuffer(n * size), e = o.matrixWorld.elements;
    for (const [name, k, T, , from] of rows) {
      const to = new T(block), step = size / T.BYTES_PER_ELEMENT, j0 = from / T.BYTES_PER_ELEMENT;
      if (name === 'part') { for (let i = 0, j = j0; i < n; i++, j += step) to[j] = tone; continue; }
      const a = g.attributes[name], list = listOf(a), w = a.data?.stride ?? k, off = a.offset ?? 0, place = name === 'position', one = place && a.normalized ? 1 / WHOLE.get(list.constructor) : 1;
      for (let q = 0; q < k; q++) {
        if (place) { const s = e[5 * q] * one, t = e[12 + q], low = one === 1 ? -Infinity : -1 / one; for (let i = 0, j = j0 + q, l = off + q; i < n; i++, j += step, l += w) to[j] = Math.max(list[l], low) * s + t; }
        else for (let i = 0, j = j0 + q, l = off + q; i < n; i++, j += step, l += w) to[j] = list[l];
      }
    }
    const idx = new Uint16Array(c), from = g.index?.array; for (let i = 0; i < c; i++) idx[i] = at + (from ? from[i] : i);
    gl.bindBuffer(gl.COPY_WRITE_BUFFER, page.vb); gl.bufferSubData(gl.COPY_WRITE_BUFFER, at * size, block); gl.bindBuffer(gl.COPY_WRITE_BUFFER, page.ib); gl.bufferSubData(gl.COPY_WRITE_BUFFER, cat * 2, idx); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
  }
  /** Put the planned mesh `o` into a page of its kind. */
  function put(o) {
    const part = o.userData.part; if (!part || part.page) return; const { k, n, c } = part;
    const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); ball.copy(g.boundingSphere).applyMatrix4(o.matrixWorld);
    Object.assign(part, roomIn(k, o.material, n, c), { x: ball.center.x, y: ball.center.y, z: ball.center.z, r: ball.radius }); k.points += n; k.corners += c; k.wait -= n; k.waitCorners -= c;
    if (k.frame) { listsOf(part); if (part.page.vb) writeOwn(part.page, [part], part.at, n); } else write(part);
    const l = part.page.parts; let i = l.length; while (i && l[i - 1].cat > part.cat) i--; l.splice(i, 0, part); part.page.balls = null;
    if (!(o.layers instanceof Named)) o.layers = new Named(o.layers);
    if (!k.frame) for (const a of [g.index, ...Object.values(g.attributes)]) if (a) (a.data ?? a).onUploadCallback?.(); // the chip has it: a level's own copy goes (world.js lendShapes)
  }
  function take(o) {
    const part = o.userData.part; if (!part) return; delete o.userData.part; if (o.layers instanceof Named) { const { mask } = o.layers; o.layers = new THREE.Layers(); o.layers.mask = mask; }
    const { page, k } = part; part.now = null; if (!page) { k.wait -= part.n; k.waitCorners -= part.c; closeLot(k); return; }
    page.points.give(part.at, part.n); page.corners?.give(part.cat, part.c); k.points -= part.n; k.corners -= part.c; page.parts.splice(page.parts.indexOf(part), 1); page.balls = null; if (!page.parts.length) closePage(page);
  }
  /**
   * Say which meshes under `root` are to be parts. They are drawn as such once they are `put`. `apart` (Bloomfield's squares): those of one matrix have
   * pages of their own, which keep the whole numbers of the file. A point then takes the bytes that it takes in the mesh, and the chip does the same sums.
   */
  function plan(root, { apart = byRoot.get(root)?.apart ?? false } = {}) {
    const own = byRoot.get(root) ?? byRoot.set(root, Object.assign(new Set(), { apart })).get(root);
    root.traverse(o => {
      if (o.userData.part || !canBePart(o)) return; const k = lotOf(o, apart); if (!k) return;
      const [n, c] = sizeOf(o.geometry); o.userData.part = { o, k, n, c, page: null }; k.wait += n; k.waitCorners += c; own.add(o);
    });
  }

  // ---- what a picture shows of them ----
  const sight = new THREE.Frustum(), matrix = new THREE.Matrix4(), eyeAt = new THREE.Vector3(), up = new Map(); // up: parent of parts -> whether it stands in the scene, for one list
  /** The balls round the parts of `page`, four numbers each and in their order, and one round them all. */
  function ballsOf(page) {
    const { parts } = page, b = new Float32Array(parts.length * 4), box = new THREE.Box3(), one = new THREE.Box3(), all = new THREE.Sphere();
    parts.forEach((p, i) => { b[i * 4] = p.x; b[i * 4 + 1] = p.y; b[i * 4 + 2] = p.z; b[i * 4 + 3] = p.r; box.union(ball.set(v.set(p.x, p.y, p.z), p.r).getBoundingBox(one)); });
    box.getBoundingSphere(all); page.balls = b; page.all = all;
  }
  /** The corners of `page` to draw, in as few runs as they lie: those of its parts that stand in `f`. */
  function list(page, out, { planes }, casts, eye, sharp) {
    if (!page.balls) ballsOf(page);
    const { parts, balls, all } = page; let n = 0, end = -1, inside = true, near = Infinity; out.n = 0; page.mesh.visible = false;
    for (let i = 0; i < 6; i++) { const d = planes[i].distanceToPoint(all.center); if (d < -all.radius) return; if (d < all.radius) inside = false; }
    next: for (let q = 0, j = 0; q < parts.length; q++, j += 4) {
      if (!inside) { const x = balls[j], y = balls[j + 1], z = balls[j + 2], r = -balls[j + 3]; for (let i = 0; i < 6; i++) { const { normal: a, constant } = planes[i]; if (a.x * x + a.y * y + a.z * z + constant < r) continue next; } }
      const p = parts[q], { o } = p; if (!o.visible || (casts && !o.castShadow) || !(o.layers.mask & 1)) continue;
      let s = up.get(o.parent); if (s === undefined) up.set(o.parent, s = stands(o, scene)); if (!s) continue; // a tile stands or goes as one
      let from = p.cat, count = p.c, own = p.lists?.full;
      if (eye) {
        const x = p.x - eye.x, y = p.y - eye.y, z = p.z - eye.z, d = x * x + y * y + z * z; if (d < near) near = d;
        if (sharp && p.lists?.by.length) { const k = levelAt(p.box.distanceToPoint(eye), sharp); if (k >= 0) own = p.lists.by[k]; } // the lightest list whose error is under a pixel
      }
      if (own) { if (eye) p.now = own; if (!own.count) continue; if (own.from < 0) { page.asked.push(own); continue; } ({ from, count } = own); } // no corners: nothing of it is left at that distance
      if (from === end) { out.count[n - 1] += count; end += count; continue; }
      if (n === out.from.length) for (const k of ['from', 'count']) { const more = new Int32Array(n * 2); more.set(out[k]); out[k] = more; }
      out.from[n] = from; out.count[n++] = count; end = from + count;
    }
    if (page.asked.length) { fill(page, !!eye); list(page, out, { planes }, casts, eye, sharp); return; }
    out.n = n; page.mesh.visible = n > 0; if (eye && n) { page.mesh.near = near; if (near >= CLOSE && near < page.table.near) page.table.near = near; }
  }
  const each = (f, name, casts, eye, sharp) => { up.clear(); for (const { pages, tables } of kinds.values()) { if (eye) for (const t of tables) t.near = Infinity; for (const page of pages) list(page, page[name], f, casts, eye, sharp); } };
  // The pages first, by the nearest middle of their parts in the view, near to far: what stands behind is hidden then and its colour never reckoned. Beyond 80 m the
  // pages of one table come together, where the nearest of them stands, and their material is set once: 87 times in place of 213 on the quad, and no pixel is shaded more often for it (over the whole way it was 8 % more). In three.js's own
  // order, by material, the chip shaded each pixel of the plaza 2.2 times, with every mesh a draw of its own 1.6 times, and so 1.5 times (solid things only). The rest goes in three.js's order.
  // Instanced meshes stand together there: in the pass that draws the normals (High) all share one material, and each change between the two kinds has its program worked out anew.
  const kin = ({ object: { near, table } }) => (near < CLOSE ? near : table?.near ?? Number.MAX_VALUE);
  renderer.setOpaqueSort((a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || kin(a) - kin(b) || !!a.object.isInstancedMesh - !!b.object.isInstancedMesh || a.material.id - b.material.id || (a.object.near ?? 0) - (b.object.near ?? 0) || a.z - b.z || a.id - b.id);
  function first({ mesh }, l) { const { drawRange } = mesh.geometry; drawRange.start = l.from[0]; drawRange.count = l.count[0]; }
  /** The other runs, right after three.js drew the first one: the program, the buffers and the material still stand. */
  function rest({ from, count, n }) {
    if (n < 2) return; let sum = 0; const at = many && new Int32Array(n);
    for (let i = 1; i < n; i++) { sum += count[i]; if (at) at[i] = from[i] * 2; else gl.drawElements(gl.TRIANGLES, count[i], gl.UNSIGNED_SHORT, from[i] * 2); }
    if (at) many.multiDrawElementsWEBGL(gl.TRIANGLES, count, 1, gl.UNSIGNED_SHORT, at, 1, n - 1);
    const r = renderer.info.render; r.calls += at ? 1 : n - 1; r.triangles += sum / 3;
  }
  const size = new THREE.Vector2();
  scene.onBeforeRender = (_, s, camera, target) => {
    const sharp = camera.isPerspectiveCamera ? camera.projectionMatrix.elements[5] * (target?.height ?? renderer.getDrawingBufferSize(size).y) / 2 : 0; // pixels that a metre fills at a metre; 0, as for the map from above: full lists
    each(sight.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), 'view', false, eyeAt.setFromMatrixPosition(camera.matrixWorld), sharp);
  };

  return {
    plan, put, home,
    /** What of the parts the light sees whose frustum is `f`; asked for when three.js has listed the picture and before it draws the shadow map (look.js). */
    forShadow(f) { each(f, 'shade', true); },
    /** What to compile for `root`, a tile or the scene (compile.js): its meshes that are no parts, and for a tile the pages of the kinds of those that are. */
    toCompile(root) {
      const stand = new Set([...byRoot.get(root) ?? []].map(o => o.userData.part.k.kind.stand));
      return { traverse(f) { root.traverse(o => { if (!o.userData.part) f(o); }); for (const o of stand) f(o); }, traverseVisible() {} };
    },
    /** Other materials for some meshes under `root` (look.js claim): each goes to the pages of its new kind, or stands for itself again. */
    again(root) {
      const own = byRoot.get(root); if (!own) return; const back = [];
      for (const o of [...own]) { const { part } = o.userData; if (canBePart(o) && lotOf(o, own.apart) === part.k) continue; if (part.page) back.push(o); take(o); own.delete(o); }
      plan(root); for (const o of back) put(o);
    },
    release(root) { for (const o of byRoot.get(root) ?? []) take(o); byRoot.delete(root); },
    clear() { for (const root of [...byRoot.keys()]) this.release(root); },
    /** The WebGL context is back, and empty: every page gets its buffers and its parts again. */
    restore() {
      many = gl.getExtension('WEBGL_multi_draw');
      for (const k of kinds.values()) for (const p of k.pages) {
        if (p.lot.frame) { p.vb = p.ib = null; p.filled = 0; for (const l of p.lists) l.from = -1; p.lists = []; continue; } // the next picture asks for what it needs
        if (p.stowed && !p.back) continue; p.stowed = false; p.back = null; p.vb = p.ib = null; room(p); for (const part of p.parts) write(part); // one on its way back is here at once
      }
    },
    /**
     * The pages that hold parts of `roots` alone, whose shapes the page still has all, as work for the line to the chip (upload.js pass): each leaves the chip. Nothing of
     * `roots` may be drawn until the work that `unstow` gives is done: each of those pages with its parts as they are then.
     */
    stow(roots) {
      const own = new Set(roots.flatMap(r => [...byRoot.get(r) ?? []])), out = [];
      const can = p => (!p.stowed || p.back) && p.kind.pages.includes(p) && p.parts.every(({ o }) => own.has(o) && staysHere(o.geometry)); // asked again at its turn: a part can have come in between
      for (const k of kinds.values()) for (const p of k.pages) if (can(p)) out.push({ bytes: bytesOf(p), run() { if (!can(p)) return; p.stowed = true; p.back = null; p.mesh.geometry.dispose(); gl.deleteBuffer(p.vb); gl.deleteBuffer(p.ib); p.vb = p.ib = null; } });
      return out;
    },
    unstow() { return [...kinds.values()].flatMap(k => k.pages.filter(p => p.stowed).flatMap(pieces)); },
    /** Bytes that the chip takes for the planned mesh `o`; 0 when it has it. */
    costOf: o => (o.userData.part?.page ? 0 : o.userData.part.n * o.userData.part.k.kind.layout.size + o.userData.part.c * 2),
    kinds, get stats() { let pages = 0, parts = 0, points = 0, room = 0, bytes = 0, used = 0; for (const k of kinds.values()) for (const p of k.pages) { pages++; parts += p.parts.length; const here = p.points.size - p.points.free; points += here; room += p.points.size; if (p.lot.frame) { const b = p.vb ? p.points.size * k.layout.size + p.filled * 2 : 0; bytes += b; used += b; continue; } used += here * k.layout.size + (p.corners.size - p.corners.free) * 2; bytes += p.points.size * k.layout.size + p.corners.size * 2; } return { kinds: kinds.size, pages, parts, points, room, bytes, used }; },
  };
}
