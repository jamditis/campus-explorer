import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buildGlb, imagesOf, parseGlb } from '../tools/web-export/tex.mjs';

// the export tools' own packages: the `viewer` job has none, the `viewer-smoke site` job runs this file after npm ci
const TOOLS = new URL('../tools/web-export/', import.meta.url), skip = !existsSync(new URL('node_modules/sharp', TOOLS)) && 'npm ci in tools/web-export first';
const sharp = skip ? null : createRequire(new URL('repaint.mjs', TOOLS))('sharp');
const bar = (left, width) => ({ input: { create: { width, height: 32, channels: 3, background: '#eeeee8' } }, left, top: 0 });
const sheet = (stripe, size = 64, ...more) => sharp({ create: { width: size, height: 32, channels: 3, background: '#797977' } })
  .composite([bar(stripe, 8), ...more]).png().toBuffer();

/** A folder with one tile that carries `inTile`, and the old and the new sheets; returns the run and the tile after it. */
async function run(inTile, was, now) {
  const dir = mkdtempSync(join(tmpdir(), 'repaint-'));
  for (const d of ['tiles', 'was', 'now']) mkdirSync(join(dir, d));
  const image = await sharp(inTile).webp().toBuffer(), corners = new Uint8Array(48).fill(7), bin = Buffer.concat([image, Buffer.alloc((4 - image.length % 4) % 4), corners]);
  const json = {
    asset: { version: '2.0' }, buffers: [{ byteLength: bin.length }], accessors: [{ bufferView: 1, componentType: 5126, count: 4, type: 'VEC3' }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: image.length }, { buffer: 0, byteOffset: bin.length - 48, byteLength: 48 }],
    images: [{ name: 'authored_lot_p000_0', mimeType: 'image/webp', bufferView: 0 }],
  };
  writeFileSync(join(dir, 'tiles/a.glb'), buildGlb(json, bin));
  if (was) writeFileSync(join(dir, 'was/authored_lot_p000_0.png'), was);
  if (now) writeFileSync(join(dir, 'now/authored_lot_p000_0.png'), now);
  const r = spawnSync(process.execPath, [new URL('repaint.mjs', TOOLS).pathname, ...['tiles', 'was', 'now'].map(d => join(dir, d))], { encoding: 'utf8' });
  const after = parseGlb(readFileSync(join(dir, 'tiles/a.glb')));
  rmSync(dir, { recursive: true });
  return { ...r, ...after, image: imagesOf(after.json, after.bin)[0].bytes, corners };
}

test('a sheet whose paint moved takes the old one\'s place, and the geometry keeps its bytes', { skip }, async () => {
  const r = await run(await sheet(8), await sheet(8), await sheet(40));
  assert.equal(r.status, 0, r.stderr);
  const { data, info } = await sharp(r.image).raw().toBuffer({ resolveWithObject: true }), at = x => data[(16 * info.width + x) * info.channels];
  assert.ok(at(44) > 200 && at(12) < 150);
  const v = r.json.bufferViews[r.json.accessors[0].bufferView];
  assert.deepEqual([...r.bin.subarray(v.byteOffset, v.byteOffset + v.byteLength)], [...r.corners]);
  assert.equal(r.json.bufferViews.length, 2); // the old image's bytes are gone
});

test('it writes nothing when the tile, the size or the surface says that the area needs an export', { skip }, async () => {
  for (const [inTile, was, now, why] of [
    [await sheet(24), await sheet(8), await sheet(40), /not the old sheet/],
    [await sheet(8), await sheet(8), await sheet(40, 80), /another size/],
    [await sheet(8), null, await sheet(40), /new sheet/],
    [await sheet(8), await sheet(8), null, /no longer drawn/],
    // one thin line that the old sheet lacks, on much bare asphalt: the tile is newer than the plans of the old sheet
    [await sheet(8, 1024, bar(600, 3)), await sheet(8, 1024), await sheet(40, 1024), /not the old sheet/],
  ]) {
    const r = await run(inTile, was, now);
    assert.equal(r.status, 1);
    assert.match(r.stderr, why);
    assert.deepEqual(Buffer.from(r.image), await sharp(inTile).webp().toBuffer());
  }
});
