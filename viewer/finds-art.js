// Things a find's plaque points at that the campus tiles do not have yet (viewer/finds.js): Carol Brown Goldberg's
// Secret Totem by Dickson Hall, and the painted rocks of the "Paint a Campus Rock" tradition by the Student Center and
// the Red Hawk Diner. Light and stylised: meshes with vertex colours, one for the totem and one per 160 m square of
// rocks (six draw calls in all), about 3,600 triangles.
// Data and sources: viewer/finds.json ("art"). Each piece stands on the ground once the tile under it has loaded.
import { rockShape, totemParts } from './finds-math.js';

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

  /** Geometry parts in one mesh: each part a BufferGeometry, coloured in one sRGB colour, then merged. */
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
      c.set(colour);
      for (let i = 0; i < g.attributes.position.count; i++) col.set([c.r, c.g, c.b], (o + i) * 3);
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

  // ---- the painted rocks: rounded boulders, each in its one painted colour ----
  function rocks(list) {
    const parts = [];
    for (const r of list) {
      const y = ground(r.x, r.z); if (y == null) return null; // wait until every rock has its ground
      const s = rockShape(r.id, r.size);
      const geo = new THREE.IcosahedronGeometry(0.5, 1), p = geo.attributes.position, n = geo.attributes.normal;
      for (let i = 0; i < p.count; i++) {
        // smooth normals of the stretched ball, so the rock reads round and weathered, not cut into facets
        const nx = p.getX(i) / s.w ** 2, ny = p.getY(i) / s.h ** 2, nz = p.getZ(i) / s.d ** 2, len = Math.hypot(nx, ny, nz) || 1;
        n.setXYZ(i, nx / len, ny / len, nz / len);
        // keyed by where the vertex points, so the copies of one corner move together and the rock stays closed
        const key = Math.abs(Math.round(p.getX(i) * 9) * 31 + Math.round(p.getY(i) * 9) * 17 + Math.round(p.getZ(i) * 9) * 7);
        const k = 1 + s.jitter[key % s.jitter.length];
        p.setXYZ(i, p.getX(i) * s.w * k, p.getY(i) * s.h * k, p.getZ(i) * s.d * k);
      }
      // on a slope the ground under the rock's uphill side is higher than at its centre: stand it on the highest of
      // four points under it, sunk a tenth of its height, so it sits on the slope and reads from the path instead of
      // being swallowed by it (the downhill side's gap is under the rock's curve)
      let top = y;
      for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const g = ground(r.x + u * s.w * 0.35, r.z + v * s.d * 0.35);
        if (g != null && g > top) top = g;
      }
      geo.rotateY(s.turn); geo.translate(r.x, top + s.h * 0.4, r.z);
      parts.push({ geo, colour: r.colour ?? '#8d8a84' });
    }
    const mesh = new THREE.Mesh(merge(parts), material);
    mesh.name = 'finds_painted_rocks_size_colour_UNVERIFIED';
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
  return { get placed() { return pieces.filter(p => p.mesh).length; } };
}
