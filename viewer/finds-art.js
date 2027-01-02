// Art on the lawns that the campus tiles do not have (viewer/finds.js): Carol Brown Goldberg's
// Secret Totem by Dickson Hall, and the painted rocks of the "Paint a Campus Rock" tradition by the Student Center and
// the Red Hawk Diner. Meshes with vertex colours, one for the totem and one per 160 m square of rocks (six draw calls in all),
// about 46,000 triangles: 720 for a small rock, 1,620 for a larger one, 8,820 for the one with several coats.
// Data and sources: viewer/finds.json ("art"). Each piece stands on the ground once the tile under it has loaded.
import { rockCoat, rockPaint, rockPoint, rockRough, rockShape, totemParts } from './finds-math.js';

export function createArt(app, art) {
  const { THREE } = app;
  const pieces = [];
  if (art?.totem) pieces.push({ build: () => totem(art.totem), at: [art.totem] });
  // the rocks in one mesh per 160 m square, so each group appears once its own tile is in (the phone keeps only nearby tiles)
  const cells = new Map();
  for (const r of art?.rocks ?? []) {
    const k = `${Math.floor(r.x / 160)},${Math.floor(r.z / 160)}`;
    (cells.get(k) ?? cells.set(k, []).get(k)).push(r);
  }
  for (const list of cells.values()) pieces.push({ build: () => rocks(list), at: list });
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7, metalness: 0 });

  /** The ground under (x, z) once every tile there is in (several sources can cover one square), else null. */
  const ground = (x, z) => (app.world.isLoaded(x, z) ? app.world.groundAt(x, z) : null);

  /** Geometry parts in one mesh: each part a BufferGeometry with its own colours or in one sRGB colour, then merged. */
  function merge(parts) {
    let count = 0;
    for (const { geo } of parts) count += (geo.index ? geo.toNonIndexed() : geo).attributes.position.count;
    const pos = new Float32Array(count * 3), nor = new Float32Array(count * 3), col = new Float32Array(count * 3);
    let o = 0;
    const c = new THREE.Color();
    for (const { geo, colour } of parts) {
      const g = geo.index ? geo.toNonIndexed() : geo;
      if (!g.attributes.normal) g.computeVertexNormals();
      pos.set(g.attributes.position.array, o * 3); nor.set(g.attributes.normal.array, o * 3);
      if (g.attributes.color) col.set(g.attributes.color.array, o * 3); // a rock brings its own
      else { c.set(colour); for (let i = 0; i < g.attributes.position.count; i++) col.set([c.r, c.g, c.b], (o + i) * 3); }
      o += g.attributes.position.count;
      g.dispose(); if (g !== geo) geo.dispose();
    }
    const out = new THREE.BufferGeometry();
    out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    out.setAttribute('color', new THREE.BufferAttribute(col, 3));
    out.computeBoundingSphere();
    return out;
  }

  // ---- Secret Totem (2014, painted bronze, 120 x 34 x 12.5 in) on a black granite plinth and a concrete pad ----
  function totem(t) {
    const y0 = ground(t.x, t.z); if (y0 == null) return null;
    const parts = [];
    for (const p of totemParts()) {
      let geo;
      if (p.kind === 'box') geo = new THREE.BoxGeometry(...p.size);
      else if (p.kind === 'loop') { geo = new THREE.TorusGeometry(p.radius, p.tube, 6, 10, Math.PI); geo.rotateZ(p.side > 0 ? -Math.PI / 2 : Math.PI / 2); }
      else if (p.kind === 'tube') { geo = new THREE.CylinderGeometry(p.radius, p.radius, p.length, 10); geo.rotateZ(p.tilt); }
      else if (p.kind === 'ring') { geo = new THREE.TorusGeometry(p.radius, p.tube, 4, 12); geo.rotateX(Math.PI / 2); geo.rotateZ(p.tilt); }
      else if (p.kind === 'bite') {
        // the chest block with a half-round bite out of its left side, extruded through its depth
        const [w, h, d] = p.size, s = new THREE.Shape();
        s.moveTo(-w / 2, -h / 2); s.lineTo(w / 2, -h / 2); s.lineTo(w / 2, h / 2); s.lineTo(-w / 2, h / 2);
        s.lineTo(-w / 2, p.bite[1]); s.absellipse(-w / 2, 0, p.bite[0], p.bite[1], Math.PI / 2, -Math.PI / 2, true); s.lineTo(-w / 2, -h / 2);
        geo = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false, curveSegments: 10 });
        geo.translate(0, 0, -d / 2);
      }
      geo.translate(...p.at);
      parts.push({ geo, colour: p.colour });
    }
    const mesh = new THREE.Mesh(merge(parts), material);
    mesh.name = 'finds_secret_totem_spot_UNVERIFIED';
    mesh.position.set(t.x, y0, t.z); mesh.rotation.y = t.facing ?? 0;
    return mesh;
  }

  // ---- the painted rocks: angular boulders set into the ground, each in its painted colour, or in several, over the bare stone ----
  const STONE = new THREE.Color('#77736b');
  const skin = (s, to) => { const k = 1 + rockRough(s.id, to); return rockPoint(s, to).at.map(v => v * k); };
  const laid = new Map(); // each rock that stands, by its id: its shape, how it was turned and put there, and its mesh (rock-eyes.js)
  const up = new THREE.Vector3(0, 1, 0), LEAN = 0.4; // radians: how far a rock leans with the slope it lies on
  function rocks(list) {
    const parts = [], here = [];
    for (const r of list) {
      const y = ground(r.x, r.z); if (y == null) return null; // wait until every rock has its ground
      const s = rockShape(r.id, r.size), coats = (r.colours ?? [r.colour ?? '#8d8a84']).map(v => new THREE.Color(v)), c = new THREE.Color();
      const geo = new THREE.IcosahedronGeometry(1, coats.length > 1 ? 20 : r.size === 'small' ? 5 : 8), p = geo.attributes.position, n = geo.attributes.normal, col = new Float32Array(p.count * 3), same = new Map();
      for (let i = 0; i < p.count; i++) {
        // six triangles share a corner: it is worked out once
        const to = [p.getX(i), p.getY(i), p.getZ(i)], key = to.map(v => Math.round(v * 1e4)).join(), was = same.get(key);
        if (was !== undefined) { p.copyAt(i, p, was); n.copyAt(i, n, was); col.copyWithin(i * 3, was * 3, was * 3 + 3); continue; }
        same.set(key, i);
        const at = skin(s, to);
        // the light follows the rough skin: two short steps along it give its normal
        const [x, y, z] = to, side = Math.abs(y) < 0.9 ? [z, 0, -x] : [0, -z, y], l = Math.hypot(...side), e = side.map(v => v / l), f = [y * e[2] - z * e[1], z * e[0] - x * e[2], x * e[1] - y * e[0]];
        const A = skin(s, to.map((v, k) => v + 0.03 * e[k])), B = skin(s, to.map((v, k) => v + 0.03 * f[k]));
        const N = new THREE.Vector3(...A.map((v, k) => v - at[k])).cross(new THREE.Vector3(...B.map((v, k) => v - at[k]))).normalize(); if (N.dot(new THREE.Vector3(...to)) < 0) N.negate();
        const on = at.map(v => v / s.h);
        c.lerpColors(STONE, coats[rockCoat(r.id, on, coats.length)], rockPaint(r.id, on, on[1])).toArray(col, i * 3);
        p.setXYZ(i, ...at); n.setXYZ(i, N.x, N.y, N.z);
      }
      geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
      // it leans with the slope under it and sinks until no part of its foot is over the ground: the foot goes on under it
      const R = 0.42 * Math.min(s.w, s.d), g = (u, v) => ground(r.x + u, r.z + v) ?? y;
      const slope = new THREE.Vector3(g(-R, 0) - g(R, 0), 2 * R, g(0, -R) - g(0, R)).normalize(), full = up.angleTo(slope);
      const lean = new THREE.Quaternion().setFromUnitVectors(up, slope); if (full > LEAN) lean.slerp(new THREE.Quaternion(), 1 - LEAN / full);
      const turn = lean.multiply(new THREE.Quaternion().setFromAxisAngle(up, s.turn)); let low = 0;
      for (let k = 0; k < 16; k++) { // the outline it has at the ground
        const q = new THREE.Vector3(...skin(s, [Math.cos(k * Math.PI / 8), 0, Math.sin(k * Math.PI / 8)])).applyQuaternion(turn);
        low = Math.max(low, y + q.y - g(q.x, q.z));
      }
      const at = new THREE.Vector3(r.x, y - Math.min(low, 0.5 * s.h), r.z);
      geo.applyQuaternion(turn); geo.translate(at.x, at.y, at.z);
      parts.push({ geo }); here.push({ rock: r, shape: s, turn, at });
    }
    const mesh = new THREE.Mesh(merge(parts), material);
    mesh.name = 'finds_painted_rocks_size_colour_UNVERIFIED';
    for (const one of here) laid.set(one.rock.id, { ...one, mesh });
    return mesh;
  }

  // a piece stood on a tile that had failed its retries (the far ground, if any) is stood again once that tile is in
  const ready = p => p.at.every(q => app.world.isReady(q.x, q.z));
  function place() {
    for (const p of pieces) {
      if (p.mesh && p.ready) continue;
      const now = ready(p);
      if (p.mesh && !now) continue;
      if (p.mesh) app.world.removeSolid(p.mesh); // the ground under it, not its own top
      const mesh = p.build();
      if (!mesh) { if (p.mesh) app.world.addSolid(p.mesh); continue; }
      if (p.mesh) { app.scene.remove(p.mesh); p.mesh.geometry.dispose(); }
      mesh.castShadow = mesh.receiveShadow = true;
      app.scene.add(mesh); app.world.addSolid(mesh); // the walker goes round the totem and the rocks
      p.mesh = mesh; p.ready = now; app.invalidate(true);
    }
    if (pieces.every(p => p.mesh && p.ready)) off();
  }
  const off = app.on('tile', place);
  place();
  return { list: art?.rocks ?? [], laid, get placed() { return pieces.filter(p => p.mesh).length; } };
}
