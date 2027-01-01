// The points of a mesh as plain numbers, for work that needs no three.js and can be done beside the page (aside-jobs.js). Pure.

const PART = new Map([[Int8Array, 127], [Uint8Array, 255], [Int16Array, 32767], [Uint16Array, 65535], [Int32Array, 2147483647], [Uint32Array, 4294967295]]); // what stands for 1 in an attribute that is `normalized`

/** An attribute of a geometry, also one that shares its memory with others, as worldOf reads it; `matrix`: 16 numbers, null to leave the points where they are. */
export const spread = (a, matrix = null) => ({ array: a.data?.array ?? a.array, stride: a.data?.stride ?? a.itemSize, offset: a.offset ?? 0, count: a.count, normalized: !!a.normalized, matrix: matrix && Array.from(matrix) });

/** x, y, z of each point of `spread`. */
export function worldOf({ array, stride, offset, count, normalized, matrix: m }) {
  const k = normalized ? PART.get(array.constructor) ?? 1 : 1, out = new Float32Array(count * 3), least = k === 1 ? -Infinity : -1;
  for (let i = 0, j = offset, n = 0; i < count; i++, j += stride, n += 3) {
    const x = Math.max(array[j] / k, least), y = Math.max(array[j + 1] / k, least), z = Math.max(array[j + 2] / k, least);
    if (m) for (let r = 0; r < 3; r++) out[n + r] = m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r]; else { out[n] = x; out[n + 1] = y; out[n + 2] = z; }
  }
  return out;
}

/** For a body with a normal to each face: one normal to each place, so that it is round. */
export function roundNormals(xyz, normals) {
  const count = xyz.length / 3, at = new Map(), of = new Int32Array(count), sum = [], out = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const key = `${xyz[3 * i].toFixed(4)},${xyz[3 * i + 1].toFixed(4)},${xyz[3 * i + 2].toFixed(4)}`; let j = at.get(key);
    if (j === undefined) { at.set(key, j = sum.length / 3); sum.push(0, 0, 0); }
    of[i] = j; for (let k = 0; k < 3; k++) sum[3 * j + k] += normals[3 * i + k];
  }
  for (let i = 0; i < count; i++) { const j = 3 * of[i], l = Math.hypot(sum[j], sum[j + 1], sum[j + 2]) || 1; for (let k = 0; k < 3; k++) out[3 * i + k] = sum[j + k] / l; }
  return out;
}
