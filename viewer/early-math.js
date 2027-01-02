// Pure. What of a tile (.glb) is known from its first bytes: a list of its materials and shapes stands at the head of the file, and the points and pictures come after it. So the shaders of a large square
// can be built while the rest of it is still on its way (world.js loadTile). No three import, so node --test can run it.
const JSON_CHUNK = 0x4e4f534a, GLTF = 0x46546c67;

/** Takes the bytes of a file as they come, `add(bytes)`, and calls `found(json)` once, when the head is complete. A file that is no .glb is left alone. */
export function headOf(found) {
  let parts = [], got = 0, want = 20, sized = false;
  return function add(bytes) {
    if (!parts) return; parts.push(bytes); got += bytes.byteLength; if (got < want) return;
    const all = new Uint8Array(got); let at = 0; for (const p of parts) { all.set(p, at); at += p.byteLength; } parts = [all];
    if (!sized) {
      const v = new DataView(all.buffer); if (v.getUint32(0, true) !== GLTF || v.getUint32(16, true) !== JSON_CHUNK) { parts = null; return; }
      want = 20 + v.getUint32(12, true); sized = true; if (got < want) return;
    }
    parts = null; let json; try { json = JSON.parse(new TextDecoder().decode(all.subarray(20, want))); } catch { return; } found(json);
  };
}

const DOT = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
/**
 * A scene for the loader with one tiny mesh for each kind of thing in the file of `json`: a material with the attributes that it is drawn with, one copy or many. The points are noughts, and each picture is one dot,
 * for neither changes the shader (a material that `keeps(name)` names has its own). What does: whether a shape stands at a room with a light of its own, `atRoom([x0, y0, z0], [x1, y1, z1])`, and whether it has more than `most` points, for it is no part of a page then (parts.js). Each tiny mesh
 * has the bounds of a whole one. null: the file has nothing to draw.
 */
export function shellOf(json, { atRoom = () => false, most = Infinity, keeps = () => false } = {}) {
  const kinds = new Map(), accessors = [], meshes = [], nodes = [];
  const few = (i, count) => { const { componentType, type, normalized, min, max } = json.accessors[i]; return accessors.push({ componentType, type, count, ...normalized && { normalized }, ...min && { min, max } }) - 1; };
  const WHOLE = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };
  /** Whether what `node` shows of accessor `i` stands at a room. One that is turned counts as elsewhere: there are few. */
  const lit = ({ translation: t = [0, 0, 0], scale: s = [1, 1, 1], rotation, matrix }, i) => {
    const { min, max, normalized, componentType } = json.accessors[i]; if (!min || rotation || matrix) return false;
    const one = normalized ? 1 / WHOLE[componentType] : 1, at = l => l.map((v, k) => v * one * s[k] + t[k]); return atRoom(at(min), at(max));
  };
  const all = attributes => Object.entries(attributes).sort(([a], [b]) => (a < b ? -1 : 1)), kind = attributes => all(attributes).map(([k, i]) => { const a = json.accessors[i]; return [k, a.componentType, a.type, !!a.normalized]; });
  for (const node of json.nodes ?? []) {
    const mesh = json.meshes?.[node.mesh], copies = node.extensions?.EXT_mesh_gpu_instancing?.attributes; if (!mesh) continue;
    for (const p of mesh.primitives) {
      if (p.material === undefined || (p.mode ?? 4) !== 4) continue;
      const room = !copies && lit(node, p.attributes.POSITION), alone = json.accessors[p.attributes.POSITION].count > most, key = JSON.stringify([p.material, kind(p.attributes), copies ? kind(copies) : 0, room, alone]); if (kinds.has(key)) continue; kinds.set(key, true);
      const attributes = Object.fromEntries(all(p.attributes).map(([k, i]) => [k, few(i, 3)])), { translation, rotation, scale, matrix, extras } = node;
      nodes.push({ name: node.name ?? mesh.name, mesh: meshes.push({ name: mesh.name, primitives: [{ attributes, material: p.material, ...p.indices !== undefined && { indices: few(p.indices, 3) } }] }) - 1,
        ...translation && { translation }, ...rotation && { rotation }, ...scale && { scale }, ...matrix && { matrix }, ...(extras || alone) && { extras: { ...extras, ...alone && { alone } } },
        ...copies && { extensions: { EXT_mesh_gpu_instancing: { attributes: Object.fromEntries(all(copies).map(([k, i]) => [k, few(i, 1)])) } } } });
    }
  }
  if (!nodes.length) return null;
  // the picture of a material that `keeps` names stays the real one: its plugin reads it itself (words.js)
  const real = new Map(); for (const m of json.materials ?? []) { const i = m.pbrMetallicRoughness?.baseColorTexture?.index, t = json.textures?.[i], uri = json.images?.[t?.extensions?.EXT_texture_webp?.source ?? t?.source]?.uri; if (uri && keeps(m.name)) real.set(i, uri); }
  const images = [{ uri: DOT, mimeType: 'image/png' }, ...[...new Set(real.values())].map(uri => ({ uri }))];
  const known = l => l?.filter(x => !/meshopt|draco/i.test(x));
  return {
    asset: json.asset, scene: 0, scenes: [{ nodes: nodes.map((_, i) => i) }], nodes, meshes, accessors, materials: json.materials, extensionsUsed: known(json.extensionsUsed) ?? [], extensionsRequired: known(json.extensionsRequired) ?? [],
    ...json.textures && { textures: json.textures.map(({ sampler }, i) => ({ source: Math.max(0, images.findIndex(({ uri }) => uri === real.get(i))), ...sampler !== undefined && { sampler } })), samplers: json.samplers ?? [], images },
  };
}
