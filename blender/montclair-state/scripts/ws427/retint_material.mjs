// Re-tint one material in published tiles by editing only the GLB's JSON chunk (geometry bytes stay as published;
// the scripted .blend is not on this host, so the tile is the source).
// usage: node reidmat.mjs <old name> <new name> <new hex> <tile.glb>...   The factor keeps the old one's encoding:
// the old factor must be the old hex (from the name) in sRGB or linear, and the new hex is written the same way.
import { readFileSync, writeFileSync } from 'node:fs';
const [oldName, newName, newHex, ...files] = process.argv.slice(2);
const hex = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const lin = c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
const oldHex = oldName.match(/([0-9a-f]{6})$/i)[1];
for (const f of files) {
  const b = readFileSync(f), jlen = b.readUInt32LE(12);
  if (b.readUInt32LE(0) !== 0x46546c67 || b.readUInt32LE(16) !== 0x4e4f534a) { console.error(`${f}: not a GLB with a JSON chunk first`); process.exit(1); }
  const json = JSON.parse(b.subarray(20, 20 + jlen).toString('utf8'));
  const m = (json.materials ?? []).find(x => x.name === oldName);
  if (!m) { console.error(`no material ${oldName} in ${f}`); process.exit(1); }
  const pbr = m.pbrMetallicRoughness ??= {}, cur = (pbr.baseColorFactor ?? [1, 1, 1, 1]).slice(0, 3), s = hex(oldHex), l = s.map(lin);
  const near = (a, c) => a.every((v, i) => Math.abs(v - c[i]) < 0.01);
  const mode = near(cur, l) ? 'linear' : near(cur, s) ? 'srgb' : null;
  if (!mode) { console.error(`${f}: ${oldName} factor ${cur} is neither sRGB nor linear #${oldHex}`); process.exit(1); }
  const n = hex(newHex), nv = mode === 'linear' ? n.map(lin) : n;
  pbr.baseColorFactor = [...nv.map(v => +v.toFixed(6)), (pbr.baseColorFactor ?? [1, 1, 1, 1])[3]];
  m.name = newName;
  let js = Buffer.from(JSON.stringify(json), 'utf8');
  js = Buffer.concat([js, Buffer.alloc((4 - (js.length % 4)) % 4, 0x20)]);
  const rest = b.subarray(20 + jlen), head = Buffer.alloc(20);
  head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(20 + js.length + rest.length, 8);
  head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4e4f534a, 16);
  writeFileSync(f, Buffer.concat([head, js, rest]));
  console.log('FREID', f.split('/').pop(), mode, cur.map(v => v.toFixed(3)).join(','), '->', nv.map(v => v.toFixed(3)).join(','), 'bytes', b.length, '->', 20 + js.length + rest.length);
}
